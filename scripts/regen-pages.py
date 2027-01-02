#!/usr/bin/env python3
"""Rebuild every generated page after a command that MAY merge a PR, so no page describes a world that has moved on.

    python3 scripts/regen-pages.py --hook < payload.json   # what .claude/hooks/regen-pages.sh runs
    python3 scripts/regen-pages.py --all                   # every page, now
    python3 scripts/regen-pages.py --page backlog-table    # one page (the edit hooks, the Refresh button)
    python3 scripts/regen-pages.py --self-test             # 179 cases

WHY (owner decision D3, 2026-10-28, backlog #363). A merge moves the state every generated page reads —
the dashboard's PR list, the backlog's closed rows, the goals and features maps, the goal tree's leaves —
and before this only the goal tree was rebuilt on one. The others went stale until someone edited their
source file or pressed Refresh.

THE TRIGGER IS A SUBSTRING, DELIBERATELY OVER-EAGER (round 3, architecture review SPLIT): it fires when the
Bash command TEXT contains `gh pr merge`. It does not parse shell — three rounds of a tokenizer each found the
previous one's grammar wrong. A FALSE FIRE (`echo "gh pr merge"`, a comment, `gh pr merge-base`, `false && gh
pr merge`, a here-document body) costs one rebuild, about 18 s. A MISS needs `eval`, an alias, or a merge
spelled without that text (`"gh" pr merge`, two spaces between words); the page's build time and replay
notice make that staleness visible.

BOTH EVENTS (round 4 W1): the runner is registered under `PostToolUse` AND `PostToolUseFailure` for Bash, so
a merge followed by a failing command (`gh pr merge 433; false`, which exits non-zero) still rebuilds. Each
registration also carries `if: Bash(gh pr merge*)`, Claude Code's best-effort per-subcommand pre-filter.

WHAT IT RUNS: every page in this runner's own `REGENERABLE` (plan Task 3: the server registers it from
`scripts/explainer-pages.json` and reads it from this file's source), through each generator's existing entry point
(`python3 scripts/<generator>.py`, no arguments — exactly what the Refresh button runs). ONE list: a page
added there is rebuilt on merge without touching this file. After an edit of `docs/goal-threads.md` only
the goal tree is rebuilt. The goals page reads that file too (its owner requests), and is NOT rebuilt on the edit:
its `/_stale` banner (PAGE_SOURCES) marks it behind until the next merge rebuilds every page.

⛔ ADVISORY AND BOUNDED. A page that failed to rebuild is stale, not a reason to fail the merge that already happened
— and a PostToolUse hook cannot fail it anyway. ⟳ backlog #493: `--hook` now exits like `--all` (below), and
`.claude/hooks/regen-pages.sh` turns a non-zero into exit 2 with the report on stderr, the one PostToolUse channel
Claude Code shows the model. Every page NOT rebuilt also gets `<page>.html.regen-failed` beside it (`mark_pages`),
which the server's `/_stale` reads to put a banner on the stale page; a page that rebuilt has its marker removed. Each generator runs in its own process with its own
timeout (TIMEOUT s); they run concurrently, and one that fails, hangs or crashes never stops the others.
Every failure is NAMED in the report with its exit code — a timeout says it timed out — so the reader is
told which page is behind instead of reading silence as success.

⛔ EVERY PAGE IS BUILT FROM A FRESH `origin/master`, NEVER FROM THE CALLER'S WORKING TREE (backlog #408).
Measured 2026-11-07 20:15: the main checkout, which the hooks and the server ran from, stood 18 commits
behind `origin/master`, so every page the owner read described an old tree — and nothing on it said so
louder than a short sha. The main checkout also holds UNCOMMITTED owner and agent edits, so the fix may
NEVER pull, reset or check out there. Instead, under a lock (`LOCK_REL`):
  1. `git fetch origin master` in the main checkout — refs and objects only; its HEAD, index and files
     are never touched;
  2. `origin/master` is materialised in a NEW private CLONE (review r2): this run makes a directory with
     `tempfile.mkdtemp` (mode 0700, `PRIVATE_PREFIX`), keeps it OPEN, and runs
     `git clone --shared --no-checkout --quiet <main checkout> <dir>/tree`. `--shared` reads the objects
     through alternates, so nothing is copied and NOTHING IN THE MAIN REPOSITORY IS CREATED, EDITED OR
     DELETED — no admin entry, no ref, no config (the fetch above is the only write there). Inside the
     clone, and only there: `checkout --detach <sha>`, `refs/remotes/origin/master` set to the sha (a clone
     copies the main checkout's LOCAL branches, which can be far behind), and `origin` set to the main
     checkout's own URL, so a generator's `git fetch origin master` and `gh` reach GitHub, not the main
     checkout's local branches. The generators need a real `.git`: they run `git log` / `git rev-parse
     HEAD` in their own root, and the goal tree fetches and reads `origin/master` there;
  3. the clone is READ BACK (its top level is itself, its git dir its own `.git` — no linked worktree of
     anything — its HEAD that sha, its status clean), and only then does each generator run as
     `<tree>/scripts/<generator>.py` with `cwd=<tree>`, so the generator's CODE is master's too. Each one is
     told the main checkout in `REGEN_MAIN_CHECKOUT`, which `session-state.main_checkout` honours only when
     git names that path as its own main checkout AND the clone's alternates name its objects (review r3
     R3-F2); an inherited value is stripped from everything else (`_env`). The live ledger and the goal-tree
     log are there;
  4. afterwards the private directory is REMOVED, and nothing else: its contents through the descriptor
     opened at creation (`shutil.rmtree(..., dir_fd=)`, which follows no symlink), then the directory
     itself by `rmdir`, only when `os.lstat` still names the device and inode recorded at creation; a
     path that names anything else by then is left, not removed.
⛔ THREAT MODEL (the Phase 6 review `docs/reviews/architecture-review-2026-11-08-regen-runner-threat-model.md`,
§2 — read it there; it is not restated here). IN SCOPE are ACCIDENTS — an occupied path, a stale lock, a killed
or hung generator, a signal mid-run, an inherited environment, a crash's debris, two runs at once — under which
the runner must never lose or move data or write into the main repository. OUT OF SCOPE, stated and NOT
defended: a process running as this same user that rewrites paths or git admin files inside the private
directory or `.git` while a run is in flight; it needs no help from the runner to destroy the checkout. The
identity and `lstat` checks refuse a path they find ALREADY redirected; none is a claim of race-freedom.
Absent such a process, nothing runs in the main repository but `fetch`, `rev-parse` and `config --get`: a
clone owns no admin entry there to find, match or delete (round 1's reuse design and round 2's linked-worktree
design each did, and each lost data in review).
⚠ A CRASHED RUN (SIGKILL, power loss) leaves its private directory in the temp root, and nothing in the
repository. It is left, not swept. MEASURED 2026-11-07, a scratch clone of this repository (4,417 tracked
files), 3 runs of fetch + clone + checkout + read-back + removal: 4.02, 4.14 and 3.71 s, against 2.41-3.53 s
for round 1's linked-worktree design and 0.65-0.83 s warm (4.45 s cold) for the reuse design.
⛔ GENERATORS RUN IN PROCESS GROUPS OF THEIR OWN (review r1 X3). A timeout, a normal exit that left a child
running, or a stop signal to the runner (`_on_signal`) ends the WHOLE group before the tree is removed:
SIGTERM, then SIGKILL `GROUP_GRACE` s later for a group that ignores it. The lock's descriptor is inherited
by every generator, so a runner SIGKILLed mid-build cannot release the lock while its generator still runs.
⚠ BOUND, stated (review r2 F3) — THIS IS NOT CONTAINMENT. A descendant that LEAVES its group (`setsid`,
`setpgid`) is not reached, not detected and not named. If it also closes the inherited lock descriptor —
any `exec` with the default `close_fds` does — it can outlive the run, the lock and the private tree.
Containing that needs descendant tracking across sessions, which macOS does not offer portably (no cgroups;
no subreaper). The generators are this repository's own scripts, none of which leaves its group, and the
repository states the same bound for its hooks (CLAUDE.md: "a process that leaves its group (`setsid` or
`setpgid`) is not killed").
Output still goes to `~/explainers/` (each generator's own default). Live state is NOT in git and is not
read from the tree: the in-flight ledger, the goal-tree log and the plans are found through
`session-state.main_checkout`, which names the main checkout from `REGEN_MAIN_CHECKOUT` in the clone.
THE EDIT HOOKS (`--page <key> --after-edit`) therefore show master too, never the edit that fired them, and
say so: `pages show origin/master <sha>; this edit appears after it merges` (review r1 C2). Every
page's chrome bar already carries `page_chrome.provenance` (`<when> · <sha>`), which now names master's
commit; this runner's report and `--page` add `built from origin/master <sha>`.
⛔ CANNOT RUN IS LOUD AND NEVER FALLS BACK: when the fetch, the clone, the read-back or the lock fails,
NO generator runs, the reason is printed as `CANNOT RUN`, and the served pages are left as they were.

EXIT CODES: `--all` and `--hook` (backlog #493) are 0 when every page rebuilt (or none was due), 1 when any did not,
2 when the fresh tree could not be produced. `--page` is the generator's own exit code, or 2 (CANNOT RUN / unknown).
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures
import contextlib
import fcntl
import importlib.util
import json
import os
import pathlib
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time

SCRIPTS = pathlib.Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
TIMEOUT = 120          # seconds, per generator; the slowest measured 2026-10-28 was gen-backlog-page, 17s
THREADS_REL = "docs/goal-threads.md"
ASKS_REL = "docs/asks"
PRIVATE_PREFIX = "regen-pages-"     # each run's private temp directory (backlog #408); its tree is `<dir>/tree`
GROUP_GRACE = 5        # seconds a generator's process group gets after SIGTERM, before SIGKILL
STOP_SIGNALS = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)
_IN_SUITE = False      # set by `_self_test`; see `fresh`

# ⛔ plan Task 3 (backlog #762, spec §5, §8 Q1-A): THIS FILE IS THE REGISTERED PAGE RUNNER. The server reads the
# four module-level assignments below from this file's SOURCE with `ast` — it never imports or runs it — so
# each must stay a plain module-level LITERAL assignment, or the server refuses to start (`register_pages`).
EXPLAINER_PAGE_RUNNER = True
# ⚠ The ONLY pages `POST /regenerate` may rebuild. A dict of LITERALS, deliberately: the caller names a key,
# never a path or an argument, so nothing it sends reaches the command line. Adding a page here is a visible
# act; resolving one from the request would not be. Backlog #77.
REGENERABLE = {
    "backlog-table": "gen-backlog-page.py",
    "goals": "gen-goals-page.py",
    "features": "gen-features-page.py",
    # Run with no arguments it snapshots (gh + git, logged only if the tree changed) AND renders.
    "goal-tree": "goal-tree.py",
}
# ⟳ 2026-09-02. Which repo file each derived page is BUILT FROM, for the server's `/_stale`.
#
# ⛔ KEYED BY THE SAME KEYS AS `REGENERABLE`, AND THAT IS CHECKED — by THIS file's suite, the case "the real page
# tables are the runner's own: …", which also holds every source readable by `/_stale`, an empty list only where
# the server's STALE_EXEMPT says why, and REGEN_TIMEOUTS below (explain wave 1 plan Task 4 review r1). It stays a SEPARATE dict rather than a value on REGENERABLE only because REGENERABLE is
# load-bearing for the POST allow-list, whose whole security argument is that it is a dict of literals mapping
# to nothing but a script name.
#
# ⚠ Paths are REPO-RELATIVE and resolved against the repo, not against the served root: the source is a file in
# git, the output is a file in ~/explainers, and conflating those is how `/_rev` once resolved a standing page
# two different ways.
PAGE_SOURCES = {
    # explain-w2-t10 r2 (class search for Codex CX2-M1): docs/backlog-page.json holds the groups, framing and
    # dependency map since explain wave 2 plan Task 10, and /goals' roots and depends since Task 9. Absent means empty
    # (spec Q2-A): `watchable` skips a missing file, so its absence neither crashes `/_stale` nor lights the banner.
    "backlog-table": ["docs/backlog.md", "docs/backlog-page.json"],
    # comp-suite S1 r1: gen-goals-page.py cannot run without goal-threads.md (every node's owner requests).
    "goals": ["docs/features.md", "docs/goal-threads.md", "docs/backlog-page.json"],
    # ⛔ WHOLE FILES, NOT DIRECTORIES: this suite's real-table case asserts every declared source is a real FILE
    # (or a directory named in the server's DIR_SOURCES). `/_stale` raises a BANNER over these two; the regen hook
    # rebuilds on the wider set (specs, ADRs, reviews), which is the half that matters.
    "features": ["docs/features.md", "docs/backlog.md"],
    # The declared threads only: the snapshot log is git-ignored, and the STATES move with gh and git, which no
    # file carries. The answers file too (PR #558 r1 F), and the ask files (dashboard-retire S1 Task 5) — a
    # DIRECTORY, admitted by name in the server's DIR_SOURCES.
    # BOUND (backlog #901): NEEDS YOU also reads docs/backlog.md and each spec's and plan's Status, as of the last
    # rebuild, and an edit to one marks nothing. `/_stale` watches the server's own checkout, and the edits are made in
    # worktrees; updating that checkout after a merge would light the banner over content the page already holds.
    "goal-tree": ["docs/goal-threads.md", "docs/goal-tree-answers.json", "docs/asks"],
}
# A page whose rebuild is pressed while the owner watches gets a tighter bound than the server's default.
# Backlog #497: the goal tree refreshes on a click, so a click must answer within a minute, never hang for
# five. MEASURED 2026-11-04: `goal-tree.py --page` took 7.08, 7.95 and 6.41 s, so the bound is
# max(60, 2 x the slowest = 15.9) = 60 s.
REGEN_TIMEOUTS = {"goal-tree": 60}


_SERVER_MOD = None


def _server():
    """`explainer-serve.py`, loaded once. Plan Task 2 (backlog #762): the serve copy's mechanism — the fetch,
    the tree lock, git, the suite's write guard — lives THERE, so the server serves a page without this runner."""
    global _SERVER_MOD
    if _SERVER_MOD is None:
        spec = importlib.util.spec_from_file_location("_explainer_serve_mechanism", SCRIPTS / "explainer-serve.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        _SERVER_MOD = mod
    return _SERVER_MOD


# The names that moved to the server, bound into THIS module by `_bind_server` — LAZILY, never at import (Task 2
# review r1, Codex MAJOR / Claude MINOR 2): an import-time load ran before argument parsing, the signal handlers
# and main's handlers, so a missing or failing server killed even `--help` with a bare traceback. Bound as
# globals, never a module `__getattr__` (PEP 562 serves only `module.attr` from outside, not a bare global read
# in here), so `except CannotRun` names the server's class. A bound function resolves ITS globals in the server:
# a suite write of a moved global goes to `_server()`. ⛔ `_HELD_FDS` is ONE shared list — never reassign it.
# ⛔ No default argument and no module-level statement may name one of these: they are not bound at import.
# Only the names this runner READS are bound (Task 2 review r2, Claude NIT 1): a server constant such as
# `GIT_GRACE` is read through `_server()`, never bound here, so a write here cannot silently miss the server.
MOVED = ("BRANCH", "CannotRun", "GIT_TIMEOUT", "LOCK_REL", "LOCK_WAIT", "MAIN_CHECKOUT_ENV", "REMOTE",
         "SERVE_COPY_ENV", "fetch_master", "lock_hint", "main_of", "move_serve_copy", "refresh_serve_copy",
         "serve_copy_path", "tree_lock", "_HELD_FDS", "_brief", "_env", "_git", "_is_this_repository",
         "_real_dir", "_suite_may_write")


def _bind_server() -> None:
    """Load the server (once) and bind every MOVED name here; idempotent. Raises whatever the load raised: `main`
    turns it into a named CANNOT RUN, and the suite's crash guard into a named red. A caller that imports this file
    as a module (the suite's driver) calls it before using any MOVED name."""
    mod = _server()
    globals().update({name: getattr(mod, name) for name in MOVED})


def origin_url(main: pathlib.Path, git=None) -> str:
    """The main checkout's `remote.origin.url`, which the clone's `origin` is set to — so a generator's own
    `git fetch origin master` and `gh` reach GitHub, never the main checkout's local branches. CannotRun when
    there is none: a clone whose `origin` named the main checkout would fetch a stale local `master`."""
    git = _git if git is None else git            # MOVED: bound by `_bind_server`, never at import
    rc, url = git(["config", "--get", f"remote.{REMOTE}.url"], main)
    if rc != 0 or not url or "\n" in url:
        raise CannotRun(f"the main checkout has no `remote.{REMOTE}.url` (exit {rc}: {_brief(url)})")
    return url


def read_back(tree: pathlib.Path, sha: str, git=None) -> str | None:
    """None when `tree` is a repository of its OWN — its top level itself, its git dir its own `.git`, never a
    linked worktree of anything and never a checkout git reached by walking up — at `sha`, clean; else what
    is wrong. A tree that fails any of these is never built from.
    The paths are compared EXACTLY, never through `realpath` (review r3 R3-F1): `tree` is already resolved
    (`Private`), so a `tree` that is a symlink to another checkout reads back that checkout's path and is
    refused, where `realpath` on both sides accepted it."""
    git = _git if git is None else git            # MOVED: bound by `_bind_server`, never at import
    rc, top = git(["rev-parse", "--show-toplevel"], tree)
    if rc != 0 or top != str(tree):
        return f"reads its top level as {_brief(top)!r} (exit {rc}), not the tree itself"
    rc, gd = git(["rev-parse", "--absolute-git-dir"], tree)
    if rc != 0 or gd != str(tree / ".git"):
        return f"is no clone of its own (its git dir is {_brief(gd)!r}, exit {rc})"
    rc, head = git(["rev-parse", "HEAD"], tree)
    if rc != 0 or head != sha:
        return f"reads back HEAD {_brief(head)!r} (exit {rc}), not {REMOTE}/{BRANCH} {sha}"
    rc, dirty = git(["status", "--porcelain"], tree)
    if rc != 0 or dirty:
        return f"is not clean after the checkout (exit {rc}: {_brief(dirty)})"
    return None


def clone_tree(main: pathlib.Path, sha: str, url: str, tree: pathlib.Path, git=None) -> None:
    """A NEW clone of the main checkout at `tree`, at `sha`, then the read-back (review r2). `--shared`: the
    objects are read through alternates, so the main repository is never written; every other git call runs
    with `cwd=tree`, INSIDE the clone, each only once `_real_dir` has found `tree` a real directory.
    CannotRun naming the step."""
    git = _git if git is None else git            # MOVED: bound by `_bind_server`, never at import
    _suite_may_write(tree, "the clone")
    rc, out = git(["clone", "--shared", "--no-checkout", "--quiet", str(main), str(tree)], tree.parent)
    if rc != 0:
        raise CannotRun(f"`git clone --shared` of {main} into {tree} failed (exit {rc}: {_brief(out)})"
                        f"{lock_hint(out)}")
    for args, what in ((["-c", "advice.detachedHead=false", "checkout", "--quiet", "--detach", sha],
                        f"checkout of {sha[:12]}"),
                       (["update-ref", f"refs/remotes/{REMOTE}/{BRANCH}", sha], f"setting {REMOTE}/{BRANCH}"),
                       (["symbolic-ref", f"refs/remotes/{REMOTE}/HEAD", f"refs/remotes/{REMOTE}/{BRANCH}"],
                        f"recording {REMOTE}'s default branch"),
                       (["remote", "set-url", REMOTE, url], f"setting {REMOTE}'s URL")):
        _real_dir(tree, f"the clone's {what}")
        rc, out = git(args, tree)
        if rc != 0:
            raise CannotRun(f"the clone's {what} failed (exit {rc}: {_brief(out)})")
    _real_dir(tree, "the read-back")
    why = read_back(tree, sha, git)
    if why:
        raise CannotRun(f"{tree} {why}")


class Private:
    """This run's private directory, held OPEN from the moment it is made: `fd` is a descriptor on it and
    `ident` its (st_dev, st_ino). `discard` deletes through `fd` and removes the path only while it still
    names `ident` (review r2 F1) — a path that names something else by then is left. Not a defence against a
    same-user swap racing it: out of scope (module docstring → THREAT MODEL)."""

    def __init__(self, scratch: str | None = None):
        _suite_may_write(pathlib.Path(scratch or tempfile.gettempdir()), "a run's private dir's parent", base_ok=True)
        self.path = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix=PRIVATE_PREFIX, dir=scratch)))
        self.fd = os.open(self.path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        st = os.fstat(self.fd)
        self.ident = (st.st_dev, st.st_ino)
        if self.now() != self.ident:
            os.close(self.fd)
            raise CannotRun(f"{self.path} changed between its creation and its opening")

    def now(self) -> tuple[int, int] | None:
        """What the PATH names now: (st_dev, st_ino) of a real directory there, never through a symlink;
        None for a symlink, a file or nothing."""
        try:
            st = os.lstat(self.path)
        except OSError:
            return None
        return (st.st_dev, st.st_ino) if stat.S_ISDIR(st.st_mode) else None


def discard(priv: Private) -> list[str]:
    """Remove THIS RUN's private directory and nothing else. -> a note for anything left behind or refused.
    ⛔ No git verb runs here, and nothing under the main repository is touched (review r2 F1/F2). The contents
    are deleted through the descriptor opened at creation — `shutil.rmtree(name, dir_fd=)` follows no symlink,
    and a symlink found there is unlinked, never followed. The directory itself is `rmdir`ed only while its
    path still names the identity recorded at creation; anything else found at it is left. These are what the
    cases pin, not a claim against a same-user swap racing the removal (module docstring → THREAT MODEL)."""
    notes = []
    try:
        for name in sorted(os.listdir(priv.fd)):
            try:
                if stat.S_ISDIR(os.lstat(name, dir_fd=priv.fd).st_mode):
                    shutil.rmtree(name, dir_fd=priv.fd)
                else:
                    os.unlink(name, dir_fd=priv.fd)
            except OSError as exc:
                notes.append(f"could not remove {name} in this run's private tree {priv.path} ({exc})")
        now = priv.now()
        if now != priv.ident:
            notes.append(f"REFUSED to remove {priv.path}: it is no longer the directory this run created "
                         f"(created as {priv.ident}, now {now}); left as it is")
        else:
            try:
                os.rmdir(priv.path)
            except OSError as exc:
                notes.append(f"could not remove this run's private tree {priv.path} ({exc})")
    finally:
        os.close(priv.fd)
    return notes


@contextlib.contextmanager
def fresh(repo: pathlib.Path = ROOT, git=None, wait: float | None = None, scratch: str | None = None):
    """The ONE way a page is built: (tree, sha) of a fresh `origin/master`, in a NEW private clone, locked for
    the block and REMOVED after it (backlog #408, review r2). `scratch` is the temp root (default: the system's).
    ⛔ Refused inside the suite for ANY checkout of this repository: measured while building this, one case
    that reached the default `tree_for` fetched into the real main checkout. The cases that test this refusal
    hand `fresh` a DECOY git that names a scratch repository and refuses the rest, so a mutant without the
    guard reaches nothing real, and the refusal is told apart by its message (review r1 C6). The check
    against the REAL main checkout runs only where the suite runs inside the repository (CI, a local
    `--self-test`); the mutation harness stages a copy in no repository, and says NOT RUN for it."""
    git = _git if git is None else git            # MOVED: bound by `_bind_server`, never at import
    wait = LOCK_WAIT if wait is None else wait
    if _IN_SUITE and _is_this_repository(repo):
        raise CannotRun("the self-test never materialises the real repository, or any checkout of it")
    main, _common = main_of(repo, git)
    with tree_lock(main, wait):
        sha = fetch_master(main, git)
        url = origin_url(main, git)
        priv = Private(scratch)
        tree = priv.path / "tree"
        _TREE_MAIN[str(tree)] = str(main)
        try:
            clone_tree(main, sha, url, tree, git)
            yield tree, sha
        finally:
            _TREE_MAIN.pop(str(tree), None)
            for note in discard(priv):
                print(f"⚠  {note}")


def _fresh_once(repo: pathlib.Path, **kw) -> tuple[pathlib.Path, str]:
    """`fresh` entered and left: the (tree, sha) it produced. For the suite's real-git cases."""
    with fresh(repo, **kw) as got:
        return got


def serve_copy_line(tree: pathlib.Path, sha: str, move=None, copy: pathlib.Path | None = None) -> str | None:
    """What a `fresh` run prints about the serve copy, after moving it to `sha` (the on-merge half of #627). None
    for a tree no `fresh` made (it has no main checkout to move from — the suite's fake trees). A failure is
    SAID, never raised: the pages were still rebuilt, and the server serves its last copy until its own fetch."""
    move = move_serve_copy if move is None else move   # MOVED: bound by `_bind_server`, never at import
    main = _TREE_MAIN.get(str(tree))
    if main is None:
        return None
    try:
        move(pathlib.Path(main), sha, copy if copy is not None else serve_copy_path())
    except Exception as exc:                          # noqa: BLE001 - named in the line, never swallowed
        return (f"⚠  serve copy NOT moved to {REMOTE}/{BRANCH} {sha[:12]}: {exc} — the explainer server serves "
                f"its last copy until its next fetch")
    return f"↻ serve copy moved to {REMOTE}/{BRANCH} {sha[:12]}"


def may_merge(cmd: str) -> bool:
    """PURE. Does the Bash command TEXT contain `gh pr merge`? A substring test, deliberately over-eager:
    see the module docstring for what over-fires (one ~18 s rebuild) and what it misses."""
    return "gh pr merge" in cmd


def regenerable() -> dict[str, str]:
    """The page -> generator map the server's Refresh button uses: THIS runner's literal table, which the server
    registers (plan Task 3). No load of the server."""
    return dict(REGENERABLE)


# ⛔ round 4 W1: BOTH events. A merge followed by a failing command (`gh pr merge 433; false`) exits non-zero,
# and Claude Code delivers a failed tool call to PostToolUseFailure, not PostToolUse. That event carries the
# same `tool_name` and `tool_input` (`tool_input.command` for Bash) plus `error`, per the Claude Code hooks
# reference, so `pages_for` reads it unchanged. `registered_events` lets the suite check settings.json.
EVENTS = ("PostToolUse", "PostToolUseFailure")
HOOK_NAME = "regen-pages.sh"


def registered_events(settings: object) -> list[str]:
    """PURE. The events under which a `Bash`-matched hook runs this runner, from a settings.json mapping."""
    hooks = settings.get("hooks") if isinstance(settings, dict) else None
    out = []
    for event, groups in (hooks.items() if isinstance(hooks, dict) else []):
        for g in groups if isinstance(groups, list) else []:
            if isinstance(g, dict) and g.get("matcher") == "Bash" and any(
                    isinstance(h, dict) and HOOK_NAME in str(h.get("command", "")) for h in g.get("hooks") or []):
                out.append(event)
    return sorted(set(out))


def pages_for(payload: object, pages: dict[str, str]) -> list[str]:
    """PURE. Which pages a PostToolUse or PostToolUseFailure payload asks to rebuild: all of them after a
    command containing `gh pr merge`, the goal tree alone after an edit of the threads file or of a file under
    `docs/asks/`, nothing otherwise (including a payload that is not one, or one with no `tool_input.command`)."""
    if not isinstance(payload, dict):
        return []
    ti = payload.get("tool_input")
    ti = ti if isinstance(ti, dict) else {}
    cmd, fp = ti.get("command"), ti.get("file_path")
    if isinstance(cmd, str) and may_merge(cmd):
        return sorted(pages)
    if isinstance(fp, str) and (fp == THREADS_REL or fp.endswith("/" + THREADS_REL)):
        return [p for p in ("goal-tree",) if p in pages]
    # dashboard-retire S1 Task 5: an ask file feeds the goal tree's NEEDS YOU. The directory, by its whole name.
    if isinstance(fp, str) and (fp.startswith(ASKS_REL + "/") or ("/" + ASKS_REL + "/") in fp):
        return [p for p in ("goal-tree",) if p in pages]
    return []


# backlog #408 r2: each live clone -> the main checkout it was cloned from, handed to its generators in
# MAIN_CHECKOUT_ENV (`session-state.main_checkout`: the ledger and the goal-tree log live there, not in the clone).
_TREE_MAIN: dict[str, str] = {}

# Every generator's process group while it runs, so a runner told to stop can stop them first (`_on_signal`).
_LIVE: dict[int, subprocess.Popen] = {}
_LIVE_GUARD = threading.Lock()


def group_alive(pgid: int) -> bool:
    """Is any process still in group `pgid`? A zombie counts until it is reaped."""
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def end_group(p: subprocess.Popen, grace: float = GROUP_GRACE) -> bool:
    """Stop and reap EVERY process in `p`'s group (review r1 X3): nothing when it is already empty, else
    SIGTERM, then SIGKILL after `grace` s for a group that ignores it. -> True when the GROUP is gone.
    ⚠ BOUND (review r2 F3): a process that LEFT the group (`setsid`) is not reached and not detected — True
    says nothing about it. See the module docstring."""
    for sig in (signal.SIGTERM, signal.SIGKILL):
        p.poll()                                   # reap the generator itself: its zombie keeps the group alive
        if not group_alive(p.pid):
            return True
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(p.pid, sig)
        deadline = time.monotonic() + grace
        while time.monotonic() < deadline:
            p.poll()
            if not group_alive(p.pid):
                return True
            time.sleep(0.02)
    p.poll()
    return not group_alive(p.pid)


def make_own_root(root: str, script: str) -> None:
    """⛔ explain wave 2 Task 11 r3 (Claude M1): plan behaviour 4b THROUGH THE RUNNER. brief-compose's `served_root`
    returns the project's own `<cwd>/docs/explainers` even when it is missing, and the generator makes it. Run by
    `launch`, the generator's cwd is the fresh tree, so that exception can never apply there: it refused (rc 2) on
    every run, and the hook's failure marker had no directory to live in. So `served_root` itself — the ONE rule,
    never a copy — is asked HERE, in the caller's cwd, and a root it returns that does not exist is made now, for a
    generator that writes under the served root (`SERVED_ROOT_PAGES`). Anything it refuses is left alone: the
    generator refuses it again, with the same message. ⚠ ORDER: `served_root`'s "only after the page has built"
    cannot hold here — the generator in the tree refuses a missing root, so it must exist BEFORE the run — and a
    failed run needs it as well: its `.regen-failed` and the hook's `.failed-for` are written there. A failed run
    therefore leaves an empty project root; a typo is still refused and nothing is made. NEVER RAISES: a root that
    cannot be made is the generator's refusal to report."""
    srv = _server()
    if script not in {REGENERABLE.get(p) for p in srv.SERVED_ROOT_PAGES}:
        return
    try:
        spec = importlib.util.spec_from_file_location("_regen_brief_compose", SCRIPTS / "brief-compose.py")
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        own = bc.served_root({"EXPLAINER_SERVE_ROOT": root})
        if not own.exists():
            own.mkdir(parents=True, exist_ok=True)
    except (SystemExit, Exception):              # noqa: BLE001 - the generator's own refusal says it, rc 2
        return


def launch(script: str, timeout: float, tree: pathlib.Path) -> tuple[int, str]:
    """Run one generator OUT OF THE FRESH TREE, in a process group of its own. (rc, its stdout then stderr);
    124 when it timed out. Returns only once its WHOLE group is gone — on a timeout, and also after a normal
    exit that left a child running — because the tree is removed, and the lock released, right after. ⚠ Its
    GROUP, not its descendants: one that left the group is the module docstring's stated bound."""
    env = _env()
    if str(tree) in _TREE_MAIN:
        env[MAIN_CHECKOUT_ENV] = _TREE_MAIN[str(tree)]
    # ⛔ explain wave 2 Task 11 r1 (Codex CX-M1 = Claude L1): the generator's cwd is the FRESH TREE, removed straight
    # after — a RELATIVE served root resolved there writes the page into the clone, and it is deleted with it. So the
    # root is handed over ABSOLUTE, resolved in THIS process's cwd: the server's `ROOT`, the same value its
    # `generated_page` puts the markers beside. The VARIABLE, not `--out`: the generator's `served_root` still refuses
    # a root that names a file or a missing directory, where an explicit `--out` would bypass it and create the typo.
    # Only when the caller set one: an unset root is the generator's own default, ~/explainers, already absolute.
    if env.get("EXPLAINER_SERVE_ROOT", "").strip():
        env["EXPLAINER_SERVE_ROOT"] = os.path.abspath(_server().ROOT)
        make_own_root(env["EXPLAINER_SERVE_ROOT"], script)
    p = subprocess.Popen([sys.executable, str(tree / "scripts" / script)], cwd=tree, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True, env=env,
                         errors="replace", start_new_session=True, pass_fds=tuple(_HELD_FDS))
    with _LIVE_GUARD:
        _LIVE[p.pid] = p
    # ⚠ The pipes are drained by threads and the GENERATOR is waited on, not its pipes' EOF: a child it left
    # running holds them open, and `communicate` would wait out the whole timeout for it.
    got: dict[str, str] = {}
    readers = [threading.Thread(target=lambda k=k, f=f: got.__setitem__(k, f.read()), daemon=True)
               for k, f in (("out", p.stdout), ("err", p.stderr))]
    for r in readers:
        r.start()
    timed_out = False
    try:
        p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
    finally:
        gone = end_group(p, GROUP_GRACE)
        with _LIVE_GUARD:
            _LIVE.pop(p.pid, None)
    for r in readers:
        r.join(timeout=GROUP_GRACE)                # a process that escaped the group may hold a pipe: stop waiting
    out, err = got.get("out", ""), got.get("err", "")
    survived = "" if gone else " ⚠ a process still in its group SURVIVED SIGKILL and may still use the tree"
    if timed_out:
        return 124, f"timed out after {timeout:.0f}s{survived}"
    return p.returncode, ((out or "") + (err or "")).strip() + survived


class _Stopped(SystemExit):
    """The exit `_on_signal` raises: a STOP, never a failure — so a guard that names a failed step (the server
    load in `main`) lets it through (Task 2 review r2, Claude MINOR 1)."""


def _on_signal(signum, _frame):
    """A runner told to stop — the Refresh timeout's SIGTERM, a hook killed, ^C — KILLS its generators'
    groups first and only then unwinds, so its tree is removed and its lock released once nothing runs in
    that tree (review r1 X3). One-shot: a second signal cannot interrupt the clean-up it started."""
    for s in STOP_SIGNALS:
        signal.signal(s, signal.SIG_IGN)
    with _LIVE_GUARD:
        groups = list(_LIVE)
    for pgid in groups:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(pgid, signal.SIGKILL)
    raise _Stopped(128 + signum)


def install_signal_handlers() -> None:
    for s in STOP_SIGNALS:
        signal.signal(s, _on_signal)


def regen(names: list[str], pages: dict[str, str], run=launch, timeout: float = TIMEOUT,
          tree: pathlib.Path = ROOT) -> list[dict]:
    """Run each page's generator concurrently. One result per page, in `names` order. NEVER RAISES: a
    generator that raises is a failed result like any other, and the rest still run."""
    def one(name):
        t0 = time.monotonic()
        try:
            rc, tail = run(pages[name], timeout, tree)
        except Exception as exc:                      # noqa: BLE001 - named in the report, never swallowed
            rc, tail = -1, f"{type(exc).__name__}: {exc}"
        return {"page": name, "rc": rc, "secs": round(time.monotonic() - t0, 1), "tail": tail}
    if not names:
        return []
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(names)) as pool:
        return list(pool.map(one, names))


def built_from(sha: str) -> str:
    """PURE. The provenance line every report carries (backlog #408)."""
    return f"built from {REMOTE}/{BRANCH} {sha[:12]}"


def report(results: list[dict], wall: float, sha: str = "") -> list[str]:
    """PURE. One summary line (naming the commit when known), then one line per page that did NOT rebuild, then what a
    page that did rebuild said of links it left out, and what the goal tree said of its snapshot, built or not:
    `.claude/commands/goal-tree.md` calls the tree fresh only where a build said that. A failed page's snapshot line is
    left out where the end of its words, printed above, already holds it."""
    ok = [r for r in results if r["rc"] == 0]
    bad = [r for r in results if r["rc"] != 0]
    out = [f"↻ pages rebuilt: {len(ok)} of {len(results)} in {wall:.1f}s ("
           + ", ".join(f"{r['page']} {r['secs']}s" for r in results) + ")"
           + (f" — {built_from(sha)}" if sha else "")]
    ends = {r["page"]: " ".join(r["tail"].split())[-200:] for r in bad}
    out += [f"⚠  {r['page']} NOT rebuilt (exit {r['rc']}) — its page is STALE: {ends[r['page']]}" for r in bad]
    out += [f"{r['page']}: {ln}" for r in ok for ln in r["tail"].splitlines() if ln.startswith(("not linked, ", "goal tree: "))]
    out += [f"{r['page']}: {ln}" for r in bad for ln in r["tail"].splitlines()
            if ln.startswith("goal tree: ") and ln not in ends[r["page"]]]
    return out


def mark_pages(results: list[dict], pages_dir: pathlib.Path | None = None, since_ns: int | None = None) -> list[str]:
    """backlog #493: leave the server's failed-rebuild marker beside every page that was NOT rebuilt, and remove it
    beside every page that was, so `/_stale` raises a banner on the stale page itself without the failing generator
    running again. ⟳ fix-493 r1 (Codex M1, Claude L6): "beside the page" means beside the file the GENERATOR writes —
    the server's `generated_page`. Every generator here writes under the SERVED root (`SERVED_ROOT_PAGES`), so the
    marker goes beside the served page, where `/_stale` reads; any other page's goes to GENERATED_DIR. `pages_dir`
    replaces both (the suite). `since_ns`: back-date each failure marker — for a caller that no longer holds the tree lock (see
    `mark_failed`). ⛔ Inside this suite, the real directories are REFUSED — GENERATED_DIR's and the served root's
    as this process found them: a case that forgets `pages_dir` is told so, never writes beside the owner's pages
    (Claude L4). NEVER RAISES: a marker that cannot be written or removed is RETURNED as a ⚠ line for the caller to
    print, and so is the list of pages that now carry the FAILED banner."""
    srv = _server()
    said, raised = [], []
    for r in results:
        page = pages_dir / f"{r['page']}.html" if pages_dir is not None else srv.generated_page(r["page"])
        if _IN_SUITE and page.parent.resolve() in (srv._HOME_GENERATED.resolve(), srv._IMPORT_ROOT.resolve()):  # r2: a link too
            said.append(f"⚠  the self-test never writes beside a real page: {r['page']}'s marker NOT updated")
            continue
        mark = srv.failed_marker(page)
        try:
            if r["rc"] == 0:
                mark.unlink(missing_ok=True)
            else:
                srv.mark_failed(page, f"exit {r['rc']}: " + " ".join(str(r.get("tail", "")).split())[-200:],
                                since_ns=since_ns)
                raised.append(r["page"])
        except OSError as exc:
            said.append(f"⚠  the failed-rebuild marker {mark} could not be updated ({exc}) — "
                        f"the page's FAILED banner may be wrong")
    if raised:
        said.append(f"⚠  FAILED banner raised on: {', '.join(raised)} (it stays until the page rebuilds)")
    return said


def after_edit_line(page: str, sha: str) -> str:
    """PURE. What an EDIT hook prints after `--page` rebuilt its page (review r1 C2): the page shows master,
    not the edit that fired the hook — said in the success line itself, never implied by "regenerated"."""
    return f"↻ {page}: pages show {REMOTE}/{BRANCH} {sha[:12]}; this edit appears after it merges"


def cannot_run_line(exc: Exception) -> str:
    """PURE. What every caller prints when the fresh tree could not be produced — never a fallback."""
    return (f"⚠  CANNOT RUN — pages NOT rebuilt: {exc}. Nothing was built from any other tree, so every "
            f"served page is unchanged and may be STALE (backlog #408).")


# fix-493 r1 (Claude L2): what `--page --after-edit` exits when the run CANNOT happen (no fresh tree, no lock, no
# server). An EDIT does not move origin/master, so the page is as current as it was: NOT checked, NOT marked FAILED,
# and the edit hooks say "could not check", never "now STALE". 75 is sysexits' EX_TEMPFAIL; a generator that itself
# exits 75 under `--after-edit` is reported as 1, so this code means exactly one thing.
CANNOT_CHECK = 75


def file_clock_ns(scratch=tempfile.TemporaryFile) -> int:
    """Now, by the clock that dates FILES: the mtime of a scratch file made here (backlog #946). Linux stamps a file
    from a coarse clock that trails `time.time_ns()` by a few ms, so a page rebuilt just after a run began could read
    as older than that start and keep a FAILED banner. With no scratch file to be had (a full disk) it is
    `time.time_ns()`, which can only raise that banner wrongly, never hide it.
    ⚠ BOUND: the scratch file is in the temporary folder; pages on a file system with a clock of its own (a network
    mount) are not covered. A page written in the start's own clock tick still reads as failed (`rebuild_failed`)."""
    try:
        with scratch() as f:
            return os.fstat(f.fileno()).st_mtime_ns
    except OSError:
        return time.time_ns()


def main(argv: list[str] | None = None, *, stdin=None, run=launch, pages=None, tree_for=fresh,
         serve_line=serve_copy_line, pages_dir: pathlib.Path | None = None) -> int:
    ap = argparse.ArgumentParser(description="Rebuild every generated page (owner decision D3).")
    ap.add_argument("--hook", action="store_true", help="read a PostToolUse payload on stdin")
    ap.add_argument("--all", action="store_true", help="rebuild every page now")
    ap.add_argument("--page", metavar="NAME", help="rebuild ONE page and print its generator's output")
    ap.add_argument("--after-edit", action="store_true",
                    help="with --page: say the page shows origin/master, not the edit (the edit hooks)")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if a.self_test:
        return _self_test()
    # ⟳ backlog #493: `--hook` is loud too. Its exit code used to be 0 whatever happened, so the shell hook could not
    # tell a failure from a success and printed it on PostToolUse stdout at exit 0 — a channel that reaches nobody.
    # Now the runner says what happened, and `.claude/hooks/regen-pages.sh` turns a non-zero into exit 2 + stderr,
    # which Claude Code shows the model and which never fails the (already finished) tool call.
    loud = a.all or a.hook or a.page is not None
    cannot = CANNOT_CHECK if (a.page is not None and a.after_edit) else (2 if loud else 0)
    began_ns = file_clock_ns()                        # fix-493 r1: an unlocked failure marker is dated to here
    names: list[str] = []
    bound = False
    try:
        # ⛔ fix-493 r1 (Claude M1): WHICH PAGES ARE DUE is decided BEFORE the server loads. The table and
        # `pages_for` need no server, and `regen-pages.sh` runs on EVERY Edit/Write: a half-edited explainer-serve.py
        # in a worktree used to make each one of them exit 2 with "pages NOT rebuilt are STALE" — about no page.
        table = pages if pages is not None else regenerable()
        if a.page is not None:
            if a.page not in table:
                print(f"⚠  unknown page {a.page!r}; rebuildable pages are: {', '.join(sorted(table))}")
                return 2
            names = [a.page]
        elif a.all:
            names = sorted(table)
        else:
            try:
                payload = json.loads((stdin or sys.stdin).read())
            except ValueError:
                payload = None
            names = pages_for(payload, table)
        if not names:
            return 0
        try:
            _bind_server()                            # after parsing, so `--help` and a bad flag never load it
        except _Stopped:                              # a stop signal during the load is a stop, not a failed load
            raise
        except (Exception, SystemExit) as exc:        # noqa: BLE001 - a failed load is NAMED, never a traceback
            print(cannot_run_line(f"explainer-serve.py did not load ({type(exc).__name__}: {exc})"))
            # The marker's spelling and its writer are the server's, so with no server there is no marker — said,
            # never implied (Claude L1).
            print(f"⚠  no FAILED banner was raised on {', '.join(names)}: the marker is written through "
                  f"explainer-serve.py, which did not load.")
            return cannot
        bound = True
        try:
            with tree_for() as (tree, sha):
                t0 = time.monotonic()
                # backlog #627: the serve copy follows the same fresh master, BEFORE the generators run, so a
                # merged explainer is served as soon as the merge's hook has fetched it.
                copy_said = serve_line(tree, sha)
                results = regen(names, table, run, tree=tree)
                # ⛔ fix-493 r1 (Codex H1, Claude L3): marked while the tree lock is STILL HELD, so the markers land
                # in the order of the builds they describe. After the release, the next run's build could land
                # first and this run's marker over it — or this run's unlink remove that run's failure.
                marks_said = mark_pages(results, pages_dir)
        except CannotRun as exc:
            print(cannot_run_line(exc))
            if a.page is not None and a.after_edit:
                print(f"⚠  {a.page} was NOT checked against {REMOTE}/{BRANCH}: an edit does not move master, so "
                      f"the page is unchanged and no FAILED banner was raised.")
                return cannot
            # Not under the lock (it was never taken, or is already let go): back-dated, so a build that finished
            # after this run began outranks the marker (`mark_failed`).
            for line in mark_pages([{"page": n, "rc": 2, "tail": f"CANNOT RUN: {exc}"} for n in names], pages_dir,
                                   since_ns=began_ns):
                print(line)
            return cannot
        for line in marks_said:
            print(line)
        if copy_said:
            print(copy_said)
        if a.page is not None:
            if results[0]["tail"]:
                print(results[0]["tail"])
            print((after_edit_line(a.page, sha) if a.after_edit else f"↻ {a.page} {built_from(sha)}")
                  if results[0]["rc"] == 0 else
                  f"⚠  {a.page} NOT rebuilt (exit {results[0]['rc']}) from {REMOTE}/{BRANCH} {sha[:12]}")
            rc = results[0]["rc"]
            return 1 if (a.after_edit and rc == CANNOT_CHECK) else rc
        print("\n".join(report(results, time.monotonic() - t0, sha)))
        if (a.all or a.hook) and any(r["rc"] != 0 for r in results):
            return 1
    except Exception as exc:                          # noqa: BLE001 - advisory: say it, never fail the call
        print(f"⚠  pages NOT rebuilt — regen-pages.py could not run ({type(exc).__name__}: {exc}). "
              f"Every generated page may be STALE.")
        # fix-493 r1 (Claude L1): the pages already named as due are marked, so a banner says what this line says.
        if bound and names:
            for line in mark_pages([{"page": n, "rc": 1, "tail": f"{type(exc).__name__}: {exc}"} for n in names],
                                   pages_dir, since_ns=began_ns):
                print(line)
        return 1 if loud else 0
    return 0


# ⛔ EVERY RED HAS A NAME (backlog #408, CI sweep of PR #536). The mutation harness attributes a kill only
# through a `[FAIL] <case>` line. Four mutants made this suite RAISE between two cases — a traceback and
# exit 1, so "caught", yet no case name, so NOTHING COULD SEE THE KILL. Whatever escapes the body is now
# printed as this one named case, with the last case that completed, so the red is readable and locatable.
CRASH_CASE = "⛔ the suite CRASHED: an exception escaped every case"
_LAST_CASE: list[str] = []


def _crash_guarded(body) -> int:
    """Run a suite body; anything it raises (SystemExit included, KeyboardInterrupt not) is a `[FAIL]` of
    CRASH_CASE naming the last completed case and the traceback, and exit 1 — never a bare traceback."""
    import traceback
    start = len(_LAST_CASE)
    try:
        return body()
    except (Exception, SystemExit) as exc:
        if isinstance(exc, SystemExit) and exc.code in (0, None):
            raise
        after = _LAST_CASE[-1] if len(_LAST_CASE) > start else "(none: it raised before the first case)"
        print(f"  [FAIL] {CRASH_CASE}\n    after case: {after}\n"
              + "".join("    " + l for l in traceback.format_exc().splitlines(True)))
        return 1


def _self_test() -> int:
    """No generator runs: every launch is a fake. Wrapped per backlog #382's canonical entry."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_spaced()


def _self_test_spaced() -> int:
    """The suite in a second isolated folder, made inside one whose name holds spaces: a path that is cut at one is a red
    case on every machine (backlog #1146). The first block removes both; a signal that ends Python without its clean-up
    (a plain SIGTERM) leaves them, as it did before."""
    import fixture_git
    from unittest import mock
    spaced = tempfile.mkdtemp(prefix="regen suite with a space-")
    with mock.patch.object(tempfile, "tempdir", spaced), fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    """The cases, under the crash guard: a red that escapes every case still has a `[FAIL]` name. ⚠ A CALL
    in a lambda, not the bare name: check-fixture-variation follows the suite only through calls."""
    return _crash_guarded(lambda: _self_test_cases())


def _self_test_cases() -> int:
    _bind_server()                                    # a failed load is the crash guard's named red
    globals()["_IN_SUITE"] = True                     # `fresh` refuses the real repository from here on
    _server()._COPY_IN_SUITE = True                   # ...and the moved writers refuse outside the suite
    import contextlib
    import io
    cases = failures = 0

    def case(name, got, want):
        nonlocal cases, failures
        cases += 1
        _LAST_CASE.append(name)
        if got != want:
            failures += 1
            print(f"  [FAIL] {name}\n    got:  {got!r}\n    want: {want!r}")
        else:      # read by `check-explain-waves.py` (`w3-mutations-grew`): the case a new mutation names must be printed
            print(f"  ok     {name}")

    table = {"backlog-table": "gen-backlog-page.py", "goal-tree": "goal-tree.py", "goals": "gen-goals-page.py"}
    _SHA = "ab" * 20

    # ⭐ CRASH_CASE, pinned on the PRODUCER side of the `[FAIL] <case>` contract (Phase 6, hse slice C): the guard's
    # first line is exactly `  [FAIL] <CRASH_CASE>`, and CRASH_CASE holds no `": got "` — the one token the
    # consumer (check-plan-code's `parse_fail_names`) truncates a name at. ⚠ This suite no longer LOADS that
    # consumer: a shipped file that loads a file its package omits is a gap, and no load is optional. What still
    # runs the real consumer over this line is the mutation sweep, on every entry that names CRASH_CASE.
    _mark = len(_LAST_CASE)

    def _raises(exc):
        def body():
            _LAST_CASE.append("the case before the crash")
            raise exc
        buf = io.StringIO()
        try:                                          # an escape through the guard is THIS case's red, by name
            with contextlib.redirect_stdout(buf):
                rc = _crash_guarded(body)
        except BaseException as escaped:               # noqa: BLE001 — the guard's own leak is what is measured
            rc = f"ESCAPED the guard: {type(escaped).__name__}"
        del _LAST_CASE[_mark:]
        out = buf.getvalue()
        lines = out.split("\n")
        # Every `[FAIL] ` line, whole (redesign r1 Xm3/Cm3): exactly one, so a second, unattributable name is red.
        fails = [ln.lstrip() for ln in lines if ln.lstrip().startswith("[FAIL] ")]
        return rc, lines[0], fails, "    after case: the case before the crash" in lines

    _ok_buf = io.StringIO()
    with contextlib.redirect_stdout(_ok_buf):
        _ok_rc = _crash_guarded(lambda: 0)
    case("⭐ every red has a name: an exception, or a non-zero sys.exit, escaping the suite body prints "
         "`  [FAIL] <CRASH_CASE>` as its FIRST line and its ONLY `[FAIL]` line, then the last case; CRASH_CASE holds "
         "no `: got` separator; a clean body is untouched",
         [_raises(RuntimeError("boom")), _raises(SystemExit(3)), (_ok_rc, _ok_buf.getvalue()), ": got " in CRASH_CASE],
         [(1, "  [FAIL] " + CRASH_CASE, ["[FAIL] " + CRASH_CASE], True)] * 2 + [(0, ""), False])

    def bash(cmd):
        return {"tool_input": {"command": cmd}}

    case("a merge rebuilds EVERY page", pages_for(bash("gh pr merge 425 --squash"), table),
         ["backlog-table", "goal-tree", "goals"])
    case("⛔ a command that is not a merge rebuilds nothing", pages_for(bash("gh pr view 425"), table), [])
    # Z3: every input rounds 2 and 3 raised, with the verdict the substring test gives and why.
    case("⭐ Z3: real merges FIRE, however the shell around them is written",
         [may_merge(c) for c in ("cd x && gh pr merge 5", "a | gh pr merge 2", "ls; gh pr merge 3",
                                 "ls\ngh pr merge 7", "if true; then gh pr merge 433; fi",
                                 "echo '<<EOF'\ngh pr merge 433", 'X="a b" gh pr merge 433',
                                 'gh pr merge 5 --body "a; b && c"', "GH_HOST=x gh pr merge 3")],
         [True] * 9)
    case("⚠ Z3, STATED OVER-FIRE: text that only MENTIONS a merge fires too (one ~18 s rebuild each)",
         [may_merge(c) for c in ('echo "gh pr merge 433"', "# gh pr merge 433", "gh pr merge-base 433",
                                 "echo gh pr merged", 'echo ";" gh pr merge 433', "echo \\; gh pr merge 433",
                                 "false && gh pr merge 433", "true || gh pr merge 433",
                                 "cat <<'EOF'\ngh pr merge 433\nEOF", "cat <<'END DOC'\ngh pr merge 433\nEND DOC",
                                 "ls # then gh pr merge 5")],
         [True] * 11)
    case("an empty command does not fire", may_merge(""), False)
    # W1: a merge followed by a failing command reaches PostToolUseFailure, in the documented shape.
    failed = {"hook_event_name": "PostToolUseFailure", "tool_name": "Bash",
              "tool_input": {"command": "gh pr merge 433; false", "description": "merge"},
              "error": "Exit code 1", "is_interrupt": False}
    case("⭐ W1: a PostToolUseFailure payload for `gh pr merge 433; false` rebuilds every page",
         pages_for(failed, table), ["backlog-table", "goal-tree", "goals"])
    case("⛔ W1: a failure payload with no tool_input.command rebuilds nothing",
         [pages_for({"hook_event_name": "PostToolUseFailure", "tool_name": "Bash", "error": "x"}, table),
          pages_for({"hook_event_name": "PostToolUseFailure", "tool_input": {}}, table)], [[], []])
    case("W1: registration is read per event, Bash matcher only",
         registered_events({"hooks": {"PostToolUse": [{"matcher": "Bash", "hooks": [
             {"command": "bash x/run-hook.sh regen-pages.sh"}]}], "PostToolUseFailure": [{"matcher": "Edit",
             "hooks": [{"command": "bash x/run-hook.sh regen-pages.sh"}]}]}}), ["PostToolUse"])
    # ⚠ The real settings are read wherever `.claude/settings.json` exists — the repository, and CI. The
    # mutation harness stages `.claude/hooks/` but not settings.json, and only there is this case not run
    # (said on stdout). A MISSING settings.json in the real repository is refused by check-hook-commands
    # (CANNOT RUN), so a deleted file cannot pass for a registered one; a deleted ENTRY reddens this case.
    _settings = ROOT / ".claude" / "settings.json"
    if _settings.is_file():
        try:
            _real = registered_events(json.loads(_settings.read_text()))
        except (OSError, ValueError) as exc:
            _real = f"CANNOT RUN — {exc}"
        case("⭐ W1: the REAL settings.json registers the runner under BOTH events", _real, sorted(EVENTS))
    else:
        print("  NOT RUN (no .claude/settings.json in this tree): the real-settings registration case")
    case("⚠ Z3, STATED MISS: a merge spelled without the text `gh pr merge` does not fire",
         [may_merge(c) for c in ('"gh" pr merge 5', "gh  pr merge 1", 'eval "gh pr $verb 5"')],
         [False, False, False])
    case("an edit of the threads file rebuilds the goal tree alone",
         pages_for({"tool_input": {"file_path": "/x/y/docs/goal-threads.md"}}, table), ["goal-tree"])
    case("...also when the path is repo-relative",
         pages_for({"tool_input": {"file_path": "docs/goal-threads.md"}}, table), ["goal-tree"])
    case("⛔ another file named goal-threads.md elsewhere does not",
         pages_for({"tool_input": {"file_path": "/x/mydocs/goal-threads.md"}}, table), [])
    case("⛔ a payload that is not a dict rebuilds nothing", pages_for(["gh pr merge"], table), [])
    # 5.6–5.7 (dashboard-retire S1 Task 5): an ask file is a goal-tree source (its NEEDS YOU), so its edit
    # rebuilds the goal tree; a path that only CONTAINS the directory's name is not one.
    case("5.6 an edit under docs/asks rebuilds the goal tree",
         [pages_for({"tool_input": {"file_path": "/x/y/docs/asks/2026-11-25-a.md"}}, table),
          pages_for({"tool_input": {"file_path": "docs/asks/2026-11-25-a.md"}}, table)],
         [["goal-tree"], ["goal-tree"]])
    case("5.7 ⛔ a path that merely contains docs/asks does not",
         [pages_for({"tool_input": {"file_path": "/x/notes/docs/asks-old/x.md"}}, table),
          pages_for({"tool_input": {"file_path": "/x/mydocs/asks/x.md"}}, table)], [[], []])
    case("a threads edit rebuilds nothing when no goal-tree page is registered",
         pages_for({"tool_input": {"file_path": "docs/goal-threads.md"}}, {"backlog-table": "d.py"}), [])
    case("⛔ a tool_input that is not a dict rebuilds nothing",
         pages_for({"tool_input": "gh pr merge 1"}, table), [])

    calls = []

    def fake(script, timeout, tree):
        calls.append((script, timeout, tree))
        if script == "gen-backlog-page.py":
            return 1, "boom\nlast line"
        if script == "gen-goals-page.py":
            raise OSError("no such interpreter")
        if script == "goal-tree.py":
            return 124, "timed out after 120s"
        return 0, ""
    res = regen(["backlog-table", "goal-tree", "goals"], table, fake, timeout=7, tree=pathlib.Path("/fresh/t"))
    case("⭐ one failing, one hung and one crashing generator: EVERY page is still attempted",
         sorted(c[0] for c in calls), ["gen-backlog-page.py", "gen-goals-page.py", "goal-tree.py"])
    case("each generator gets its OWN timeout", sorted({c[1] for c in calls}), [7])
    case("⭐ backlog #408: every generator is handed the FRESH tree, never this checkout",
         sorted({str(c[2]) for c in calls}), ["/fresh/t"])
    case("results come back in the order asked, each with its exit code",
         [(r["page"], r["rc"]) for r in res], [("backlog-table", 1), ("goal-tree", 124), ("goals", -1)])
    case("a generator that raises is a named failure, not an exception",
         res[2]["tail"], "OSError: no such interpreter")
    lines = report(res, 3.2)
    case("the report counts what rebuilt and times every page",
         lines[0].startswith("↻ pages rebuilt: 0 of 3 in 3.2s (backlog-table "), True)
    case("⛔ every failure is NAMED with its exit code, and says the page is stale",
         [ln.split(" — ")[0] for ln in lines[1:]],
         ["⚠  backlog-table NOT rebuilt (exit 1)", "⚠  goal-tree NOT rebuilt (exit 124)",
          "⚠  goals NOT rebuilt (exit -1)"])
    case("the report names the commit it was built from when it knows one, and nothing when it does not",
         [report(res, 1.0, _SHA)[0].endswith(f" — built from origin/master {_SHA[:12]}"),
          " — built from" in report(res, 1.0)[0]], [True, False])
    case("a clean run reports no failure line",
         report(regen(["x"], {"x": "x.py"}, lambda s, t, w: (0, "")), 0.1)[1:], [])
    left_out = "goal tree page -> /p\nnot linked, no such page in /p: goals\n"
    case("explain wave 4 cut 4: a rebuilt page's line about links it left out is repeated, and a failed page's is not repeated twice",
         [report(regen(["x"], {"x": "x.py"}, lambda s, t, w: (rc, said)), 0.1)[1:]
          for rc, said in ((0, left_out), (0, left_out.replace("goals", "features")), (1, left_out))],
         [["x: not linked, no such page in /p: goals"], ["x: not linked, no such page in /p: features"],
          ["⚠  x NOT rebuilt (exit 1) — its page is STALE: goal tree page -> /p not linked, no such page in /p: goals"]])
    log = "goal tree: {} -> .claude/goal-tree-log.jsonl"
    kept, same = log.format("snapshot logged"), log.format("unchanged since the newest snapshot, not logged")
    long_ = "the page was refused: " + "x" * 200
    case("backlog #1136: a build of all pages repeats what the goal tree said of its snapshot, logged or unchanged, a failed "
         "build's too, and a failed build's words are not repeated twice",
         [report(regen(["goal-tree"], table, lambda s, t, w: (rc, f"{said}\ngoal tree page -> /p")), 0.1)[1:]
          for rc, said in ((0, kept), (0, same), (1, kept), (1, f"{kept}\n{long_}"), (1, f"{same}\n{long_}"))],
         [[f"goal-tree: {kept}"], [f"goal-tree: {same}"],
          [f"⚠  goal-tree NOT rebuilt (exit 1) — its page is STALE: {kept} goal tree page -> /p"],
          *[["⚠  goal-tree NOT rebuilt (exit 1) — its page is STALE: " + f"{long_} goal tree page -> /p"[-200:],
             f"goal-tree: {line}"] for line in (kept, same)]])
    case("nothing to rebuild launches nothing", regen([], table, fake), [])

    @contextlib.contextmanager
    def fake_tree():
        yield pathlib.Path("/fresh/t"), _SHA

    # backlog #493: every drive names a served directory of its own, so a failed-rebuild marker never lands beside
    # a real page — `main` writes one for each page that was not rebuilt.
    served_dir = pathlib.Path(tempfile.mkdtemp(prefix="regen-served-"))

    def drive(argv, stdin_text, run=fake, pages=table, tree_for=fake_tree, served=served_dir):
        # `served`: the directory the markers go to (main's `pages_dir`), never the owner's real pages.
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(argv, stdin=io.StringIO(stdin_text), run=run, pages=pages, tree_for=tree_for, pages_dir=served)
        return rc, buf.getvalue()
    rc, said = drive(["--hook"], json.dumps(bash("gh pr merge 9")))
    case("⛔ backlog #493: --hook exits 1 when a generator failed (it used to be 0), and the report reaches stdout",
         (rc, "NOT rebuilt" in said), (1, True))
    case("--hook on an unrelated command is silent and launches nothing",
         drive(["--hook"], json.dumps(bash("ls")), run=lambda s, t, w: 1 / 0), (0, ""))
    case("⛔ --hook on garbage stdin exits 0 and launches nothing",
         drive(["--hook"], "not json", run=lambda s, t, w: 1 / 0), (0, ""))
    rc_f, said_f = drive(["--hook"], json.dumps({"hook_event_name": "PostToolUseFailure", "error": "x"}),
                         run=lambda s, t, w: 1 / 0)
    case("⛔ W1: W1: --hook on a failure payload with no command exits 0 silently", (rc_f, said_f), (0, ""))

    class Broken(dict):
        def __iter__(self):
            raise RuntimeError("table unreadable")
    rc, said = drive(["--hook"], json.dumps(bash("gh pr merge 9")), pages=Broken(a="a.py"))
    case("⛔ backlog #493: --hook that cannot run at all exits 1 (it used to be 0), and SAYS the pages may be stale",
         (rc, "may be STALE" in said), (1, True))
    case("--all exits 1 when a page did not rebuild (it is a command, not a hook)",
         drive(["--all"], "", pages={"backlog-table": "gen-backlog-page.py"})[0], 1)
    with contextlib.redirect_stdout(io.StringIO()) as _quiet:
        rc_ok = main(["--all"], stdin=io.StringIO(""), run=lambda s, t, w: (0, ""), pages={"x": "x.py"},
                     tree_for=fake_tree, pages_dir=served_dir)
    case("--all exits 0 when every page rebuilt, and reports it",
         (rc_ok, _quiet.getvalue().startswith("↻ pages rebuilt: 1 of 1")), (0, True))

    # ── backlog #493: a failed rebuild is MARKED beside its page, and the marker goes when the page rebuilds ──────
    _mk = pathlib.Path(tempfile.mkdtemp(prefix="regen-mark-"))
    (_mk / "b.html.regen-failed").write_text("exit 1: an earlier failure\n")
    _said_mk = mark_pages([{"page": "a", "rc": 1, "tail": "boom\nlast line"}, {"page": "b", "rc": 0, "tail": ""}],
                          _mk)
    case("⛔ backlog #493: mark_pages leaves `<page>.html.regen-failed` beside a page NOT rebuilt (naming its exit) "
         "and removes it beside a page that was",
         ((_mk / "a.html.regen-failed").is_file()
          and (_mk / "a.html.regen-failed").read_text().startswith("exit 1: boom last line"),
          (_mk / "b.html.regen-failed").exists(), _said_mk),
         (True, False, ["⚠  FAILED banner raised on: a (it stays until the page rebuilds)"]))

    # ⛔ fix-493 post-review fold (check-fixture-variation): `since_ns` is PASSED THROUGH to `mark_failed`, driven at
    # TWO distinct dates in one case, so a mark_pages that drops or hard-codes it cannot pass. A fresh marker is dated
    # to `since_ns`; an OLDER existing marker is raised to it and rewritten; a NEWER one keeps its date and its note
    # (r2 Codex H1: a back-dated write never lowers a later failure's marker).
    def _dated_marks(since):
        d = pathlib.Path(tempfile.mkdtemp(prefix="regen-mark-since-"))
        (d / "older.html.regen-failed").write_text("exit 1: older\n")
        os.utime(d / "older.html.regen-failed", ns=(since - 10**9, since - 10**9))
        (d / "newer.html.regen-failed").write_text("exit 1: newer\n")
        os.utime(d / "newer.html.regen-failed", ns=(since + 10**9, since + 10**9))
        mark_pages([{"page": n, "rc": 1, "tail": "late"} for n in ("fresh", "older", "newer")], d, since_ns=since)
        return {n: ((d / f"{n}.html.regen-failed").stat().st_mtime_ns - since,
                    (d / f"{n}.html.regen-failed").read_text()) for n in ("fresh", "older", "newer")}
    _since_want = {"fresh": (0, "exit 1: late\n"), "older": (0, "exit 1: late\n"), "newer": (10**9, "exit 1: newer\n")}
    case("⛔ fix-493 fold: mark_pages dates each marker to the `since_ns` it is given (two distinct dates) — a fresh "
         "or older marker is set to it, a NEWER one keeps its date and note",
         [_dated_marks(1_600_000_000 * 10**9), _dated_marks(1_700_000_000 * 10**9)], [_since_want, _since_want])
    _mk2 =pathlib.Path(tempfile.mkdtemp(prefix="regen-mark-"))
    drive(["--hook"], json.dumps(bash("gh pr merge 9")), served=_mk2)
    _failed_after = sorted(p.name for p in _mk2.iterdir())
    drive(["--hook"], json.dumps(bash("gh pr merge 9")), run=lambda s, t, w: (0, ""), served=_mk2)
    case("⛔ backlog #493: a --hook run marks exactly the pages whose generator failed, and the next clean run "
         "removes every marker",
         (_failed_after, sorted(p.name for p in _mk2.iterdir())),
         (["backlog-table.html.regen-failed", "goal-tree.html.regen-failed", "goals.html.regen-failed"], []))

    # ⛔ fix-493 r1 (Codex H1, Claude L3): the markers are written while the tree lock is HELD. The fake tree records
    # the markers present at the moment it is let go: a run that marked after the release would show none there.
    _mk4 = pathlib.Path(tempfile.mkdtemp(prefix="regen-mark-"))
    _at_release: list = []

    @contextlib.contextmanager
    def releasing_tree():
        try:
            yield pathlib.Path("/fresh/t"), _SHA
        finally:
            _at_release.append(sorted(p.name for p in _mk4.iterdir()))
    drive(["--hook"], json.dumps(bash("gh pr merge 9")), tree_for=releasing_tree, served=_mk4)
    drive(["--hook"], json.dumps(bash("gh pr merge 9")), run=lambda s, t, w: (0, ""), tree_for=releasing_tree,
          served=_mk4)
    case("⛔ fix-493 r1 (Codex H1): a run's markers are written and removed BEFORE it lets go of the tree lock, so "
         "the next run's build cannot land between a build and the marker that describes it",
         _at_release,
         [["backlog-table.html.regen-failed", "goal-tree.html.regen-failed", "goals.html.regen-failed"], []])

    # ⛔ fix-493 r1 (Codex H1): a CANNOT RUN holds no lock when it marks, so its markers are BACK-DATED to the run's
    # start. Here another run rebuilt `goals` while this one waited and then could not run: that page is NEWER than
    # this run's start, so its marker is outranked; the two pages nobody rebuilt read as failed.
    _mk5 = pathlib.Path(tempfile.mkdtemp(prefix="regen-mark-"))
    for _n in table:
        (_mk5 / f"{_n}.html").write_text("<p>old</p>")
        os.utime(_mk5 / f"{_n}.html", (1, 1))

    @contextlib.contextmanager
    def rebuilt_while_waiting():
        (_mk5 / "goals.html").write_text("<p>rebuilt by another run while this one waited for the lock</p>")
        # Dated explicitly BETWEEN the run's start and its marking: Linux stamps a write from a coarse kernel clock
        # that can trail `time.time_ns()` by a few ms, so a bare write could read as OLDER than the start (red on CI,
        # PR #742). The sleeps put 20 ms before the page and 100 ms after it, both far above that lag; a page dated
        # after the marking instead would let a marker dated NOW pass too (the mutation's survivor, PR #742).
        time.sleep(0.02)
        _between = time.time_ns()
        os.utime(_mk5 / "goals.html", ns=(_between, _between))
        time.sleep(0.1)
        raise CannotRun("the tree lock stayed busy (fixture)")
        yield
    drive(["--hook"], json.dumps(bash("gh pr merge 9")), tree_for=rebuilt_while_waiting, served=_mk5)
    case("⛔ fix-493 r1 (Codex H1): a CANNOT RUN's marker is back-dated to the run's start — a page another run rebuilt "
         "meanwhile is not covered by a late FAILED banner, and the pages nobody rebuilt are",
         {n: _server().rebuild_failed(_mk5 / f"{n}.html") for n in sorted(table)},
         {"backlog-table": True, "goal-tree": True, "goals": False})

    # Backlog #946: the run's start is read from the clock that dates the PAGES. Linux stamps a file from a coarse clock
    # that trails `time.time_ns()`; here that lag is made 5 s, so the case is red on any machine. The page is a bare
    # write, with no `os.utime`; the sleep is more than one tick of that coarse clock and far below the lag.
    _mk6 = pathlib.Path(tempfile.mkdtemp(prefix="regen-mark-"))
    for _n in table:
        (_mk6 / f"{_n}.html").write_text("<p>old</p>")
        os.utime(_mk6 / f"{_n}.html", (1, 1))
    _real_ns = time.time_ns

    @contextlib.contextmanager
    def rebuilt_by_a_bare_write():
        time.sleep(0.02)
        (_mk6 / "goals.html").write_text("<p>rebuilt by another run just after this one began</p>")
        raise CannotRun("the tree lock stayed busy (fixture)")
        yield
    try:
        time.time_ns = lambda: _real_ns() + 5_000_000_000
        drive(["--hook"], json.dumps(bash("gh pr merge 9")), tree_for=rebuilt_by_a_bare_write, served=_mk6)
    finally:
        time.time_ns = _real_ns
    case("backlog #946: a page rebuilt just after a CANNOT RUN began shows no FAILED banner, though files are dated by "
         "a clock that trails the system's",
         {n: _server().rebuild_failed(_mk6 / f"{n}.html") for n in sorted(table)},
         {"backlog-table": True, "goal-tree": True, "goals": False})

    def _no_scratch():
        raise OSError(28, "No space left on device")
    try:
        time.time_ns = lambda: 946
        try:
            _fell_back: object = file_clock_ns(_no_scratch)
        except OSError as exc:
            _fell_back = f"raised {exc}"
        _by_file = file_clock_ns()
    finally:
        time.time_ns = _real_ns
    case("backlog #946: with no scratch file to read, the start is the system clock's, never a crash",
         (_fell_back, _by_file > 946), (946, True))

    # ⛔ fix-493 r1 (Codex M1, Claude L6): with no `pages_dir`, a marker goes beside the file the GENERATOR writes
    # (`generated_page`, GENERATED_DIR), never into the served ROOT. Both are redirected to two scratch dirs here, so
    # the case tells them apart and touches nothing real.
    _srv, _gd, _rd = _server(), pathlib.Path(tempfile.mkdtemp()), pathlib.Path(tempfile.mkdtemp())
    _saved_dirs = (_srv.GENERATED_DIR, _srv.ROOT)
    try:
        _srv.GENERATED_DIR, _srv.ROOT = _gd, _rd
        mark_pages([{"page": "p493", "rc": 1, "tail": "boom"}])
    finally:
        _srv.GENERATED_DIR, _srv.ROOT = _saved_dirs
    case("⛔ fix-493 r1 (Codex M1): a marker is written beside the generator's page (GENERATED_DIR), not in the "
         "server's ROOT, which EXPLAINER_SERVE_ROOT can point elsewhere",
         ((_gd / "p493.html.regen-failed").is_file(), sorted(p.name for p in _rd.iterdir())), (True, []))
    # ⛔ explain wave 2 Task 11 r1 (Codex CX-M2): gen-backlog-page writes under the SERVED root, so ITS marker goes
    # beside the page there — where `/_stale` reads — and nothing goes to GENERATED_DIR. Same two scratch dirs.
    _gd2, _rd2 = pathlib.Path(tempfile.mkdtemp()), pathlib.Path(tempfile.mkdtemp())
    (_rd2 / "backlog-table.html").write_text("<p>old</p>")
    os.utime(_rd2 / "backlog-table.html", (100, 100))
    try:
        _srv.GENERATED_DIR, _srv.ROOT = _gd2, _rd2
        mark_pages([{"page": "backlog-table", "rc": 1, "tail": "boom"}])
        _t11_failed = _srv.rebuild_failed(_rd2 / "backlog-table.html")
    finally:
        _srv.GENERATED_DIR, _srv.ROOT = _saved_dirs
    case("⛔ explain wave 2 Task 11 r1 (Codex CX-M2): backlog-table's marker is written beside its page under the "
         "served ROOT, so the served page reads FAILED; GENERATED_DIR is untouched",
         (_t11_failed, sorted(p.name for p in _gd2.iterdir())), (True, []))
    # The features page is written under the served root too, so its marker goes there; a passing rebuild takes it away.
    _gd3, _rd3 = pathlib.Path(tempfile.mkdtemp()), pathlib.Path(tempfile.mkdtemp())
    (_rd3 / "features.html").write_text("<p>old</p>")
    try:
        _srv.GENERATED_DIR, _srv.ROOT = _gd3, _rd3
        mark_pages([{"page": "features", "rc": 1, "tail": "boom"}])
        _j_failed = sorted(p.name for p in _rd3.iterdir())
        mark_pages([{"page": "features", "rc": 0, "tail": ""}])
        _j_passed = sorted(p.name for p in _rd3.iterdir())
    finally:
        _srv.GENERATED_DIR, _srv.ROOT = _saved_dirs
    case("explain wave 3 cut J: a failed features rebuild leaves its marker beside the page under the served root, a "
         "passing one takes it away, and GENERATED_DIR is untouched",
         (_j_failed, _j_passed, sorted(p.name for p in _gd3.iterdir())),
         (["features.html", "features.html.regen-failed"], ["features.html"], []))

    # ⛔ ...and the rule's premise, from an INDEPENDENT literal: every generator's default destination, and the
    # server's GENERATED_DIR, are `pathlib.Path.home() / "explainers"` — if a generator moves its output, the marker
    # would be written beside a page nothing serves, and this goes red.
    # Each generator is ASKED (`--print-out`, EXPLAINER_SERVE_ROOT removed, this process's HOME): its destination is
    # `default_out()`, brief-compose's `served_root`, read when it runs. With EXPLAINER_SERVE_ROOT SET it writes under that
    # root, and the server's `generated_page` (SERVED_ROOT_PAGES) says so — held by the next cases, which ask with it set.
    def _assigned(path, name):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        return [ast.unparse(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]

    def _asked_default(script):
        r = subprocess.run([sys.executable, str(SCRIPTS / script), "--print-out"], capture_output=True, text=True,
                           timeout=60, env={k: v for k, v in os.environ.items() if k != "EXPLAINER_SERVE_ROOT"})
        return [r.stdout.strip() if r.returncode == 0 else f"rc {r.returncode}: {r.stderr.strip()[-200:]}"]
    case("⛔ fix-493 r1 (Codex M1): every generator writes its page into the directory the markers go to — each answers "
         "`<home>/explainers/<page>.html` to --print-out with EXPLAINER_SERVE_ROOT unset, and the server's GENERATED_DIR "
         "is that folder",
         ({pg: _asked_default(sc) for pg, sc in sorted(REGENERABLE.items())},
          _assigned(SCRIPTS / "explainer-serve.py", "GENERATED_DIR")),
         ({pg: [str(pathlib.Path.home() / "explainers" / f"{pg}.html")]
           for pg in ("backlog-table", "features", "goal-tree", "goals")}, ["pathlib.Path.home() / 'explainers'"]))
    # ⛔ explain wave 2 Task 11 r1 (Codex CX-M2): the marker writer's answer and the generator's own, with the variable
    # SET to a scratch root — they must name ONE file. (A generator that stops honouring the root, or a server that
    # sends backlog-table's marker to GENERATED_DIR, turns this red.) Unset is the case above.
    _t11_root = pathlib.Path(tempfile.mkdtemp()).resolve()
    _t11_gen = subprocess.run([sys.executable, str(SCRIPTS / "gen-backlog-page.py"), "--print-out"],
                              capture_output=True, text=True, timeout=60,
                              env={**os.environ, "EXPLAINER_SERVE_ROOT": str(_t11_root)})
    _saved_root = _srv.ROOT
    try:
        _srv.ROOT = _t11_root
        _t11_marker_page = str(_srv.generated_page("backlog-table"))
    finally:
        _srv.ROOT = _saved_root
    case("⛔ explain wave 2 Task 11 r1 (Codex CX-M2): with EXPLAINER_SERVE_ROOT set, the server's generated_page for "
         "backlog-table and gen-backlog-page --print-out name the SAME file, under that root",
         (_t11_gen.returncode, _t11_gen.stdout.strip(), _t11_marker_page),
         (0, str(_t11_root / "backlog-table.html"), str(_t11_root / "backlog-table.html")))
    _j_gen = subprocess.run([sys.executable, str(SCRIPTS / "gen-features-page.py"), "--print-out"],
                            capture_output=True, text=True, timeout=60,
                            env={**os.environ, "EXPLAINER_SERVE_ROOT": str(_t11_root)})
    try:
        _srv.ROOT = _t11_root
        _j_marker_page = str(_srv.generated_page("features"))
    finally:
        _srv.ROOT = _saved_root
    case("explain wave 3 cut J: with EXPLAINER_SERVE_ROOT set, the server's generated_page for features and "
         "gen-features-page --print-out name the SAME file, under that root",
         (_j_gen.returncode, _j_gen.stdout.strip(), _j_marker_page),
         (0, str(_t11_root / "features.html"), str(_t11_root / "features.html")))

    def _goals_named(served):
        """(the goals generator's own answer, the server's), with the page root set to `served`."""
        r = subprocess.run([sys.executable, str(SCRIPTS / "gen-goals-page.py"), "--print-out"], capture_output=True,
                           text=True, timeout=60, env={**os.environ, "EXPLAINER_SERVE_ROOT": str(served)})
        try:
            _srv.ROOT = served
            return r.stdout.strip(), str(_srv.generated_page("goals"))
        finally:
            _srv.ROOT = _saved_root
    _g_roots = [_t11_root, pathlib.Path(tempfile.mkdtemp()).resolve()]
    case("backlog #1147: with EXPLAINER_SERVE_ROOT set, the server's generated_page for goals and gen-goals-page "
         "--print-out name the SAME file, under that root, two roots",
         [_goals_named(d) for d in _g_roots], [(str(d / "goals.html"),) * 2 for d in _g_roots])

    # ⛔ fix-493 r1 (Claude L4): a self-test call that names no `pages_dir` is REFUSED beside the real pages — said,
    # and nothing is written there. The "real" directory is itself a scratch dir for the case, so a mutant that drops
    # the refusal writes into scratch, never into the owner's ~/explainers.
    _srv, _hd = _server(), pathlib.Path(tempfile.mkdtemp())
    _saved_home = (_srv.GENERATED_DIR, _srv._HOME_GENERATED)
    try:
        _srv.GENERATED_DIR = _srv._HOME_GENERATED = _hd
        _said_l4 = mark_pages([{"page": "zz-fix493-never", "rc": 1, "tail": ""}])
    finally:
        _srv.GENERATED_DIR, _srv._HOME_GENERATED = _saved_home
    case("⛔ fix-493 r1 (Claude L4): inside the self-test, mark_pages refuses the REAL generated directory — it says so "
         "and writes nothing beside the owner's pages",
         (any("never writes beside a real page" in ln for ln in _said_l4), sorted(p.name for p in _hd.iterdir())),
         (True, []))
    # ⛔ explain wave 2 Task 11 r1: backlog-table's marker now goes beside the SERVED root, so the served root this
    # process found (`_IMPORT_ROOT`, the owner's EXPLAINER_SERVE_ROOT when set) is refused in the suite as well. Both
    # "real" directories are scratch here; GENERATED_DIR is a third, so only the served-root refusal can say it.
    _srv, _ir, _ig = _server(), pathlib.Path(tempfile.mkdtemp()), pathlib.Path(tempfile.mkdtemp())
    _saved_ir = (_srv.ROOT, _srv._IMPORT_ROOT, _srv.GENERATED_DIR)
    try:
        _srv.ROOT = _srv._IMPORT_ROOT = _ir
        _srv.GENERATED_DIR = _ig
        _said_ir = mark_pages([{"page": "backlog-table", "rc": 1, "tail": ""}])
    finally:
        _srv.ROOT, _srv._IMPORT_ROOT, _srv.GENERATED_DIR = _saved_ir
    case("⛔ explain wave 2 Task 11 r1: inside the self-test, mark_pages refuses the REAL served root too — the "
         "backlog page's marker is said NOT updated and nothing is written there",
         (any("never writes beside a real page" in ln for ln in _said_ir), sorted(p.name for p in _ir.iterdir())),
         (True, []))

    # ⛔ fix-493 r2 (Codex note): the refusal compares RESOLVED paths — a GENERATED_DIR that is a symlink to the real
    # directory is refused too (a lexical compare let it through). Both are scratch dirs.
    _srv, _hr = _server(), pathlib.Path(tempfile.mkdtemp())
    _hl = pathlib.Path(tempfile.mkdtemp()) / "link"
    _hl.symlink_to(_hr, target_is_directory=True)
    _saved_home = (_srv.GENERATED_DIR, _srv._HOME_GENERATED)
    try:
        _srv.GENERATED_DIR, _srv._HOME_GENERATED = _hl, _hr
        _said_r2 = mark_pages([{"page": "zz-fix493-never", "rc": 1, "tail": ""}])
    finally:
        _srv.GENERATED_DIR, _srv._HOME_GENERATED = _saved_home
    case("fix-493 r2: inside the self-test, mark_pages refuses a SYMLINK to the real generated directory too",
         (any("never writes beside a real page" in ln for ln in _said_r2), sorted(p.name for p in _hr.iterdir())),
         (True, []))

    # ⛔ fix-493 r1 (Claude L1): a crash after the pages were named marks them, so the banner says what the
    # "pages NOT rebuilt" line says.
    _mk7 = pathlib.Path(tempfile.mkdtemp(prefix="regen-mark-"))

    def _serve_line_raises(t, s):
        raise RuntimeError("serve copy exploded (fixture)")
    with contextlib.redirect_stdout(io.StringIO()) as _crash_out:
        _rc7 = main(["--hook"], stdin=io.StringIO(json.dumps(bash("gh pr merge 9"))), run=fake, pages=table,
                    tree_for=fake_tree, serve_line=_serve_line_raises, pages_dir=_mk7)
    case("⛔ fix-493 r1 (Claude L1): a run that crashes after naming its pages marks every one of them, and says so",
         (_rc7, sorted(p.name for p in _mk7.iterdir()), "FAILED banner raised on" in _crash_out.getvalue()),
         (1, ["backlog-table.html.regen-failed", "goal-tree.html.regen-failed", "goals.html.regen-failed"], True))

    # ⛔ fix-493 r1 (Claude L2): an EDIT hook's CANNOT RUN is "could not check" — exit CANNOT_CHECK, no marker —
    # since an edit does not move origin/master. A generator that itself exits 75 there is reported as 1.
    _mk6 = pathlib.Path(tempfile.mkdtemp(prefix="regen-mark-"))

    @contextlib.contextmanager
    def offline_tree():
        raise CannotRun("`git fetch origin master` failed (exit 128: offline)")
        yield
    _rc6, _said6 = drive(["--page", "goals", "--after-edit"], "", tree_for=offline_tree, served=_mk6)
    _left6 = sorted(p.name for p in _mk6.iterdir())
    _rc75 = drive(["--page", "goals", "--after-edit"], "", run=lambda s, t, w: (75, "x"))[0]
    case("⛔ fix-493 r1 (Claude L2): `--page --after-edit` that CANNOT RUN exits 75 (could not check), raises no FAILED "
         "banner and says the page is unchanged; a generator's own 75 there reads as 1",
         (_rc6, _left6, "NOT checked" in _said6, _rc75), (75, [], True, 1))

    # ── backlog #493: THE FOUR SHELL HOOKS, RUN. Each is copied into a scratch repository whose
    # `scripts/regen-pages.py` (and, for the backlog hook, `scripts/gen-backlog-page.py`) is a FAKE that exits with
    # the code the case names — so no case reaches a real generator or a real page. `$HOME` is scratch too.
    # FAILS IF a runner failure exits 0, or leaves its message on stdout (PostToolUse stdout at exit 0 reaches
    # nobody — measured 2026-09-11, the GROUPS refusal), or a success writes to stderr or exits non-zero.
    _HOOKS_493 = {"regen-backlog-page.sh": "docs/backlog.md", "regen-goals-page.sh": "docs/adr/0001-x.md",
                  "regen-features-page.sh": "docs/features.md", "regen-pages.sh": "docs/goal-threads.md"}

    def run_hook_493(name, regen_rc, val_rc=0, rel=None):
        src = ROOT / ".claude" / "hooks" / name
        if not src.is_file():
            return ("CANNOT RUN", f"{src} is absent from this tree")
        w = pathlib.Path(tempfile.mkdtemp(prefix="regen-hook-"))
        (w / ".claude" / "hooks").mkdir(parents=True)
        shutil.copy2(src, w / ".claude" / "hooks" / name)
        (w / "scripts").mkdir()
        (w / "docs").mkdir()
        (w / "docs" / "backlog.md").write_text("# backlog\n")
        (w / "home" / "explainers").mkdir(parents=True)
        for script, code in (("regen-pages.py", regen_rc), ("gen-backlog-page.py", val_rc)):
            # explain wave 2 Task 11: the backlog hook ASKS the generator for the page's path (`--print-out`), so the
            # fake answers it the way the real one does with EXPLAINER_SERVE_ROOT unset: <HOME>/explainers/….
            (w / "scripts" / script).write_text(
                "import os, sys\nif '--print-out' in sys.argv:\n"
                "    print(os.path.join(os.environ['HOME'], 'explainers', 'backlog-table.html'))\n    sys.exit(0)\n"
                f"sys.stdin.close()\nprint('fake {script}: the generator raised' if {code} else "
                f"'fake {script}: ok')\nsys.exit({code})\n")
        payload = json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Edit",
                              "tool_input": {"file_path": str(w / (rel or _HOOKS_493[name])),
                                             "command": "gh pr merge 9"}})
        p = subprocess.run(["bash", str(w / ".claude" / "hooks" / name)], input=payload, capture_output=True,
                           text=True, timeout=60, cwd=w, env={**os.environ, "HOME": str(w / "home")})
        return p.returncode, p.stdout, p.stderr
    _fail_493 = {n: run_hook_493(n, 1) for n in _HOOKS_493}
    case("⛔ backlog #493: each of the four regen hooks, when its runner FAILS, exits 2 with the STALE message on "
         "stderr (the PostToolUse channel the model sees) and nothing on stdout",
         {n: (r[0], "STALE" in r[-1], r[1] if len(r) == 3 else r) for n, r in _fail_493.items()},
         {n: (2, True, "") for n in _HOOKS_493})
    _ok_493 = {n: run_hook_493(n, 0) for n in _HOOKS_493}
    case("backlog #493: each of the four regen hooks, when its runner succeeds, exits 0 and writes nothing to stderr",
         {n: (r[0], r[-1]) for n, r in _ok_493.items()}, {n: (0, "") for n in _HOOKS_493})
    _val_493 = run_hook_493("regen-backlog-page.sh", 0, val_rc=1)
    case("⛔ backlog #493: regen-backlog-page.sh exits 2 with the refusal on stderr when THIS checkout's generator "
         "rejects the edit (the GROUPS refusal), even though the page itself was published",
         (_val_493[0], "FAILS the backlog generator" in _val_493[-1]), (2, True))
    _edit_hooks_493 = ("regen-backlog-page.sh", "regen-goals-page.sh", "regen-features-page.sh")
    _check_493 = {n: run_hook_493(n, CANNOT_CHECK) for n in _edit_hooks_493}
    case("⛔ fix-493 r1 (Claude L2): each EDIT hook, when its runner could not check (exit 75), exits 2 saying the page "
         "could NOT be checked and is unchanged — never \"now STALE\"",
         {n: (r[0], "could NOT be checked" in r[-1], "STALE" in r[-1]) for n, r in _check_493.items()},
         {n: (2, True, False) for n in _edit_hooks_493})
    # explain wave 2 Task 12 r1 (Claude L3): the backlog hook's "If this is a coverage refusal" hint is keyed on the
    # validation run's rc. rc 1 is a shape refusal (a coverage refusal among them), so the hint follows it. rc 2 is the
    # generator's "refused before building" class (no backlog, an unreadable or non-UTF-8 one, a bad page root), whose
    # REFUSED line names its own remedy, so the hint must not follow it. Both exit 2 with the refusal on stderr.
    # The case lives HERE, not in the generator's suite: plan Task 14 takes the hook out of that suite's text.
    _hint_493 = {v: run_hook_493("regen-backlog-page.sh", 0, val_rc=v) for v in (1, 2)}
    case("explain wave 2 Task 12 r1 (Claude L3): regen-backlog-page.sh prints the coverage-refusal hint when the "
         "generator refuses with rc 1, and NOT when it refuses with rc 2; both exit 2 with the refusal on stderr",
         {v: (r[0], "FAILS the backlog generator" in r[-1], "coverage refusal" in r[-1]) for v, r in _hint_493.items()},
         {1: (2, True, True), 2: (2, True, False)})

    # ⛔ explain-w2-t10 r2 (Codex CX2-M1): docs/backlog-page.json IS A SOURCE OF THE BACKLOG PAGE (plan Task 10 moved
    # the groups, framing and dependency map into it), so regen-backlog-page.sh must fire on it by NAME and by MTIME,
    # exactly as on docs/backlog.md and the generator (the hook's PM-3). MEASURED at f64cd4603: an invalid data file
    # written while the page was newer than backlog.md and the generator — rc 0, silent, never validated.
    # A scratch repository as above. Its FAKE generator leaves a `gen-ran` file, refuses (rc 2, one line) a data file
    # that is not JSON, and prints an absent-file note like the real one; the fake publisher succeeds. Mtimes are
    # SET: backlog.md and the generator at T0, the page at T1 > T0, the data file at T2 > T1 when `data_newer`, else T0.
    # FAILS IF the data file's NAME (case arm) or its MTIME (sources_sig) stops reaching the hook, if an invalid edit
    # is not warned on stderr with exit 2, or if an ABSENT data file breaks the mtime read or reads as stale forever.
    def run_backlog_hook_t10(file_rel, data, data_newer=True, backlog_newer=False):
        src = ROOT / ".claude" / "hooks" / "regen-backlog-page.sh"
        if not src.is_file():
            return ("CANNOT RUN", f"{src} is absent from this tree")
        w = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="regen-hook-t10-")))
        try:
            (w / ".claude" / "hooks").mkdir(parents=True)
            shutil.copy2(src, w / ".claude" / "hooks" / src.name)
            (w / "scripts").mkdir()
            (w / "docs").mkdir()
            (w / "home" / "explainers").mkdir(parents=True)
            (w / "docs" / "backlog.md").write_text("# backlog\n")
            (w / "scripts" / "regen-pages.py").write_text("import sys\nprint('fake regen-pages.py: ok')\n")
            (w / "scripts" / "gen-backlog-page.py").write_text(
                "import json, os, pathlib, sys\n"
                "if '--print-out' in sys.argv:   # explain wave 2 Task 11: the hook asks for the page's path\n"
                "    print(os.path.join(os.environ['HOME'], 'explainers', 'backlog-table.html'))\n"
                "    sys.exit(0)\n"
                "root = pathlib.Path(__file__).resolve().parent.parent\n"
                "(root / 'gen-ran').write_text('1')\n"
                "p = root / 'docs' / 'backlog-page.json'\n"
                "if not p.exists():\n"
                "    print('no docs/backlog-page.json — the page was built without its groups and dependencies "
                "(absent means empty)')\n"
                "    sys.exit(0)\n"
                "try:\n"
                "    json.loads(p.read_text())\n"
                "except ValueError as e:\n"
                "    print(f'gen-backlog-page: REFUSED — docs/backlog-page.json is not valid JSON ({e})')\n"
                "    sys.exit(2)\n")
            page = w / "home" / "explainers" / "backlog-table.html"
            page.write_text("<html></html>")
            if data is not None:
                (w / "docs" / "backlog-page.json").write_text(data)
            t0, t1, t2 = 1_000_000_000, 2_000_000_000, 3_000_000_000
            os.utime(w / "docs" / "backlog.md", (t2 if backlog_newer else t0,) * 2)
            os.utime(w / "scripts" / "gen-backlog-page.py", (t0, t0))
            os.utime(page, (t1, t1))
            if data is not None:
                os.utime(w / "docs" / "backlog-page.json", (t2 if data_newer else t0,) * 2)
            payload = json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Edit",
                                  "tool_input": {"file_path": str(w / file_rel)}})
            p = subprocess.run(["bash", str(w / ".claude" / "hooks" / src.name)], input=payload,
                               capture_output=True, text=True, timeout=60, cwd=w,
                               env={**os.environ, "HOME": str(w / "home")})
            return p.returncode, (w / "gen-ran").exists(), p.stdout, p.stderr
        finally:
            shutil.rmtree(w, ignore_errors=True)

    _t10_bad = run_backlog_hook_t10("docs/backlog-page.json", "{not json")
    case("⛔ explain-w2-t10 r2 CX2-M1: an INVALID docs/backlog-page.json written while the page is newer than backlog.md "
         "and the generator is validated: exit 2, the generator's refusal line relayed on stderr",
         (_t10_bad[0], _t10_bad[1:2], "FAILS the backlog generator" in _t10_bad[-1],
          "REFUSED — docs/backlog-page.json is not valid JSON" in _t10_bad[-1]),
         (2, (True,), True, True))
    _t10_arm = run_backlog_hook_t10("docs/backlog-page.json", "{}", data_newer=False)
    case("⛔ explain-w2-t10 r2 CX2-M1: a VALID edit NAMING docs/backlog-page.json regenerates even when no source is "
         "newer than the page (the case arm, alone)",
         (_t10_arm[0], _t10_arm[1:2], "rebuilt from origin/master" in _t10_arm[2], _t10_arm[-1]),
         (0, (True,), True, ""))
    _t10_sig = run_backlog_hook_t10("docs/notes.md", "{}", data_newer=True)
    case("⛔ explain-w2-t10 r2 CX2-M1: docs/backlog-page.json NEWER than the page makes any tool call regenerate (the "
         "mtime arm, alone: an edit through Bash names no file)",
         (_t10_sig[0], _t10_sig[1:2], "rebuilt from origin/master" in _t10_sig[2], _t10_sig[-1]),
         (0, (True,), True, ""))
    _t10_absent = [run_backlog_hook_t10("docs/notes.md", None)[:2],
                   run_backlog_hook_t10("docs/notes.md", None, backlog_newer=True)[:2]]
    case("⛔ explain-w2-t10 r2 CX2-M1: an ABSENT docs/backlog-page.json (absent means empty) neither makes every tool "
         "call regenerate nor breaks the mtime read: page newer -> nothing runs; backlog.md newer -> it regenerates",
         _t10_absent, [(0, False), (0, True)])
    # The goals page reads its roots and depends from the same file since plan Task 9, so its hook fires on it too.
    _t10_goals = run_hook_493("regen-goals-page.sh", 0, rel="docs/backlog-page.json")
    case("⛔ explain-w2-t10 r2 (class search): an edit NAMING docs/backlog-page.json rebuilds /goals — its roots and "
         "depends live there since plan Task 9, as they once lived in gen-backlog-page.py, which the hook names",
         (_t10_goals[0], "goals rebuilt from origin/master" in _t10_goals[1]), (0, True))
    # ⛔ explain wave 2 Task 11, behaviour 6: THE HOOK REPORTS THE PATH THE GENERATOR WRITES. The hook no longer holds
    # `$HOME/explainers`; it asks `gen-backlog-page.py --print-out`. A scratch repository as above, HOME `<w>/home`,
    # EXPLAINER_SERVE_ROOT `<w>/<serve>` (unset when None) — and the shim generator hands `--print-out` to the REAL
    # one in this tree (so the path is `served_root`'s, the one rule), while any other run is a fake validation that
    # leaves `gen-ran` and exits `val_rc`. The fake publisher succeeds. With `page_present` the page sits in the served
    # root, newer than every source. Returns (rc, gen-ran?, every file left under home/ and pages/, stderr).
    # FAILS IF the hook reads its page anywhere but where the generator writes: a fresh page under a set root reads as
    # stale, a failed validation's marker lands under <HOME>/explainers, or a refused root is not said with exit 2.
    def run_backlog_hook_t11(serve, page_present, val_rc, noise=False, backlog=True):
        """`noise`: the generator's --print-out also writes a line to STDERR (Task 11 r1, Claude L2). `backlog=False`:
        the project has no docs/backlog.md (Claude L3). The result gains the count of --print-out calls when either
        is asked for."""
        src = ROOT / ".claude" / "hooks" / "regen-backlog-page.sh"
        real = ROOT / "scripts" / "gen-backlog-page.py"
        if not (src.is_file() and real.is_file()):
            return ("CANNOT RUN", f"{src} or {real} is absent from this tree")
        w = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="regen-hook-t11-")))
        try:
            (w / ".claude" / "hooks").mkdir(parents=True)
            shutil.copy2(src, w / ".claude" / "hooks" / src.name)
            for d in ("scripts", "docs", "home/explainers", "pages"):   # both roots exist: only the path decides
                (w / d).mkdir(parents=True)
            (w / "afile").write_text("not a directory\n")
            if backlog:
                (w / "docs" / "backlog.md").write_text("# backlog\n")
            (w / "scripts" / "regen-pages.py").write_text("print('fake regen-pages.py: ok')\n")
            (w / "scripts" / "gen-backlog-page.py").write_text(
                "import os, pathlib, subprocess, sys\n"
                "if '--print-out' in sys.argv:\n"
                "    with open(pathlib.Path(__file__).resolve().parent.parent / 'asked', 'a') as f: f.write('1')\n"
                + (f"    print('DeprecationWarning: noise on stderr', file=sys.stderr, flush=True)\n" if noise else "")
                + f"    sys.exit(subprocess.run([sys.executable, {str(real)!r}, '--print-out']).returncode)\n"
                "(pathlib.Path(__file__).resolve().parent.parent / 'gen-ran').write_text('1')\n"
                f"print('fake validation: ' + ('REFUSED' if {val_rc} else 'ok'))\nsys.exit({val_rc})\n")
            t0 = 1_000_000_000
            for f in (w / "docs" / "backlog.md", w / "scripts" / "gen-backlog-page.py"):
                if f.exists():
                    os.utime(f, (t0, t0))
            if page_present:
                page = (w / serve if serve else w / "home" / "explainers") / "backlog-table.html"
                page.write_text("<html></html>")
                os.utime(page, (2 * t0, 2 * t0))
            before = set(w.rglob("*"))
            env = {k: v for k, v in os.environ.items() if k != "EXPLAINER_SERVE_ROOT"}
            env["HOME"] = str(w / "home")
            if serve:
                env["EXPLAINER_SERVE_ROOT"] = str(w / serve)
            payload = json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Edit",
                                  "tool_input": {"file_path": str(w / "docs" / "notes.md")}})
            p = subprocess.run(["bash", str(w / ".claude" / "hooks" / src.name)], input=payload,
                               capture_output=True, text=True, timeout=60, cwd=w, env=env)
            left = sorted(str(q.relative_to(w)) for q in set(w.rglob("*")) - before
                          if q.parts[len(w.parts)] in ("home", "pages") and "__pycache__" not in q.parts)
            got = (p.returncode, (w / "gen-ran").exists(), left, p.stderr.replace(str(w), "<w>"))
            if noise or not backlog:
                got += (len((w / "asked").read_text()) if (w / "asked").exists() else 0,)
            return got
        finally:
            shutil.rmtree(w, ignore_errors=True)

    _t11_fresh = run_backlog_hook_t11("pages", True, 0)
    case("⛔ explain wave 2 Task 11 behaviour 6: with EXPLAINER_SERVE_ROOT set, a page in THAT root newer than every "
         "source is fresh — the hook reads the path the generator writes, so nothing runs and nothing is written",
         _t11_fresh, (0, False, [], ""))
    _t11_fail = [run_backlog_hook_t11("pages", False, 1)[:3], run_backlog_hook_t11(None, False, 1)[:3]]
    case("⛔ explain wave 2 Task 11 behaviour 6: no page yet and a validation that fails — the failure marker lands "
         "beside the page the generator would write: in EXPLAINER_SERVE_ROOT when set (nothing under <HOME>), in "
         "<HOME>/explainers when not",
         _t11_fail, [(2, True, ["pages/backlog-table.html.failed-for"]),
                     (2, True, ["home/explainers/backlog-table.html.failed-for"])])
    _t11_bad = run_backlog_hook_t11("afile", False, 0)
    case("⛔ explain wave 2 Task 11 behaviour 6: EXPLAINER_SERVE_ROOT naming a FILE — the hook says served_root's "
         "refusal on stderr and exits 2; nothing is validated, nothing written",
         (_t11_bad[:3], "EXPLAINER_SERVE_ROOT names a file, not a directory: <w>/afile" in _t11_bad[-1]),
         ((2, False, []), True))
    # ⛔ explain wave 2 Task 11 r1 (Claude L2): the path is the generator's STDOUT. A warning it prints on stderr
    # (a DeprecationWarning) no longer becomes part of the path — before, "the page" was "<warning>\n<path>", never a
    # file, so a fresh page read as missing and every tool call ran the validation. Fresh, as _t11_fresh, plus noise.
    _t11_noise = run_backlog_hook_t11("pages", True, 0, noise=True)
    case("⛔ explain wave 2 Task 11 r1 (Claude L2): a generator that also writes to stderr while answering --print-out "
         "does not corrupt the page path — the fresh page is still fresh, nothing runs, nothing is written",
         _t11_noise[:3] + _t11_noise[4:], (0, False, [], 1))
    # ⛔ explain wave 2 Task 11 r1 (Claude L3): the path is asked only AFTER the trigger check — a project with no
    # docs/backlog.md (the mtime arm's first test) never calls the generator, where before every tool call did.
    # The control is the case above: with a backlog, the mtime arm asks exactly once.
    _t11_nobl = run_backlog_hook_t11("pages", True, 0, backlog=False)
    case("⛔ explain wave 2 Task 11 r1 (Claude L3): with no docs/backlog.md the hook never asks the generator for the "
         "page path (0 calls), runs nothing and exits 0",
         _t11_nobl[:3] + _t11_nobl[4:], (0, False, [], 0))

    # ⛔ explain wave 2 Task 11 r3 (Claude M1): A MARKER WITH NO DIRECTORY TO LIVE IN. The served root is the project's
    # own docs/explainers and it does not exist yet (served_root returns it all the same), and the publish fails
    # before anything made it — offline, CANNOT RUN. The `.failed-for` beside the page cannot be written, so before
    # this fix it failed with only bash's redirect error, and EVERY later tool call rebuilt (a ~43 s fetch, clone and
    # generate each, measured in the r3 review). Now the hook records the failed combination in
    # `.claude/backlog-table.failed-for` (keyed by the page path), says so once, and a later tool call short-circuits.
    # Three calls in one world: a backlog edit while publishing fails (75, then rc 2 and a message naming the
    # fallback), an unrelated edit (the short-circuit: nothing runs, rc 0, silent), and a backlog edit once publishing
    # succeeds (rc 0, the fallback removed). Returns, per call, (rc, publisher runs so far, fallback present?,
    # "fallback" named on stderr?).
    def run_backlog_hook_noroot():
        src = ROOT / ".claude" / "hooks" / "regen-backlog-page.sh"
        real = ROOT / "scripts" / "gen-backlog-page.py"
        if not (src.is_file() and real.is_file()):
            return ("CANNOT RUN", f"{src} or {real} is absent from this tree")
        w = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="regen-hook-noroot-")))
        try:
            (w / ".claude" / "hooks").mkdir(parents=True)
            shutil.copy2(src, w / ".claude" / "hooks" / src.name)
            for d in ("scripts", "docs", "home"):
                (w / d).mkdir(parents=True)
            (w / "docs" / "backlog.md").write_text("# backlog\n")
            (w / "pub-rc").write_text("75")
            (w / "scripts" / "regen-pages.py").write_text(
                "import pathlib, sys\nw = pathlib.Path(__file__).resolve().parent.parent\n"
                "with open(w / 'pub-ran', 'a') as f: f.write('1')\n"
                "rc = int((w / 'pub-rc').read_text())\nprint('fake regen-pages.py: ' + ('ok' if rc == 0 else 'CANNOT RUN'))\n"
                "sys.exit(rc)\n")
            (w / "scripts" / "gen-backlog-page.py").write_text(
                "import subprocess, sys\n"
                "if '--print-out' in sys.argv:\n"
                f"    sys.exit(subprocess.run([sys.executable, {str(real)!r}, '--print-out']).returncode)\n"
                "print('fake validation: ok')\n")
            env = {k: v for k, v in os.environ.items() if k != "EXPLAINER_SERVE_ROOT"}
            env["HOME"], env["EXPLAINER_SERVE_ROOT"] = str(w / "home"), "docs/explainers"
            alt = w / ".claude" / "backlog-table.failed-for"
            got = []
            for rel, pub_rc in (("docs/backlog.md", "75"), ("docs/notes.md", "75"), ("docs/backlog.md", "0")):
                (w / "pub-rc").write_text(pub_rc)
                payload = json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Edit",
                                      "tool_input": {"file_path": str(w / rel)}})
                p = subprocess.run(["bash", str(w / ".claude" / "hooks" / src.name)], input=payload,
                                   capture_output=True, text=True, timeout=60, cwd=w, env=env)
                got.append((p.returncode, len((w / "pub-ran").read_text()) if (w / "pub-ran").exists() else 0,
                            alt.exists(), str(alt) in p.stderr))
            return got
        finally:
            shutil.rmtree(w, ignore_errors=True)

    case("⛔ explain wave 2 Task 11 r3 (Claude M1): a failed publish whose marker has no directory (the project's own "
         "docs/explainers not made yet) is recorded in .claude/backlog-table.failed-for and SAID, the next unrelated "
         "tool call rebuilds nothing, and a later success removes it",
         run_backlog_hook_noroot(), [(2, 1, True, True), (0, 1, True, False), (0, 2, False, False)])
    # ⟳ dashboard-retire S3: the dashboard page retired, so the real table is the four live pages.
    # ⟳ explain wave 1 plan Task 4 review r1 (Codex Medium, Claude H1): THIS case is the one check of the runner's
    # REAL tables — the server's suite now registers a fixture of its own, so its coverage cases read that. Before
    # Task 4 they read these tables; dropping them here lost five reds, not moved them. So it asserts all three:
    # every live page declares its sources (keys equal, no page missing), every source is one `/_stale` can read
    # (the server's own `unwatchable` rule: a real file, or a DIR_SOURCES directory), an empty source list only
    # where the server's STALE_EXEMPT names a reason, and the goal tree's backlog #497 bound of 60 s.
    _live = ["backlog-table", "features", "goal-tree", "goals"]
    _exempt = _server().STALE_EXEMPT
    case("the real page tables are the runner's own: the four live pages (the retired dashboard absent), each "
         "declaring sources /_stale can read (empty only where STALE_EXEMPT says why), and the goal tree's 60 s bound",
         (sorted(regenerable()), "dashboard" in regenerable(), sorted(PAGE_SOURCES),
          _server().unwatchable(PAGE_SOURCES, ROOT), sorted(k for k, v in PAGE_SOURCES.items() if not v),
          REGEN_TIMEOUTS),
         (_live, False, _live, [], sorted(k for k, why in _exempt.items() if why), {"goal-tree": 60}))

    # Comprehensibility suite spec §4 (round 1, M7): `/_stale` must watch a file the goals page is BUILT from. It
    # once watched docs/roadmap-to-launch.md, which gen-goals-page.py never reads. Read from the generator's SOURCE
    # TEXT, so a source it stops naming goes red here.
    try:
        _goals_gen = (ROOT / "scripts" / REGENERABLE["goals"]).read_text(encoding="utf-8")
    except OSError as e:
        _goals_gen = f"unreadable: {e}"
    case("every path in PAGE_SOURCES[\"goals\"] occurs in gen-goals-page.py, and docs/features.md is one of them",
         ([p for p in PAGE_SOURCES["goals"] if p not in _goals_gen], "docs/features.md" in PAGE_SOURCES["goals"]),
         ([], True))
    # ⚠ BOUND of the case above (comp-suite S1 r1, Claude LOW-1): "occurs in the TEXT" — a CANNOT RUN message or the
    # page's legend satisfies it. This one asks the generator's CODE: every goals source is built as a path
    # expression `DOCS / "<name>"` (an AST node, so a comment, a docstring or a message cannot answer it). Still a
    # bound: a path CONSTRUCTED, not proven read — the staleness case below is the behavioural half.
    try:
        _built = {"docs/" + n.right.value for n in ast.walk(ast.parse(_goals_gen))
                  if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) and isinstance(n.left, ast.Name)
                  and n.left.id == "DOCS" and isinstance(n.right, ast.Constant) and isinstance(n.right.value, str)}
    except SyntaxError as e:
        _built = {f"unparsable: {e}"}
    case("every path in PAGE_SOURCES[\"goals\"] is BUILT in gen-goals-page.py's code as DOCS / \"<name>\", not only "
         "named in its text",
         [p for p in PAGE_SOURCES["goals"] if p not in _built], [])

    # ⛔ comp-suite S1 r1 (MEDIUM, both halves): gen-goals-page.py's `main` refuses to run without
    # docs/goal-threads.md and attaches every node's owner requests from it, so an edit there must light `/_stale` on
    # /goals. It once watched features.md alone: threads newer than the page, features older, answered "fresh".
    # A FIXTURE WORLD with both files written whatever PAGE_SOURCES says (an independent literal, never the map's own
    # list), and the identity control in the same case: both older than the page is "fresh". The verdict is the
    # server's own `source_mtime` / `watchable` / `stale_verdict` over the REAL PAGE_SOURCES["goals"].
    # ⚠ BOUND: the handler's `max(...)` over those three is one line inlined in `/_stale`, restated here — a change to
    # that line is the server suite's (`_drive_stale`), not this case's.
    _sw = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="regen-goals-stale-")))
    try:
        (_sw / "docs").mkdir()
        for _n in ("docs/features.md", "docs/goal-threads.md", "goals.html"):
            (_sw / _n).write_text("x", encoding="utf-8")

        def _goals_verdict(features_ns: int, threads_ns: int) -> str:
            os.utime(_sw / "goals.html", ns=(200_000_000_000, 200_000_000_000))
            os.utime(_sw / "docs/features.md", ns=(features_ns, features_ns))
            os.utime(_sw / "docs/goal-threads.md", ns=(threads_ns, threads_ns))
            newest, src = max(_server().source_mtime(_sw / s, s) for s in PAGE_SOURCES["goals"]
                              if _server().watchable(_sw, s))
            v = _server().stale_verdict((_sw / "goals.html").stat().st_mtime_ns, newest)
            return v if v == "fresh" else f"{v} {src}"
        _gv = [_goals_verdict(100_000_000_000, 300_000_000_000), _goals_verdict(100_000_000_000, 100_000_000_000)]
    except (OSError, ValueError) as e:
        _gv = [f"CANNOT RUN — {e}"]
    finally:
        shutil.rmtree(_sw, ignore_errors=True)
    case("⛔ /goals is STALE when docs/goal-threads.md is newer than the page and docs/features.md older (and fresh "
         "when both are older)", _gv, ["stale docs/goal-threads.md", "fresh"])

    # ⛔ explain-w2-t10 r2 (class search for Codex CX2-M1): docs/backlog-page.json is a source of /backlog-table (plan
    # Task 10) and of /goals (plan Task 9), so a data file newer than either page lights its `/_stale` banner. A FIXTURE
    # WORLD with every file written (an independent literal), every other source older than the page, and the two
    # controls in the same case: the data file older is "fresh", and the data file ABSENT is "fresh" (absent means
    # empty, spec Q2-A) rather than a crash. Same verdict path, and the same BOUND, as the /goals case above.
    _dw = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="regen-data-stale-")))
    try:
        (_dw / "docs").mkdir()
        for _n in ("docs/backlog.md", "docs/features.md", "docs/goal-threads.md", "page.html"):
            (_dw / _n).write_text("x", encoding="utf-8")
            os.utime(_dw / _n, ns=(100_000_000_000, 100_000_000_000))
        os.utime(_dw / "page.html", ns=(200_000_000_000, 200_000_000_000))

        def _data_verdict(key: str, data_ns: int | None) -> str:
            d = _dw / "docs" / "backlog-page.json"
            d.unlink(missing_ok=True)
            if data_ns is not None:
                d.write_text("{}", encoding="utf-8")
                os.utime(d, ns=(data_ns, data_ns))
            newest, src = max(_server().source_mtime(_dw / s, s) for s in PAGE_SOURCES[key]
                              if _server().watchable(_dw, s))
            v = _server().stale_verdict((_dw / "page.html").stat().st_mtime_ns, newest)
            return v if v == "fresh" else f"{v} {src}"
        _dv = {k: [_data_verdict(k, 300_000_000_000), _data_verdict(k, 100_000_000_000), _data_verdict(k, None)]
               for k in ("backlog-table", "goals")}
    except (OSError, ValueError, KeyError) as e:
        _dv = {"CANNOT RUN": str(e)}
    finally:
        shutil.rmtree(_dw, ignore_errors=True)
    case("⛔ explain-w2-t10 r2: /backlog-table and /goals are STALE when docs/backlog-page.json is newer than the page "
         "and every other source older; fresh when it is older, and fresh (no crash) when it is ABSENT",
         _dv, {k: ["stale docs/backlog-page.json", "fresh", "fresh"] for k in ("backlog-table", "goals")})

    # ⟳ explain wave 1, plan Task 9 (spec §8 Q7-A): MOVED here, under their names, from the server's suite, which
    # now builds its own archive records and ships. These two read THIS repository's tracked archive records, so
    # nothing that checked them is lost; this suite is this repository's own, outside the shipped set.
    def _archive_text(name: str) -> str:
        try:
            return (ROOT / "docs" / "explainers" / name).read_text(encoding="utf-8")
        except OSError as e:
            return f"unreadable: {e}"
    case("...and its archive record is a real, tracked file that says it is ARCHIVED",
         "ARCHIVED" in _archive_text("dashboard-archive.html"), True)
    case("...and the archive it redirects to is a real, tracked file that says it is ARCHIVED",
         "ARCHIVED" in _archive_text("work-lines-archive.html"), True)

    def _table_lives_here() -> tuple[bool, bool, bool]:
        """Plan Task 3 behaviour 13: (REGENERABLE is a module-level literal, EXPLAINER_PAGE_RUNNER is a module-level
        `True`, `regenerable()` loads no module) — read from this file's SOURCE, as the server reads it."""
        tree = ast.parse(pathlib.Path(__file__).read_text(encoding="utf-8"))
        top = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1
               and isinstance(n.targets[0], ast.Name)}
        try:
            # ⟳ explain wave 1 Task 3 review r2 (Codex Low 4): the server refuses a runner that spells a table's
            # name as a string ANYWHERE (a setattr / globals() write), this suite included — so the name is
            # derived from the function that reads the table, never written as a literal string.
            literal = bool(ast.literal_eval(top[regenerable.__name__.upper()]))
        except (KeyError, ValueError):
            literal = False
        marker = isinstance(top.get("EXPLAINER_PAGE_RUNNER"), ast.Constant) and top["EXPLAINER_PAGE_RUNNER"].value is True
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "regenerable")
        loads = any(isinstance(c, ast.Call) and getattr(c.func, "attr", getattr(c.func, "id", "")) in
                    ("spec_from_file_location", "_server", "import_module") for c in ast.walk(fn))
        return literal, marker, not loads
    case("plan Task 3 behaviour 13: the table lives HERE — REGENERABLE a module-level literal, the runner marker a "
         "module-level True, and regenerable() loads no module",
         _table_lives_here(), (True, True, True))

    # ── backlog #408: every page is built from a FRESH origin/master, never this checkout ──────────────
    tmp = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="regen-fresh-")))
    main_dir = tmp / "main"
    (main_dir / ".git" / "worktrees").mkdir(parents=True)
    common = main_dir / ".git"
    scr = tmp / "scratch"
    scr.mkdir()
    REWRITERS = {"checkout", "clean", "reset", "prune", "remove", "restore", "switch", "stash", "update-ref",
                 "remote", "worktree", "gc", "add"}
    outside: set[str] = set()                         # verbs run anywhere but inside a private dir
    in_main: set[str] = set()
    _URL = "https://example.invalid/o/r.git"

    def fake_git(*, fetch_rc=0, fetch_err="fatal: unable to access origin", sha=_SHA, head=None, dirty="",
                 top=None, gitdir=None, m=None, url=_URL, clone_rc=0, step_rc=None):
        calls = []
        m = m or main_dir
        cm = m / ".git"

        def g(args, cwd, timeout=0):
            cwd = pathlib.Path(cwd)
            calls.append((tuple(args), cwd))
            verb = next(a for a in args if not a.startswith("-") and "=" not in a)
            if scr not in cwd.parents and cwd != scr:
                outside.add(verb)
            if cwd == m:
                in_main.add(verb)
            if args[0] == "fetch":
                return fetch_rc, "" if fetch_rc == 0 else fetch_err
            if args[:2] == ["rev-parse", "--verify"]:
                return (0, sha) if sha else (1, "")
            if "--git-common-dir" in args:
                return 0, str(cm)
            if args[:2] == ["config", "--get"]:
                return (0, url) if url else (1, "")
            if args[0] == "clone":
                if clone_rc:
                    return clone_rc, "fatal: clone refused"
                (pathlib.Path(args[-1]) / ".git").mkdir(parents=True)
                return 0, ""
            if (step_rc or {}).get(verb):
                return step_rc[verb], f"fatal: {verb} refused"
            if "--show-toplevel" in args:
                return 0, str(top or cwd)
            if "--absolute-git-dir" in args:
                return 0, str(gitdir or cwd / ".git")
            if args[:2] == ["rev-parse", "HEAD"]:
                return 0, head or sha
            if args[0] == "status":
                return 0, dirty
            return 0, ""
        g.calls = calls
        return g

    def outcome(fn):
        """("ok", value), ("CANNOT RUN", why) — or ("CRASHED", what) for anything else, so a mutant that makes
        the code under test RAISE reddens the case reading it, readably, instead of killing the suite."""
        try:
            return ("ok", fn())
        except CannotRun as exc:
            return ("CANNOT RUN", str(exc))
        except Exception as exc:
            return ("CRASHED", f"{type(exc).__name__}: {exc}")

    def verbs(g):
        return [" ".join(a[:2]) for a, _ in g.calls]

    def left_in(d):
        return sorted(p.name for p in d.iterdir())

    def _read(f):
        """A file's text, or MISSING — so a mutant that deletes or never makes it is a red case, not a crash."""
        try:
            return f.read_text()
        except OSError:
            return "MISSING"

    def run_fake(g, m=None, **kw):
        with contextlib.redirect_stdout(io.StringIO()):
            return outcome(lambda: _fresh_once(m or main_dir, git=g, scratch=str(scr), **kw))

    g0 = fake_git()
    seen_in_block: list = []
    t0_sha = None
    # A block that RAISES (a mutant that makes the private dir where it cannot be made) reddens the cases
    # below by name, through `seen_in_block` and `t0_tree`, rather than escaping them (CRASH_CASE).
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            with fresh(main_dir, git=g0, scratch=str(scr)) as (t0_tree, t0_sha):
                seen_in_block = [t0_tree.is_dir(), oct(t0_tree.parent.stat().st_mode & 0o777),
                                 t0_tree.parent.parent == scr, t0_tree.parent.name.startswith(PRIVATE_PREFIX),
                                 left_in(common / "worktrees"), _TREE_MAIN.get(str(t0_tree))]
    except Exception as exc:
        seen_in_block = [f"CRASHED: {type(exc).__name__}: {exc}"] * 6
        t0_tree = scr / "CRASHED-no-private-dir" / "tree"     # a path no run makes, so the cases still compute
    clone = [(a, c) for a, c in g0.calls if a[0] == "clone"]
    case("⭐ review r2: every run CLONES — `clone --shared --no-checkout --quiet <main checkout> <private>/tree`, "
         "run from the private dir",
         (t0_sha, clone), (_SHA, [(("clone", "--shared", "--no-checkout", "--quiet", str(main_dir), str(t0_tree)),
                                  t0_tree.parent)]))
    case("⭐ review r2: ...then, INSIDE the clone and only there: checkout --detach of the sha, origin/master set "
         "to it, and origin's URL set to the main checkout's",
         [(a, c) for a, c in g0.calls if a[0] in ("-c", "update-ref", "remote")],
         [(("-c", "advice.detachedHead=false", "checkout", "--quiet", "--detach", _SHA), t0_tree),
          (("update-ref", "refs/remotes/origin/master", _SHA), t0_tree), (("remote", "set-url", "origin", _URL), t0_tree)])
    case("⭐ ...in a private directory of its own: mode 0700, in the temp root, named by PRIVATE_PREFIX",
         seen_in_block[:4], [True, "0o700", True, True])
    case("⭐ review r2: while the block runs, the clone is mapped to the main checkout its generators are told of",
         seen_in_block[5], str(main_dir))
    case("...and the fetch comes FIRST after naming the repository, before anything resolves origin/master",
         verbs(g0)[1:3], ["fetch --quiet", "rev-parse --verify"])
    case("⛔ after the block the private dir is GONE, nothing is left in the temp root, and NOTHING was ever made "
         "under the main repository's `worktrees/`",
         (seen_in_block[4], left_in(scr), left_in(common / "worktrees"), str(t0_tree) in _TREE_MAIN),
         ([], [], [], False))
    g1 = fake_git()
    case("⭐ two runs never share a tree: each gets a path no earlier run used",
         run_fake(g1)[1][0] != t0_tree and run_fake(fake_git())[1][0] != t0_tree, True)
    g2 = fake_git(fetch_rc=128)
    got = run_fake(g2)
    case("⛔ a failed fetch is CANNOT RUN, and nothing after it runs (no stale-tree fallback)",
         (got[0], "git fetch origin master" in got[1], verbs(g2)[-1], left_in(scr)),
         ("CANNOT RUN", True, "fetch --quiet", []))
    _lock = "/a/very/long/path/that/is/well/past/one/hundred/and/sixty/characters/" * 3 + ".git/refs/remotes/origin/master.lock"
    got = run_fake(fake_git(fetch_rc=128, fetch_err=f"error: cannot lock ref: Unable to create '{_lock}': File exists."))
    case("⭐ review r1 C5: a lock left by a killed git is named IN FULL, with the rm that clears it",
         (got[0], f"rm '{_lock}'" in got[1]), ("CANNOT RUN", True))
    case("...lock_hint says nothing when git did not refuse on a lock file",
         (lock_hint("fatal: unable to access origin"), lock_hint("")), ("", ""))
    g3 = fake_git(sha="")
    case("⛔ origin/master that does not resolve is CANNOT RUN, before any clone",
         (run_fake(g3)[0], [v for v in verbs(g3) if v.startswith("clone")]), ("CANNOT RUN", []))
    g4 = fake_git(url="")
    got = run_fake(g4)
    case("⛔ review r2: a main checkout with no origin URL is CANNOT RUN before any clone — a clone whose origin "
         "named the main checkout would fetch its stale local master",
         (got[0], "remote.origin.url" in got[1], [v for v in verbs(g4) if v.startswith("clone")]),
         ("CANNOT RUN", True, []))
    got = run_fake(fake_git(clone_rc=128))
    case("⛔ review r2: a failed clone is CANNOT RUN, and its private dir is removed",
         (got[0], "git clone --shared" in got[1], left_in(scr)), ("CANNOT RUN", True, []))
    _steps = [run_fake(fake_git(step_rc={v: 1})) for v in ("checkout", "update-ref", "remote")]
    case("⛔ review r2: a failed checkout, origin/master update or URL update inside the clone is CANNOT RUN, "
         "naming the step, and nothing is left",
         [(o[0], str(o[1]).split(" failed")[0]) for o in _steps] + [left_in(scr)],
         [("CANNOT RUN", "the clone's checkout of " + _SHA[:12]), ("CANNOT RUN", "the clone's setting origin/master"),
          ("CANNOT RUN", "the clone's setting origin's URL"), []])
    g5 = fake_git(top=main_dir)
    got = run_fake(g5)
    case("⛔⛔ a tree whose top level git reads as the MAIN checkout is refused, and removed",
         (got[0], "top level" in got[1], left_in(scr), left_in(common / "worktrees")), ("CANNOT RUN", True, [], []))
    g6 = fake_git(gitdir=common)
    got = run_fake(g6)
    case("⛔⛔ a tree whose git dir is the main checkout's own (git walked up) is refused",
         (got[0], "no clone of its own" in got[1]), ("CANNOT RUN", True))
    got = run_fake(fake_git(gitdir=tmp / "other" / ".git" / "worktrees" / "x"))
    case("⛔ a tree whose git dir is a LINKED worktree's, of any repository, is refused",
         (got[0], "no clone of its own" in got[1]), ("CANNOT RUN", True))
    g7 = fake_git(head="cd" * 20)
    got = run_fake(g7)
    case("⛔ a tree that reads back a different HEAD is CANNOT RUN — never built from",
         (got[0], "reads back HEAD" in got[1]), ("CANNOT RUN", True))
    g8 = fake_git(dirty=" M docs/backlog.md")
    got = run_fake(g8)
    case("⛔ a tree that is not clean after the checkout is CANNOT RUN, and is removed",
         (got[0], "not clean" in got[1], left_in(scr)), ("CANNOT RUN", True, []))
    # Another run's leftover admin entry (round 1's design) and a hand-made one: nothing reads or touches them.
    (common / "worktrees" / "crashed").mkdir()
    (common / "worktrees" / "crashed" / "gitdir").write_text(f"{scr}/{PRIVATE_PREFIX}old/tree/.git\n")
    (common / "worktrees" / "someones").mkdir()
    (common / "worktrees" / "someones" / "gitdir").write_text(f"{tmp}/someones/.git\n")
    run_fake(fake_git())
    case("⛔ review r2 F2: admin entries under the main repository — a crashed run's, another worktree's — are "
         "never touched",
         left_in(common / "worktrees"), ["crashed", "someones"])
    main2 = tmp / "second"
    (main2 / ".git" / "worktrees").mkdir(parents=True)
    g9 = fake_git(m=main2)
    got = run_fake(g9, m=main2)
    case("the fetch runs in, and the clone is made FROM, the main checkout of the repository GIVEN",
         (got[0], {c for a, c in g9.calls if a[0] == "fetch"}, [a[4] for a, _ in g9.calls if a[0] == "clone"]),
         ("ok", {main2}, [str(main2)]))
    case("⛔⛔ review r2: across every scenario above, NO git verb that writes a checkout, a ref or a remote runs "
         "outside the private dir, and the main checkout sees only fetch, rev-parse and config --get",
         (sorted(outside & REWRITERS), sorted(in_main),
          sorted({a[:2] for g in (g0, g9) for a, c in g.calls if c in (main_dir, main2) and a[0] == "config"})),
         ([], ["config", "fetch", "rev-parse"], [("config", "--get")]))
    case("main_of names the main checkout from the common dir; a relative answer is CANNOT RUN",
         [outcome(lambda: main_of(main_dir, lambda a, c, t=0: (0, str(common)))),
          outcome(lambda: main_of(main_dir, lambda a, c, t=0: (0, "rel/.git")))[0]],
         [("ok", (main_dir, common)), "CANNOT RUN"])
    _saved = dict(os.environ)
    os.environ.update(GIT_DIR="/elsewhere/.git", GIT_WORK_TREE="/elsewhere", GIT_CONFIG_NOSYSTEM="1")
    try:
        _e = _env()
    finally:
        os.environ.clear()
        os.environ.update(_saved)
    case("an inherited GIT_DIR / GIT_WORK_TREE is DROPPED for git and the generators; config vars pass",
         ("GIT_DIR" in _e, "GIT_WORK_TREE" in _e, _e.get("GIT_CONFIG_NOSYSTEM")), (False, False, "1"))

    case("backlog #1146: the suite's temp folder is in a folder whose name holds a space, and its children get the same one",
         (" " in os.path.basename(os.path.dirname(tempfile.gettempdir())), subprocess.run(
             [sys.executable, "-c", "import tempfile; print(tempfile.gettempdir())"],
             capture_output=True, text=True, timeout=60).stdout),
         (True, tempfile.gettempdir() + "\n"))

    # ⛔ review r3 R3-F3: a stop signal arriving mid-git (here a SIGALRM whose handler raises, as `_on_signal`
    # raises SystemExit) takes the timeout's path: SIGTERM first, so git can remove its lock, and a BOUNDED
    # drain after a SIGKILL. A fake `git` on PATH stands in for a fetch; the signal is sent only once it says it
    # is ready (a fixed timer lost the race: macOS scans a NEW executable before its first run).
    class _Stop(BaseException):
        pass
    _fbin = tmp / "fakegit-bin"
    _fbin.mkdir()
    _fgit = _fbin / "git"

    _ready = tmp / "fakegit-ready"

    # ⛔ Each case gives its own `grace`: a git that cleans up gets a LONG one, spent only when the case fails, since a
    # short one races the trap on a busy machine; a git that ignores SIGTERM always spends it all, so it gets a short
    # one. No case reads a clock: each asserts what is alive when `_git` returns, and the bound each wait on git was
    # given (backlog #906). The fake git runs in `tmp` and names its files there by name alone: in a shell line, a whole
    # path that holds a space is cut at it (backlog #1146).
    def _stopped_git(script, grace):
        _ready.unlink(missing_ok=True)
        _fgit.write_text("#!/bin/bash\n" + script.replace("READY", f"echo > {_ready.name}"))
        _fgit.chmod(0o755)

        def _send_when_ready():
            deadline = time.monotonic() + 30
            while not (_ready.exists() and waits) and time.monotonic() < deadline:
                time.sleep(0.02)
            if not _ready.exists():
                waits.append(("the fake git was not ready in time", 30))
            os.kill(os.getpid(), signal.SIGALRM)
        _saved_path, _saved_alrm = os.environ.get("PATH", ""), signal.getsignal(signal.SIGALRM)
        srv, waits = _server(), []                              # `_stop_git` reads the SERVER's globals
        _saved_k = {k: getattr(srv, k) for k in ("GIT_GRACE", "GIT_DRAIN", "subprocess")}
        os.environ["PATH"] = f"{_fbin}{os.pathsep}{_saved_path}"
        srv.GIT_GRACE, srv.GIT_DRAIN = grace, 0.4
        srv.subprocess = srv._module_with(srv.subprocess, Popen=srv._told_popen(None, waits))

        def _raise(_s, _f):
            raise _Stop()
        signal.signal(signal.SIGALRM, _raise)
        _sender = threading.Thread(target=_send_when_ready, daemon=True)
        try:
            _sender.start()
            try:
                _git(["fetch"], tmp, 60)
                got = "returned"
            except _Stop:
                got = "re-raised"
            _sender.join(5)
        finally:
            signal.signal(signal.SIGALRM, _saved_alrm)
            os.environ["PATH"] = _saved_path
            vars(srv).update(_saved_k)
        return got, waits
    _lockmark = tmp / "fakegit-cleaned"
    _stop_term = _stopped_git(f"trap 'echo cleaned > {_lockmark.name}; exit 143' TERM\nREADY\n"
                              "while :; do sleep 0.05; done\n", 30)
    case("⛔ review r3 R3-F3: a stop signal mid-git sends git SIGTERM FIRST — its own clean-up (the lock removal) "
         "runs — and the signal is still re-raised",
         (_stop_term, _read(_lockmark).strip()), (("re-raised", [("communicate", 60), ("communicate", 30)]), "cleaned"))
    _pids = tmp / "fakegit-pids"        # git's own pid, then its child's, which holds git's pipes for 15 s
    _stop_kill = _stopped_git(f"trap '' TERM\nsleep 15 &\necho $$ $! > {_pids.name}\nREADY\n"
                              "while :; do sleep 0.05; done\n", 0.5)
    _told = tuple(int(n) for n in _read(_pids).split() if n.isdigit())     # none when no pid file was written
    _alive = tuple(_server().pid_alive(n) for n in _told)
    for _pid in (p for p, up in zip(_told, _alive) if up):
        with contextlib.suppress(OSError):
            os.kill(_pid, signal.SIGKILL)
    case("⛔ review r3 R3-F3: ...and a git that IGNORES SIGTERM is SIGKILLed, then its pipes — still held by a "
         "child of git — are drained for a BOUNDED time, not until that child exits",
         (_stop_kill, _alive), (("re-raised", [("communicate", 60), ("communicate", 0.5), ("communicate", 0.4),
                                                ("wait", 0.4)]), (False, True)))

    # ⛔⛔ review r2 F1's residual: the private dir is removed only while its PATH still names the directory this
    # run created. Each swap happens inside the block, after the clone, as the repro did. These PIN behaviour;
    # same-user tampering is out of scope and none of them is a claim of defence (module docstring → THREAT MODEL).
    def swapped(swap):
        notes = io.StringIO()
        with contextlib.redirect_stdout(notes):
            with fresh(main_dir, git=fake_git(), scratch=str(scr)) as (sw_tree, _s):
                (sw_tree / "made-by-this-run").write_text("x")
                victim = swap(sw_tree.parent)
        return sw_tree, victim, notes.getvalue()

    def empty_dir_at(priv):
        priv.rename(priv.parent / "aside")
        priv.mkdir()                                  # EMPTY: rmdir would take it, were identity not checked
        return priv
    sw_tree, victim, said = swapped(empty_dir_at)
    case("⛔⛔ review r2 F1: an EMPTY directory swapped in at the private path survives — refused by identity — "
         "while the run's own tree is still removed through its descriptor",
         (victim.is_dir(), "REFUSED to remove" in said,
          left_in(scr / "aside") if (scr / "aside").is_dir() else "GONE"), (True, True, []))
    shutil.rmtree(victim, ignore_errors=True)
    shutil.rmtree(scr / "aside", ignore_errors=True)
    _ext = tmp / "ext-scratch"

    def ancestor_symlink(priv):
        (_ext / priv.name / "tree").mkdir(parents=True)
        (_ext / priv.name / "tree" / "UNCOMMITTED").write_text("someone's work\n")
        scr.rename(tmp / "scratch-real")
        scr.symlink_to(_ext)                          # the private dir's ANCESTOR now leads elsewhere
        return _ext / priv.name
    sw_tree, victim, said = swapped(ancestor_symlink)
    scr.unlink()
    (tmp / "scratch-real").rename(scr)
    case("⛔⛔ review r2 F1: the private dir's ANCESTOR swapped for a symlink to a same-named tree elsewhere — that "
         "tree and its file survive, and the run's own tree is still removed (its emptied dir is left, refused)",
         (_read(victim / "tree" / "UNCOMMITTED"), "REFUSED to remove" in said, left_in(scr),
          left_in(scr / sw_tree.parent.name) if (scr / sw_tree.parent.name).is_dir() else "GONE"),
         ("someone's work\n", True, [sw_tree.parent.name], []))
    shutil.rmtree(_ext, ignore_errors=True)
    shutil.rmtree(scr / sw_tree.parent.name, ignore_errors=True)

    def symlink_at(priv):
        (_ext / "target").mkdir(parents=True)
        priv.rename(priv.parent / "aside")
        priv.symlink_to(_ext / "target")
        return priv
    sw_tree, victim, said = swapped(symlink_at)
    case("⛔ review r2 F1: a SYMLINK swapped in at the private path is refused — its target survives",
         ((_ext / "target").is_dir(), victim.is_symlink(), "REFUSED to remove" in said,
          left_in(scr / "aside") if (scr / "aside").is_dir() else "GONE"), (True, True, True, []))
    with contextlib.suppress(OSError):
        victim.unlink()
    shutil.rmtree(scr / "aside", ignore_errors=True)
    shutil.rmtree(_ext, ignore_errors=True)
    _cleanup = Private(str(scr))
    (_cleanup.path / "tree" / "sub").mkdir(parents=True)
    (_cleanup.path / "tree" / "sub" / "f").write_text("x")
    (_cleanup.path / "loose").write_text("x")
    os.symlink(tmp / "main", _cleanup.path / "link")
    case("discard deletes the private dir's directories, files AND symlinks (unlinked, never followed), then the dir",
         (discard(_cleanup), _cleanup.path.exists(), (tmp / "main" / ".git").is_dir()), ([], False, True))
    _empty = Private(str(scr))
    case("discard of an EMPTY private dir removes it with no note, and touches nothing else in the temp root",
         (discard(_empty), _empty.path.exists(), left_in(scr)), ([], False, []))

    def try_lock(wait, m=main_dir):
        with tree_lock(m, wait=wait):
            return "entered"
    with tree_lock(main_dir, wait=5):
        got = outcome(lambda: try_lock(0.3))
    case("⛔ a second rebuild while the first holds the lock waits, then says CANNOT RUN, naming `lsof`",
         (got[0], "held" in str(got[1]), f"lsof {main_dir / LOCK_REL}" in str(got[1])), ("CANNOT RUN", True, True))
    case("...and the lock is free again once the first is done", outcome(lambda: try_lock(0.3)), ("ok", "entered"))
    with tree_lock(main_dir, wait=5):
        with tree_lock(main2, wait=0.3):
            _other = "entered"
    case("the lock is per main checkout: another repository's rebuild is not held up", _other, "entered")

    # The generator runs OUT OF the tree, with the tree as its cwd — a real child, a two-line script.
    (tmp / "gt" / "scripts").mkdir(parents=True)
    (tmp / "gt" / "scripts" / "g.py").write_text(
        "import os, sys\nprint(os.path.realpath(__file__)); print(os.path.realpath(os.getcwd()))\n"
        "print('to stderr', file=sys.stderr); sys.exit(3)\n")
    rc_l, out_l = launch("g.py", 30, tmp / "gt")
    case("⭐ launch runs <tree>/scripts/<generator> with cwd=<tree>, stdout then stderr, its own exit code",
         (rc_l, out_l.splitlines()),
         (3, [os.path.realpath(tmp / "gt" / "scripts" / "g.py"), os.path.realpath(tmp / "gt"), "to stderr"]))

    (tmp / "gt2" / "scripts").mkdir(parents=True)
    (tmp / "gt2" / "scripts" / "slow.py").write_text("import time\ntime.sleep(30)\n")
    case("launch kills a generator at ITS timeout and says so (124)",
         launch("slow.py", 0.5, tmp / "gt2"), (124, "timed out after 0s"))
    # ⛔ review r1 X3: a generator that EXITS but leaves a child running in its group — the tree is removed right
    # after launch returns, so the child must be gone by then too.
    (tmp / "gt2" / "scripts" / "leaves.py").write_text(
        "import pathlib, subprocess, sys, time\n"
        "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'], stdout=subprocess.DEVNULL,\n"
        "                     stderr=subprocess.DEVNULL)\n"
        "pathlib.Path('child.pid').write_text(str(p.pid))\n")
    # The child's pid goes to a FILE, not stdout: a child that kept the pipe open would leave the output empty,
    # and an empty output must not read as "gone".
    rc_lv, _ = launch("leaves.py", 30, tmp / "gt2")
    _pid = int((tmp / "gt2" / "child.pid").read_text())
    try:
        os.kill(_pid, 0)
        _child = "still running"
        os.kill(_pid, signal.SIGKILL)
    except ProcessLookupError:
        _child = "gone"
    case("⛔ review r1 X3: a generator that exits leaving a child behind — launch ends the child before it returns",
         (rc_lv, _child), (0, "gone"))
    # ⛔⛔ review r2 F6: a REAL generator that IGNORES SIGTERM. Only the SIGKILL `GROUP_GRACE` s later ends it, so
    # this is the case that sees the escalation (every other child here dies on the SIGTERM).
    (tmp / "gt2" / "scripts" / "stubborn.py").write_text(
        "import os, pathlib, signal, time\nsignal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
        "pathlib.Path('stubborn.pid').write_text(str(os.getpid()))\ntime.sleep(30)\n")
    _grace = GROUP_GRACE
    globals()["GROUP_GRACE"] = 0.5
    try:
        _t_st = time.monotonic()
        rc_st = launch("stubborn.py", 1.0, tmp / "gt2")
        _t_st = time.monotonic() - _t_st
    finally:
        globals()["GROUP_GRACE"] = _grace
    _spid = int((tmp / "gt2" / "stubborn.pid").read_text()) if (tmp / "gt2" / "stubborn.pid").exists() else None
    _st_state = "never started"
    if _spid:
        try:
            os.kill(_spid, 0)
            _st_state = "still running"
            os.kill(_spid, signal.SIGKILL)
        except ProcessLookupError:
            _st_state = "gone"
    case("⛔⛔ review r2 F6: a generator that IGNORES SIGTERM is SIGKILLed after the grace — gone before launch "
         "returns, and reported as a timeout, not as having survived",
         (rc_st, _st_state, _t_st < 5), ((124, "timed out after 1s"), "gone", True))
    (tmp / "gt2" / "scripts" / "env.py").write_text(
        f"import os\nprint(os.environ.get({MAIN_CHECKOUT_ENV!r}, 'UNSET'))\n")
    _TREE_MAIN[str(tmp / "gt2")] = "/the/main/checkout"
    try:
        _env_in = launch("env.py", 30, tmp / "gt2")
    finally:
        _TREE_MAIN.pop(str(tmp / "gt2"), None)
    case("⭐ review r2: a generator in a clone is told the main checkout in REGEN_MAIN_CHECKOUT; out of one, nothing",
         (_env_in, launch("env.py", 30, tmp / "gt2")), ((0, "/the/main/checkout"), (0, "UNSET")))
    _saved_inh = os.environ.get(MAIN_CHECKOUT_ENV)
    os.environ[MAIN_CHECKOUT_ENV] = "/an/inherited/wrong/checkout"
    _TREE_MAIN[str(tmp / "gt2")] = "/the/main/checkout"
    try:
        _inh_in = launch("env.py", 30, tmp / "gt2")
        _TREE_MAIN.pop(str(tmp / "gt2"), None)
        _inh_out, _inh_env = launch("env.py", 30, tmp / "gt2"), MAIN_CHECKOUT_ENV in _env()
    finally:
        _TREE_MAIN.pop(str(tmp / "gt2"), None)
        os.environ.pop(MAIN_CHECKOUT_ENV, None)
        if _saved_inh is not None:
            os.environ[MAIN_CHECKOUT_ENV] = _saved_inh
    case("⛔ review r3 R3-F2: an INHERITED REGEN_MAIN_CHECKOUT never reaches a generator out of a clone, or git; one "
         "in a clone gets this run's value, not the inherited one",
         (_inh_in, _inh_out, _inh_env), ((0, "/the/main/checkout"), (0, "UNSET"), False))
    # ⛔ explain wave 2 Task 11 r1 (Codex CX-M1 = Claude L1): the generator runs with cwd = the FRESH TREE, which is
    # removed right after. A RELATIVE `EXPLAINER_SERVE_ROOT` was resolved there, so the page went into the clone and
    # was deleted with it. The runner now hands it the served root made absolute in the CALLER's cwd. The world: a
    # caller directory holding `served/`, the variable set to the relative "served", and a probe generator that writes
    # its page where the variable points, from its own cwd. Driven at two inputs in one case: relative, and unset
    # (the variable is not invented when the caller has none).
    # ⟳ Task 11 r3 (Claude L1): the probe says UNSET for an unset variable and True/False for a set one. It used to
    # print `v is None or os.path.isabs(v)`, True for both — so a `launch` that ALWAYS set the variable (to the
    # absolute ~/explainers when the caller had none) passed. Now that mutant answers True where UNSET is wanted.
    (tmp / "gt2" / "scripts" / "rootprobe.py").write_text(
        "import os, pathlib\nv = os.environ.get('EXPLAINER_SERVE_ROOT')\nprint('UNSET' if v is None else os.path.isabs(v))\n"
        "if v: (pathlib.Path(v) / 'backlog-table.html').parent.mkdir(parents=True, exist_ok=True); "
        "(pathlib.Path(v) / 'backlog-table.html').write_text('page')\n")
    (tmp / "rootcaller" / "served").mkdir(parents=True)
    _srv_t11, _cwd_t11 = _server(), os.getcwd()
    _saved_t11 = (os.environ.get("EXPLAINER_SERVE_ROOT"), _srv_t11.ROOT)
    try:
        os.chdir(tmp / "rootcaller")
        os.environ["EXPLAINER_SERVE_ROOT"], _srv_t11.ROOT = "served", pathlib.Path("served")
        _rel_t11 = launch("rootprobe.py", 30, tmp / "gt2")
        os.environ.pop("EXPLAINER_SERVE_ROOT")
        _unset_t11 = launch("rootprobe.py", 30, tmp / "gt2")
    finally:
        os.chdir(_cwd_t11)
        os.environ.pop("EXPLAINER_SERVE_ROOT", None)
        if _saved_t11[0] is not None:
            os.environ["EXPLAINER_SERVE_ROOT"] = _saved_t11[0]
        _srv_t11.ROOT = _saved_t11[1]
    case("⛔ explain wave 2 Task 11 r1 (Codex CX-M1): a RELATIVE EXPLAINER_SERVE_ROOT reaches the generator ABSOLUTE in "
         "the caller's cwd, so the page lands there and never in the fresh tree; an unset one stays unset",
         (_rel_t11, (tmp / "rootcaller" / "served" / "backlog-table.html").is_file(),
          (tmp / "gt2" / "served" / "backlog-table.html").exists(), _unset_t11),
         ((0, "True"), True, False, (0, "UNSET")))
    # ⛔ explain wave 2 Task 11 r3 (Claude M1): plan behaviour 4b THROUGH THE RUNNER. `served_root` returns the
    # project's own `<cwd>/docs/explainers` even when it does not exist yet, and the generator makes it. Through the
    # runner the generator's cwd is the fresh tree, so that exception never applied there and the generator refused
    # (rc 2), every time. `launch` now applies the SAME rule (`served_root`, loaded from brief-compose) in the CALLER's
    # cwd and, where it returns a missing root, makes it before the run, for a generator that writes there. The
    # world: a caller with `docs/` but no `docs/explainers`, the variable "docs/explainers" (relative, as a project's
    # contract would set it), and a probe generator that runs the REAL `served_root` in its own cwd (the tree) and
    # writes its page there, exiting PROBE_RC. Four inputs in one case: it builds (the root is made and the page lands
    # in it); it fails (the root is made anyway: the failure markers live there); a typo `docs/explaners` (refused by
    # the generator, nothing made); and a generator that does not write under the served root (nothing made).
    (tmp / "gt11" / "scripts").mkdir(parents=True)
    _probe11 = ("import importlib.util, os, pathlib, sys\n"
                f"spec = importlib.util.spec_from_file_location('bc', {str(ROOT / 'scripts' / 'brief-compose.py')!r})\n"
                "bc = importlib.util.module_from_spec(spec); spec.loader.exec_module(bc)\n"
                "root = bc.served_root(os.environ)\n"
                "if int(os.environ.get('PROBE_RC', '0')): sys.exit(int(os.environ['PROBE_RC']))\n"
                "root.mkdir(parents=True, exist_ok=True); (root / 'backlog-table.html').write_text('page')\n")
    for _g in ("gen-backlog-page.py", "gen-goals-page.py", "zz-other.py"):
        (tmp / "gt11" / "scripts" / _g).write_text(_probe11)

    def own_root_run(serve, script="gen-backlog-page.py", probe_rc=0):
        """(rc, every path made under the caller, relative), from a fresh caller with `docs/` only."""
        caller = tmp / f"caller11-{len(list(tmp.glob('caller11-*')))}"
        (caller / "docs").mkdir(parents=True)
        cwd, saved = os.getcwd(), (os.environ.get("EXPLAINER_SERVE_ROOT"), os.environ.get("PROBE_RC"), _srv_t11.ROOT)
        try:
            os.chdir(caller)
            os.environ["EXPLAINER_SERVE_ROOT"], _srv_t11.ROOT = serve, pathlib.Path(serve)
            os.environ["PROBE_RC"] = str(probe_rc)
            rc, _out = launch(script, 30, tmp / "gt11")
        finally:
            os.chdir(cwd)
            for k, v in zip(("EXPLAINER_SERVE_ROOT", "PROBE_RC"), saved[:2]):
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v
            _srv_t11.ROOT = saved[2]
        return rc, sorted(str(q.relative_to(caller)) for q in caller.rglob("*") if q.name != "docs")

    case("⛔ explain wave 2 Task 11 r3 (Claude M1): behaviour 4b holds THROUGH THE RUNNER — the project's own missing "
         "docs/explainers is made in the CALLER's cwd and the page lands in it; a failed run still leaves the root "
         "(its failure markers live there); a typo is refused and nothing is made; a generator that does not write "
         "under the served root makes nothing",
         [own_root_run("docs/explainers"), own_root_run("docs/explainers", probe_rc=1),
          own_root_run("docs/explaners")[1], own_root_run("docs/explainers", script="zz-other.py")[1]],
         [(0, ["docs/explainers", "docs/explainers/backlog-table.html"]), (1, ["docs/explainers"]), [], []])
    case("backlog #1147: the runner makes the project's own missing docs/explainers for the goals generator too, whether "
         "it then builds or fails",
         [own_root_run("docs/explainers", "gen-goals-page.py"), own_root_run("docs/explainers", "gen-goals-page.py", 1)],
         [(0, ["docs/explainers", "docs/explainers/backlog-table.html"]), (1, ["docs/explainers"])])
    # backlog #1115: the goal tree page THROUGH THE RUNNER. The tree's generator runs the real goal-tree.py's `main`, over
    # that script's own fixture project, with the arguments and the environment `launch` hands it: the page and its
    # fragment are written where the real one writes them. Two roots, so a fixed answer fails.
    (tmp / "gt1115" / "scripts").mkdir(parents=True)
    (tmp / "gt1115" / "scripts" / "goal-tree.py").write_text(
        "import importlib.util, sys, tempfile\n"
        f"spec = importlib.util.spec_from_file_location('gt', {str(SCRIPTS / 'goal-tree.py')!r})\n"
        "gt = importlib.util.module_from_spec(spec); sys.modules['gt'] = gt; spec.loader.exec_module(gt)\n"
        "root, run, _ = gt._t8_fake_world(tempfile.mkdtemp(dir='.'))\n"
        "gt._git_batch = gt._missing_batch\n"
        "sys.exit(gt.main(sys.argv[1:], root=root, run=run, now='2026-11-04 12:02'))\n")

    def goal_tree_page_at(name):
        """(rc, every file then under a new folder that holds the page root `name` and the home folder, the page the
        server names), after one launch and the failure marker the runner leaves for that page."""
        base = pathlib.Path(tempfile.mkdtemp(dir=tmp)).resolve()
        served = base / name
        served.mkdir()
        (base / "home" / "explainers").mkdir(parents=True)      # a page sent home lands here, never in the real one
        saved = {k: os.environ.get(k) for k in ("EXPLAINER_SERVE_ROOT", "HOME")}, _srv_t11.ROOT
        try:
            os.environ["EXPLAINER_SERVE_ROOT"], os.environ["HOME"], _srv_t11.ROOT = str(served), str(base / "home"), served
            rc, _said = launch("goal-tree.py", 60, tmp / "gt1115")
            mark_pages([{"page": "goal-tree", "rc": 1, "tail": "x"}])
            return (rc, sorted(str(p.relative_to(base)) for p in base.rglob("*") if p.is_file()),
                    str(_srv_t11.generated_page("goal-tree").relative_to(base)))
        finally:
            for k, v in saved[0].items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v
            _srv_t11.ROOT = saved[1]
    case("explain wave 4 cut 1: the runner writes the goal tree page where the server reads it",
         [goal_tree_page_at("served-a"), goal_tree_page_at("served-b")],
         [(0, [f"{s}/goal-tree.fragment.html", f"{s}/goal-tree.html", f"{s}/goal-tree.html.regen-failed"],
           f"{s}/goal-tree.html") for s in ("served-a", "served-b")])
    (tmp / "gt2" / "scripts" / "fds.py").write_text(
        "import os, sys\nfor fd in map(int, sys.argv[1:] or os.environ['FDS'].split()):\n"
        "    os.fstat(fd)\nprint('held')\n")
    with tree_lock(main_dir, wait=5):
        os.environ["FDS"] = " ".join(map(str, _HELD_FDS))
        try:
            rc_fd, out_fd = launch("fds.py", 30, tmp / "gt2")
        finally:
            os.environ.pop("FDS", None)
    case("⛔ review r1 X3: every generator INHERITS the lock's descriptor, so the lock outlives a killed runner",
         (rc_fd, out_fd), (0, "held"))

    @contextlib.contextmanager
    def no_tree():
        raise CannotRun("`git fetch origin master` failed (exit 128: offline)")
        yield
    seen: list = []

    def rec(s, t, w):
        seen.append(w)
        return 0, "⚠  WITHOUT the Ask tray\n   missing token: x\nwrote /x"
    rc_h, said_h = drive(["--hook"], json.dumps(bash("gh pr merge 9")), run=rec, tree_for=no_tree)
    case("⛔ backlog #408: --hook with no fresh tree exits 2 (backlog #493; it used to be 0), says CANNOT RUN, and "
         "runs NO generator",
         (rc_h, "CANNOT RUN — pages NOT rebuilt" in said_h, "offline" in said_h, seen), (2, True, True, []))
    _mk3 = pathlib.Path(tempfile.mkdtemp(prefix="regen-mark-"))
    drive(["--hook"], json.dumps(bash("gh pr merge 9")), run=rec, tree_for=no_tree, served=_mk3)
    case("⛔ backlog #493: a CANNOT RUN marks every page it was asked to rebuild — none of them was",
         sorted(p.name for p in _mk3.iterdir()),
         ["backlog-table.html.regen-failed", "goal-tree.html.regen-failed", "goals.html.regen-failed"])
    case("⛔ ...--all and --page with no fresh tree exit 2 (a command: CANNOT RUN is a failure, never a pass)",
         [drive(["--all"], "", run=rec, tree_for=no_tree)[0],
          drive(["--page", "goals"], "", run=rec, tree_for=no_tree)[0], seen], [2, 2, []])
    rc_a, said_a = drive(["--all"], "", run=rec)
    case("--all hands the fresh tree to every generator and names the commit it was built from",
         (rc_a, sorted({str(w) for w in seen}), f"built from origin/master {_SHA[:12]}" in said_a),
         (0, ["/fresh/t"], True))
    rc_p, said_p = drive(["--page", "goals"], "", run=rec)
    case("--page prints the generator's own output (its ⚠ lines intact) and the commit, with its exit code",
         (rc_p, said_p.splitlines()),
         (0, ["⚠  WITHOUT the Ask tray", "   missing token: x", "wrote /x",
              f"↻ goals built from origin/master {_SHA[:12]}"]))
    rc_ae, said_ae = drive(["--page", "goals", "--after-edit"], "", run=rec)
    case("⭐ review r1 C2: --page --after-edit SAYS the page shows origin/master and the edit appears after it merges",
         (rc_ae, said_ae.splitlines()[-1]),
         (0, f"↻ goals: pages show origin/master {_SHA[:12]}; this edit appears after it merges"))
    rc_pf, said_pf = drive(["--page", "backlog-table"], "")
    case("--page returns a failed generator's exit code and says NOT rebuilt",
         (rc_pf, said_pf.splitlines()[-1].startswith("⚠  backlog-table NOT rebuilt (exit 1)")), (1, True))
    rc_u, said_u = drive(["--page", "gen-goals-page.py"], "", run=rec)
    case("--page refuses a name that is not a page KEY, naming the legal set",
         (rc_u, "goal-tree" in said_u), (2, True))

    # ⚠ A DECOY git: it names a scratch repository and refuses everything else, so even with the guard removed
    # (the mutation below) nothing reaches the real repository — the refusal is told apart by its MESSAGE.
    (tmp / "decoy" / ".git").mkdir(parents=True)

    def decoy(args, cwd, timeout=0):
        return (0, str(tmp / "decoy" / ".git")) if "--git-common-dir" in args else (1, "decoy: refused")
    _refusal = "never materialises the real repository"
    _root_got = outcome(lambda: _fresh_once(ROOT, git=decoy))
    case("⛔ the suite refuses to materialise THIS repository, whatever a case passes for tree_for",
         (_root_got[0], _refusal in _root_got[1],
          drive(["--all"], "", run=rec, tree_for=lambda: fresh(ROOT, git=decoy))[0]), ("CANNOT RUN", True, 2))
    _here = _git(["rev-parse", "--path-format=absolute", "--git-common-dir"], ROOT, 10)
    if _here[0] == 0:
        _main_ckout = pathlib.Path(_here[1]).parent
        _mc_got = outcome(lambda: _fresh_once(_main_ckout, git=decoy))
        case("⛔ review r1 C6: ...and refuses the REAL main checkout too, found through the common dir, "
             "when this suite runs from a linked worktree",
             (_is_this_repository(_main_ckout), _mc_got[0], _refusal in _mc_got[1]), (True, "CANNOT RUN", True))
    else:
        print("  NOT RUN (this tree is in no repository): the real-main-checkout refusal case")

    # ⭐ THE REAL THING, against real git: a bare origin; a main clone on a BRANCH with an unstaged edit, a staged
    # new file and an untracked file; ANOTHER linked worktree with the same; master moving on. Every case below
    # ends by checking that neither checkout's HEAD, index, edits or untracked files moved (review r1 X1/X2,
    # C1/C3: each of these attacks reproduced data loss against the reuse design).
    def sh(*a, cwd=tmp):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "init.defaultBranch=master",
                            *a], cwd=cwd, capture_output=True, text=True, env=_env())
        return r.stdout.strip() if r.returncode == 0 else f"ERR {r.returncode}: {r.stderr.strip()}"

    def push(seed, name, text, msg):
        (seed / name).parent.mkdir(parents=True, exist_ok=True)
        (seed / name).write_text(text)
        sh("add", name, cwd=seed); sh("commit", "-qm", msg, cwd=seed); sh("push", "-q", "origin", "HEAD:master", cwd=seed)
        return sh("rev-parse", "HEAD", cwd=seed)

    def snap(d):
        """Everything a destructive git verb could change in checkout `d`: HEAD (symbolic and sha), the index,
        the status, both diffs, and the bytes of every file outside `.git`."""
        files = {str(p.relative_to(d)): p.read_bytes() for p in sorted(d.rglob("*"))
                 if p.is_file() and not {".git", ".claude"} & set(p.relative_to(d).parts)}
        return (sh("symbolic-ref", "-q", "HEAD", cwd=d), sh("rev-parse", "HEAD", cwd=d), sh("ls-files", "-s", cwd=d),
                sh("status", "--porcelain", "-uall", cwd=d), sh("diff", cwd=d), sh("diff", "--cached", cwd=d), files)

    sh("init", "--bare", "-q", "origin.git")
    sh("clone", "-q", "origin.git", "seed")
    seed, real_main, other = tmp / "seed", tmp / "realmain", tmp / "other"
    push(seed, "page.txt", "v1\n", "v1")
    sh("clone", "-q", "origin.git", "realmain")
    (real_main / ".git" / "info" / "exclude").write_text(".claude/\n")
    sh("checkout", "-qb", "feature", cwd=real_main)
    (real_main / "page.txt").write_text("v1 + an UNCOMMITTED owner edit\n")
    (real_main / "staged.txt").write_text("staged, never committed\n")
    sh("add", "staged.txt", cwd=real_main)
    (real_main / "untracked.txt").write_text("untracked\n")
    sh("worktree", "add", "-q", "-b", "wip", str(other), cwd=real_main)
    (other / "page.txt").write_text("another worktree's edit\n")
    (other / "wip.txt").write_text("staged in the other worktree\n")
    sh("add", "wip.txt", cwd=other)
    (other / "loose.txt").write_text("untracked in the other worktree\n")
    v2 = push(seed, "page.txt", "v2\n", "v2")
    before = (snap(real_main), snap(other), sh("worktree", "list", "--porcelain", cwd=real_main))

    def untouched():
        return (snap(real_main), snap(other), sh("worktree", "list", "--porcelain", cwd=real_main)) == before

    rscr = tmp / "rscratch"
    rscr.mkdir()
    _ss_path = SCRIPTS / "session-state.py"
    _ss = None
    if _ss_path.is_file():
        _ss_spec = importlib.util.spec_from_file_location("_session_state_for_regen", _ss_path)
        _ss = importlib.util.module_from_spec(_ss_spec)
        _ss_spec.loader.exec_module(_ss)
    with fresh(real_main, wait=5, scratch=str(rscr)) as (rt, r_sha):
        inside = (r_sha, (rt / "page.txt").read_text(), rt.parent.parent == rscr,
                  sh("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=rt) == str(rt / ".git"),
                  _read(rt / ".git" / "objects" / "info" / "alternates").strip()
                  == str(real_main / ".git" / "objects"))
        r_refs = (sh("rev-parse", "refs/remotes/origin/master", cwd=rt), sh("config", "--get", "remote.origin.url", cwd=rt),
                  sh("rev-parse", "master", cwd=real_main))
        if _ss is not None:
            _saved_mc = os.environ.get(_ss.MAIN_CHECKOUT_ENV)
            os.environ[_ss.MAIN_CHECKOUT_ENV] = _TREE_MAIN.get(str(rt), "")
            try:
                r_main = (_ss.MAIN_CHECKOUT_ENV == MAIN_CHECKOUT_ENV, _ss.main_checkout(rt))
            finally:
                os.environ.pop(_ss.MAIN_CHECKOUT_ENV, None)
                if _saved_mc is not None:
                    os.environ[_ss.MAIN_CHECKOUT_ENV] = _saved_mc
    case("⭐⭐ REAL git: the tree is origin/master AFTER a fetch, a CLONE of its own whose objects come through "
         "alternates from the main checkout, in the private temp dir — though the main checkout never moved",
         inside, (v2, "v2\n", True, True, True))
    case("⭐⭐ review r2: in the clone origin/master is the FETCHED sha — not the main checkout's stale local master "
         "a clone copies — and origin is the main checkout's own URL",
         (r_refs[0], r_refs[1], r_refs[2] != v2), (v2, str(tmp / "origin.git"), True))
    if _ss is not None:
        case("⭐⭐ review r2: session-state.main_checkout, run in the clone with what launch hands a generator, names "
             "the MAIN checkout — where the ledger and the goal-tree log live",
             r_main, (True, (real_main, None)))
    else:
        print("  NOT RUN (no scripts/session-state.py in this tree): the clone's main-checkout case")
    case("⭐⭐ REAL git: after the block the tree is GONE — no private dir, `git worktree list` exactly as before, "
         "and both checkouts untouched",
         (rt.exists(), left_in(rscr), untouched()), (False, [], True))

    def gitdir_files():
        g = real_main / ".git"
        return {str(p.relative_to(g)): p.read_bytes() for p in sorted(g.rglob("*"))
                if p.is_file() and p.name != "FETCH_HEAD"}
    _gd_before = gitdir_files()
    _fresh_once(real_main, wait=5, scratch=str(rscr))
    case("⛔⛔ review r2: a run with master unchanged writes NOTHING in the main repository's git dir — every file "
         "byte-identical (FETCH_HEAD aside); no admin entry, ref or config is ever made there",
         gitdir_files() == _gd_before, True)
    v3 = push(seed, "page.txt", "v3\n", "v3")
    with fresh(real_main, wait=5, scratch=str(rscr)) as (rt3, r3_sha):
        inside3 = (r3_sha, (rt3 / "page.txt").read_text(), rt3 != rt)
    case("⭐ REAL git: the next run is a NEW tree at the new master, never the old one moved",
         (inside3, untouched()), ((v3, "v3\n", True), True))

    # ── backlog #627: the SERVE COPY the explainer server serves merged pages from ──
    serve = tmp / "serve-cache" / "master"
    with fresh(real_main, wait=5, scratch=str(rscr)) as (rt5, r5_sha):
        said5 = serve_copy_line(rt5, r5_sha, copy=serve)
        bad5 = serve_copy_line(rt5, r5_sha, move=lambda m, s, c: (_ for _ in ()).throw(CannotRun("disk full")),
                               copy=serve)
    case("⭐ #627: a fresh rebuild (the on-merge hook's) MOVES the serve copy to the master it built, and says so",
         (said5, sh("rev-parse", "HEAD", cwd=serve), (serve / "page.txt").read_text(), untouched()),
         (f"↻ serve copy moved to origin/master {v3[:12]}", v3, "v3\n", True))
    case("#627: a serve copy that could NOT be moved is SAID, never raised, and names why",
         ("NOT moved" in (bad5 or ""), "disk full" in (bad5 or ""),
          serve_copy_line(tmp / "no-such-tree", v3, copy=tmp / "never-made" / "master"),
          os.path.lexists(tmp / "never-made")),
         (True, True, None, False))
    move_serve_copy(real_main, v2, serve)
    at_v2 = (sh("rev-parse", "HEAD", cwd=serve), (serve / "page.txt").read_text())
    got_r = refresh_serve_copy(real_main, serve, wait=5)
    case("⭐ #627: the server's fetch moves the copy from an OLD master to the current one — and only the copy",
         (at_v2, got_r, sh("rev-parse", "HEAD", cwd=serve), (serve / "page.txt").read_text(), untouched()),
         ((v2, "v2\n"), v3, v3, "v3\n", True))
    (serve / "page.txt").write_text("hand edit in the copy\n")
    move_serve_copy(real_main, v3, serve)
    case("#627: a hand edit in the serve copy is overwritten by the next move (the copy is read-only by contract)",
         (serve / "page.txt").read_text(), "v3\n")
    case("⛔ #627: the serve copy is a `--shared` clone of the MAIN checkout — its objects come through alternates",
         (serve / ".git" / "objects" / "info" / "alternates").read_text().strip(),
         str(pathlib.Path(os.path.realpath(real_main)) / ".git" / "objects"))
    # A SECOND copy, from a DIFFERENT main, through a recording git: the copy, main and git given are the ones
    # used (fixture-variation: each parameter at two distinct values), and the first copy is not touched.
    other_copy, other_calls = tmp / "serve-other" / "master", []

    def rec_git(args, cwd, timeout=GIT_TIMEOUT):
        other_calls.append(args[0])
        return _git(args, cwd, timeout)
    move_serve_copy(seed, v2, other_copy, git=rec_git)
    at_other = (sh("rev-parse", "HEAD", cwd=other_copy),
                (other_copy / ".git" / "objects" / "info" / "alternates").read_text().strip(),
                other_calls[:1], sh("rev-parse", "HEAD", cwd=serve))
    got_other = refresh_serve_copy(real_main, other_copy, wait=5)
    case("#627: the copy, main and git each come from the caller — a second copy cloned from another main, "
         "then refreshed, moves only itself",
         (at_other, got_other, sh("rev-parse", "HEAD", cwd=other_copy), sh("rev-parse", "HEAD", cwd=serve)),
         ((v2, str(pathlib.Path(os.path.realpath(seed))) + "/.git/objects", ["clone"], v3), v3, v3, v3))
    # A recording git that refuses: the case can NEVER reach the real repository, even under a mutant that
    # removes the refusal (one did, and its `fetch_master` ran in the real main checkout — PR for #627).
    real_calls: list = []

    def no_real_git(args, cwd, timeout=GIT_TIMEOUT):
        real_calls.append(args[:2])
        return 1, "must not run"
    r_real = outcome(lambda: refresh_serve_copy(ROOT, serve, git=no_real_git))
    case("⛔ #627: the server's fetch refuses this repository inside the suite (it never fetches the real one)",
         (r_real[0], "never fetches" in str(r_real[1]), real_calls), ("CANNOT RUN", True, []))
    # ⟳ r1 (Codex 5, Claude F1): ROOT in NO repository (the mutation harness's staged copy) made the guard above
    # answer False. The second clause is a WHITELIST: only a repo inside the temp dir this block made is fetched.
    # Two outsiders: one beside the block's temp dir (never a repository, so only the whitelist refuses it), and
    # ROOT's own parent, which is this repository in a checkout but in NONE in the harness's staged copy. Either
    # guard may refuse that one; what is asserted is that it IS refused and git never runs.
    for i, outsider in enumerate((pathlib.Path(os.path.dirname(tempfile.gettempdir())) / "not-the-suites-627",
                                  ROOT.parent)):
        out_calls: list = []

        def out_git(args, cwd, timeout=GIT_TIMEOUT, _c=out_calls):
            _c.append(args[:2])
            return 1, "must not run"
        r_out = outcome(lambda: refresh_serve_copy(outsider, tmp / f"serve-out-{i}" / "master", git=out_git))
        case(f"⛔ #627 r1: the server's fetch refuses a repo OUTSIDE the suite's own temp dir, in git or not ({i})",
             (r_out[0], any(m in str(r_out[1]) for m in (("outside the suite's temp dir",),
                                                           ("outside the suite's temp dir", "never fetches"))[i]),
              out_calls,
              os.path.lexists(tmp / f"serve-out-{i}")), ("CANNOT RUN", True, [], False))

    # ⛔ r2 (Codex M2) — the CLASS: every path a WRITER makes must be the suite's, not only the repo a fetch comes
    # from. One outsider DESTINATION (beside the block's temp dir, never inside it), handed to each writer in turn
    # with REAL git, so a mutant that drops a writer's guard really writes there — and the case sees it. Removed
    # after, whatever the outcome; a mutant's write lands in that one directory and nowhere else.
    _dest = pathlib.Path(os.path.dirname(tempfile.gettempdir())) / f"not-the-suites-627-dest-{os.getpid()}"
    try:
        _w = {
            "refresh_serve_copy": outcome(lambda: refresh_serve_copy(real_main, _dest / "rsc" / "master", wait=5)),
            "move_serve_copy": outcome(lambda: move_serve_copy(real_main, v3, _dest / "msc" / "master")),
            "fresh scratch": outcome(lambda: _fresh_once(real_main, wait=5, scratch=str(_dest / "fs"))),
            "clone_tree": outcome(lambda: clone_tree(real_main, v3, str(tmp / "origin.git"), _dest / "ct" / "tree")),
            "tree_lock": outcome(lambda: tree_lock(_dest / "tl", wait=1).__enter__()),
            "fetch_master": outcome(lambda: fetch_master(_dest / "fm")),
        }
        case("⭐ #627 r2 (Codex M2): EVERY writer refuses a destination outside the suite's temp dir, and none is made",
             ({k: (v[0], "outside the suite's temp dir" in str(v[1])) for k, v in _w.items()},
              os.path.lexists(_dest) and sorted(os.listdir(_dest))),
             ({k: ("CANNOT RUN", True) for k in _w}, False))
    finally:
        shutil.rmtree(_dest, ignore_errors=True)
    # ...and the CONTROL: the same writers handed the suite's OWN paths run, and run git there — a guard that refused
    # everything would pass the case above. `git` records each call's cwd and delegates to the real one.
    _cwds: list[str] = []

    def _rec_git(args, cwd, *a, **k):
        _cwds.append(os.path.realpath(cwd))
        return _git(args, cwd, *a, **k)
    _in_tree = tmp / "ct-627-in" / "tree"
    _in_tree.parent.mkdir(parents=True, exist_ok=True)
    # A different source, sha and url from the outsider call above, each read back: the clone is of `seed`, at v2,
    # with origin set to the url given.
    _in_url = "file:///not-a-real-origin-627.git"
    _ok = (outcome(lambda: clone_tree(tmp / "seed", v2, _in_url, _in_tree, git=_rec_git))[0],
           outcome(lambda: fetch_master(real_main, git=_rec_git))[0])
    case("#627 r2 (Codex M2) control: a writer handed the suite's OWN path runs, and runs git there",
         (_ok, os.path.realpath(_in_tree) in _cwds, os.path.realpath(real_main) in _cwds,
          sh("rev-parse", "HEAD", cwd=_in_tree), sh("remote", "get-url", "origin", cwd=_in_tree)),
         (("ok", "ok"), True, True, v2, _in_url))
    # backlog #1115 cut 5: a page built in the private clone reads the project's branch from the clone's own record. Git
    # copies the source's checked-out branch into it, and writes none when the source's HEAD is at no branch.
    _recorded = []
    for _where in (["checkout", "-q", "-b", "topic"], ["checkout", "-q", "--detach", "HEAD~1"]):
        _source = tmp / f"cut5-{len(_recorded)}"
        sh("clone", "-q", str(tmp / "seed"), str(_source), cwd=tmp)
        sh(*_where, cwd=_source)
        clone_tree(_source, v2, _in_url, tmp / f"cut5-private-{len(_recorded)}")
        _recorded.append(_git(["symbolic-ref", "refs/remotes/origin/HEAD"], tmp / f"cut5-private-{len(_recorded)}"))
    case("explain wave 4 cut 5: the private clone's record names master",
         [(rc, out.strip()) for rc, out in _recorded], [(0, "refs/remotes/origin/master")] * 2)
    # The DEFAULT destination — `copy=None` — is `serve_copy_path()`: the env's path when set, else `~/.cache/…`
    # under the suite's isolated HOME. Identity, and a real move through the default: a `serve_copy_path` that
    # answers any other path (Codex's r2 mutant: a fixed outside dir) reddens this case, and is refused besides.
    _env_copy = tmp / "scp-627" / "master"
    _saved_env = os.environ.get(SERVE_COPY_ENV)
    try:
        os.environ.pop(SERVE_COPY_ENV, None)
        _default = serve_copy_path()
        os.environ[SERVE_COPY_ENV] = str(_env_copy)
        _named = serve_copy_path()
        _moved = outcome(lambda: refresh_serve_copy(real_main, wait=5))
    finally:
        if _saved_env is None:
            os.environ.pop(SERVE_COPY_ENV, None)
        else:
            os.environ[SERVE_COPY_ENV] = _saved_env
    case("#627 r2 (Codex M2): serve_copy_path is the env's path, else ~/.cache/explainer-serve/master; copy=None "
         "moves exactly that copy",
         (_default == pathlib.Path.home() / ".cache" / "explainer-serve" / "master", _named == _env_copy,
          _moved[0], (_env_copy / ".git").is_dir() and sh("rev-parse", "HEAD", cwd=_env_copy) == _moved[1]),
         (True, True, "ok", True))
    # ...and the copy a fresh run moves (the on-merge half) is refused there too: said, never raised, never made.
    with fresh(real_main, wait=5, scratch=str(rscr)) as (_r2t, _r2sha):
        _r2line = serve_copy_line(_r2t, _r2sha, copy=_dest / "scl" / "master")
    case("#627 r2 (Codex M2): the on-merge serve-copy move SAYS it refused an outside copy, and made nothing",
         ("NOT moved" in _r2line and "outside the suite's temp dir" in _r2line, os.path.lexists(_dest)), (True, False))
    shutil.rmtree(_dest, ignore_errors=True)

    def _main_says(line):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            main(["--all"], stdin=io.StringIO(""), run=lambda s, t, w: (0, ""), pages={"x": "x.py"},
                 tree_for=fake_tree, serve_line=lambda t, s: line, pages_dir=served_dir)
        return buf.getvalue()
    case("#627: main() prints the serve-copy line a rebuild produced, and nothing when there is none",
         ("SERVE-LINE-627" in _main_says("SERVE-LINE-627"), "serve copy" in _main_says(None)), (True, False))

    # The old fixed path, `.claude/regen-tree`, in each state that made the reuse design destroy work.
    old = real_main / ".claude" / "regen-tree"

    def at_old_path(make):
        shutil.rmtree(real_main / ".claude", ignore_errors=True)
        make()
        got = outcome(lambda: _fresh_once(real_main, wait=5, scratch=str(rscr)))
        return got[0], untouched(), left_in(rscr)

    def forged(target):
        def make():
            old.mkdir(parents=True)
            (old / ".git").write_text(f"gitdir: {target}\n")
            (old / "page.txt").write_text("forged tree's file\n")
        return make
    case("⛔⛔ review r1 X1/C1: a FORGED .git at the old path pointing at the MAIN checkout's git dir — the run "
         "succeeds and NOTHING in either checkout moves",
         at_old_path(forged(real_main / ".git")) + ((old / "page.txt").read_text(),),
         ("ok", True, [], "forged tree's file\n"))
    case("⛔⛔ review r1 X1/C1: a forged .git pointing at ANOTHER worktree's admin dir — nothing moves",
         at_old_path(forged(real_main / ".git" / "worktrees" / "other")), ("ok", True, []))

    def symlink_to_main():
        old.parent.mkdir(parents=True)
        old.symlink_to(real_main)
    case("⛔⛔ a symlink at the old path to the main checkout — nothing moves", at_old_path(symlink_to_main),
         ("ok", True, []))
    shutil.rmtree(real_main / ".claude", ignore_errors=True)
    sh("worktree", "add", "-q", "-b", "atpath", str(old), cwd=real_main)
    (old / "page.txt").write_text("a REAL worktree's uncommitted edit\n")
    (old / "new.txt").write_text("its untracked file\n")
    before = (snap(real_main), snap(other), sh("worktree", "list", "--porcelain", cwd=real_main))
    old_snap = snap(old)
    got = outcome(lambda: _fresh_once(real_main, wait=5, scratch=str(rscr)))
    case("⛔⛔ review r1 C1 (3): a REAL worktree on a branch at the old path, with uncommitted work — its edit and "
         "untracked file survive, and so do both other checkouts",
         (got[0], snap(old) == old_snap, untouched(), left_in(rscr)), ("ok", True, True, []))

    # ⛔⛔ review r1 X2/C3, THE SWAP: the tree is replaced by a symlink to someone else's checkout after the
    # read-back. Nothing destructive runs any more, and the removal follows no symlink. Pinned behaviour, not a
    # defence: same-user tampering is out of scope (module docstring → THREAT MODEL).
    for name, target in (("ANOTHER linked worktree", other), ("the MAIN checkout", real_main)):
        with contextlib.redirect_stdout(io.StringIO()):
            with fresh(real_main, wait=5, scratch=str(rscr)) as (st, _s):
                st.rename(st.parent / "aside")
                st.symlink_to(target)
        case(f"⛔⛔ review r1 X2/C3: the tree swapped for a symlink to {name} before removal — that checkout is "
             f"untouched, and this run's own directory is still removed",
             (target.is_dir(), untouched(), left_in(rscr)), (True, True, []))

    # ⛔ review r3 R3-F1, AS REPRODUCED: right after `clone` returns, `<private>/tree` is renamed aside and a
    # symlink to a CLEAN main checkout on `master` (whose master IS origin/master, so a checkout of the sha
    # succeeds) put in its place. Round 2 ran `checkout --detach` there — detaching that checkout's HEAD — and
    # its `realpath` read-back accepted it. Pinned behaviour of the `lstat` and exact-path checks; NOT a claim
    # of race-freedom (module docstring → THREAT MODEL).
    clean_main = tmp / "cleanmain"
    sh("clone", "-q", "origin.git", "cleanmain")

    def swap_after_clone(args, cwd, timeout=GIT_TIMEOUT):
        got = _git(args, cwd, timeout)
        if args[:1] == ["clone"] and got[0] == 0:
            t = pathlib.Path(args[-1])
            t.rename(t.parent / "tree-aside")
            t.symlink_to(clean_main)
        return got
    _sw1 = outcome(lambda: _fresh_once(clean_main, git=swap_after_clone, wait=5, scratch=str(rscr)))
    case("⛔ review r3 R3-F1: <private>/tree swapped for a symlink to a clean main checkout right after the clone — "
         "refused before any in-clone git verb; that checkout's HEAD is still on its branch",
         (_sw1[0], "is a symlink or not a directory" in _sw1[1], sh("symbolic-ref", "-q", "HEAD", cwd=clean_main),
          left_in(rscr)), ("CANNOT RUN", True, "refs/heads/master", []))
    # The temp root itself swapped for a symlink to where it now lives, right after the clone: `<private>/tree`
    # is still a real directory by `lstat`, but git reads it back under ANOTHER path. `realpath` on both sides
    # accepted that; the exact compare refuses it.
    _anc = tmp / "rscratch-anc"
    _anc.mkdir()

    def move_root_after_clone(args, cwd, timeout=GIT_TIMEOUT):
        got = _git(args, cwd, timeout)
        if args[:1] == ["clone"] and got[0] == 0:
            _anc.rename(tmp / "rscratch-anc-real")
            _anc.symlink_to(tmp / "rscratch-anc-real")
        return got
    _sw2 = outcome(lambda: _fresh_once(clean_main, git=move_root_after_clone, wait=5, scratch=str(_anc)))
    if _anc.is_symlink():
        _anc.unlink()
        (tmp / "rscratch-anc-real").rename(_anc)
    case("⛔ review r3 R3-F1: read_back compares the tree path EXACTLY — a tree git reads back under another path "
         "(its temp root moved behind a symlink) is refused, never accepted through realpath; and removed",
         (_sw2[0], "not the tree itself" in _sw2[1], left_in(_anc)), ("CANNOT RUN", True, []))

    # ⛔⛔ review r2 F1, AS REPRODUCED: `<common>/worktrees` renamed aside and replaced, mid-run, by a symlink to
    # unrelated data holding a same-named directory. Round 1's cleanup deleted that directory. Nothing reads or
    # deletes under `<common>` now, so the data must survive byte for byte.
    _wt_dir, _wt_aside = real_main / ".git" / "worktrees", real_main / ".git" / "worktrees-real"
    _ext_wt = tmp / "ext-worktrees"
    (_ext_wt / "tree").mkdir(parents=True)
    (_ext_wt / "tree" / "UNCOMMITTED").write_text("outside work\n")
    with contextlib.redirect_stdout(io.StringIO()):
        with fresh(real_main, wait=5, scratch=str(rscr)) as (_f1_tree, _s):
            _wt_dir.rename(_wt_aside)
            _wt_dir.symlink_to(_ext_wt)
    _wt_dir.unlink()
    _wt_aside.rename(_wt_dir)
    case("⛔⛔ review r2 F1: <common>/worktrees swapped for a symlink to unrelated data mid-run is never followed — "
         "that data survives byte for byte, and this run's own directory is still removed",
         (_read(_ext_wt / "tree" / "UNCOMMITTED"), left_in(_ext_wt), left_in(rscr), untouched()),
         ("outside work\n", ["tree"], [], True))
    # ⛔⛔ review r2 F2, AS REPRODUCED: a LIVE worktree's admin `gitdir` rewritten to name this run's tree. Round 1
    # inferred ownership from that text and deleted the entry; `git status` in the victim then failed.
    _vic = real_main / ".git" / "worktrees" / "other" / "gitdir"
    _vic_text = _vic.read_text()
    with contextlib.redirect_stdout(io.StringIO()):
        with fresh(real_main, wait=5, scratch=str(rscr)) as (_f2_tree, _s):
            _vic.write_text(f"{_f2_tree}/.git\n")
    _vic_after = (_vic.parent.is_dir(), sh("status", "--porcelain", cwd=other).startswith("ERR"))
    _vic.write_text(_vic_text)
    case("⛔⛔ review r2 F2: another worktree whose `gitdir` text names this run's tree keeps its admin entry, and "
         "`git status` there still works",
         (_vic_after, untouched()), ((True, False), True))

    sh("worktree", "add", "-q", "--detach", str(tmp / "linked"), cwd=real_main)
    before = (snap(real_main), snap(other), sh("worktree", "list", "--porcelain", cwd=real_main))
    with fresh(tmp / "linked", wait=5, scratch=str(rscr)) as (r_l, r_l_sha):
        r_l_alt = _read(r_l / ".git" / "objects" / "info" / "alternates").strip()
        r_l_main = _TREE_MAIN.get(str(r_l))
    case("⭐ REAL git: run from a LINKED worktree, the clone is still made from the MAIN checkout, at origin/master",
         (r_l_sha, r_l_alt, r_l_main, outcome(lambda: main_of(tmp / "linked"))),
         (v3, str(real_main / ".git" / "objects"), str(real_main), ("ok", (real_main, real_main / ".git"))))

    # ⛔⛔ review r1 X3, A GENERATOR THAT OUTLIVES ITS BOUND: it starts a child in its own group, which writes a
    # marker 1.5 s later, and sleeps. Timed out at 0.8 s, the WHOLE group must be gone before launch returns.
    _slow = ("import os, subprocess, sys, time\nd = os.environ['REGEN_TEST_DIR']\n"
             "open(os.path.join(d, 'gen.pid'), 'w').write(str(os.getpid()))\n"
             "subprocess.Popen([sys.executable, '-c', 'import sys, time; time.sleep(1.5); "
             "open(sys.argv[1], \"w\").write(\"late\")', os.path.join(d, 'late')])\n"
             "open(os.path.join(d, 'started'), 'w').write('1')\ntime.sleep(30)\n")
    v4 = push(seed, "scripts/slow.py", _slow, "a slow generator")
    marks = tmp / "marks"
    marks.mkdir()
    os.environ["REGEN_TEST_DIR"] = str(marks)
    before = (snap(real_main), snap(other), sh("worktree", "list", "--porcelain", cwd=real_main))
    t_slow = time.monotonic()
    with fresh(real_main, wait=5, scratch=str(rscr)) as (srt, s_sha):
        slow_res = regen(["slow"], {"slow": "slow.py"}, timeout=0.8, tree=srt)
    t_slow = time.monotonic() - t_slow
    time.sleep(1.2)
    case("⛔⛔ review r1 X3: a timed-out generator's WHOLE process group is ended — its child never writes its "
         "marker — and the tree is removed only after",
         (s_sha, slow_res[0]["rc"], (marks / "started").exists(), (marks / "late").exists(), left_in(rscr),
          untouched(), t_slow < 8), (v4, 124, True, False, [], True, True))

    # ⛔⛔ review r1 X3, the runner STOPPED from outside (the Refresh timeout's SIGTERM): a real child process
    # runs this file's own `fresh` + `regen`, its generator is the slow one, and it is signalled mid-build.
    _driver = tmp / "driver.py"
    _driver.write_text(
        "import importlib.util, pathlib, sys\n"
        "spec = importlib.util.spec_from_file_location('rp', sys.argv[1]); rp = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(rp); rp._bind_server(); rp.install_signal_handlers()\n"
        "with rp.fresh(pathlib.Path(sys.argv[2]), wait=5, scratch=sys.argv[3]) as (t, s):\n"
        "    rp.regen(['slow'], {'slow': 'slow.py'}, timeout=60, tree=t)\n")

    def start_driver():
        for f in marks.iterdir():
            f.unlink()
        p = subprocess.Popen([sys.executable, str(_driver), str(pathlib.Path(__file__).resolve()), str(real_main),
                              str(rscr)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=_env())
        deadline = time.monotonic() + 30
        while not (marks / "started").exists() and time.monotonic() < deadline and p.poll() is None:
            time.sleep(0.05)
        return p, int((marks / "gen.pid").read_text()) if (marks / "gen.pid").exists() else None

    def stop(p):
        """The driver's exit code, or 'hung' (then killed) — a mutant that keeps it alive is a red case, never a
        suite that dies on an uncaught TimeoutExpired."""
        try:
            return p.wait(timeout=15)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            return "hung"

    def alive(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        return True

    drv, gen_pid = start_driver()
    drv.send_signal(signal.SIGTERM)
    drv_rc = stop(drv)
    gen_after = alive(gen_pid) if gen_pid else "no generator started"
    if gen_pid and gen_after:                        # a mutant left it running: end it, so nothing leaks
        with contextlib.suppress(ProcessLookupError):
            os.killpg(gen_pid, signal.SIGKILL)
    time.sleep(1.7)
    case("⛔⛔ review r1 X3: a runner sent SIGTERM mid-build KILLS its generator's group first, then removes its tree "
         "and frees the lock",
         (drv_rc, gen_after, (marks / "late").exists(), left_in(rscr), outcome(lambda: try_lock(0.3, real_main)),
          untouched()),
         (128 + signal.SIGTERM, False, False, [], ("ok", "entered"), True))
    drv, gen_pid = start_driver()
    drv.kill()
    stop(drv)
    held = outcome(lambda: try_lock(0.3, real_main))[0]
    gen_lived = alive(gen_pid) if gen_pid else "no generator started"
    if gen_pid:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(gen_pid, signal.SIGKILL)
        _dl = time.monotonic() + 10
        while alive(gen_pid) and time.monotonic() < _dl:
            time.sleep(0.05)
    case("⛔⛔ review r1 X3: a runner SIGKILLed mid-build cannot release the lock while its generator runs — the "
         "generator inherited it — and it is free once that generator is gone",
         (gen_lived, held, outcome(lambda: try_lock(0.3, real_main))), (True, "CANNOT RUN", ("ok", "entered")))
    for leftover in rscr.iterdir():                  # the SIGKILLed run's own crash leftover, by construction
        shutil.rmtree(leftover)
    os.environ.pop("REGEN_TEST_DIR", None)

    busy_calls: list = []

    def only_names_main(args, cwd, timeout=GIT_TIMEOUT):
        busy_calls.append(args[:2])
        return _git(args, cwd, timeout) if "--git-common-dir" in args else (1, "must not run")
    with tree_lock(real_main, wait=5):
        r_busy = outcome(lambda: fresh(real_main, git=only_names_main, wait=0.3).__enter__())
    case("⛔ REAL lock: fresh() waits for a running rebuild's lock and says CANNOT RUN; only main_of ran git",
         (r_busy[0], "held" in str(r_busy[1]), busy_calls), ("CANNOT RUN", True, [["rev-parse", "--path-format=absolute"]]))
    sh("remote", "set-url", "origin", str(tmp / "gone.git"), cwd=real_main)
    r3 = outcome(lambda: _fresh_once(real_main, wait=5, scratch=str(rscr)))
    case("⛔ REAL git: an unreachable origin is CANNOT RUN — no tree is added, nothing is built from an old one",
         (r3[0], "git fetch" in r3[1], left_in(rscr)), ("CANNOT RUN", True, []))
    shutil.rmtree(tmp, ignore_errors=True)

    # ⛔ Task 2 review r1 (Codex MAJOR = Claude MINOR 2): the server is loaded LAZILY, inside main's guarded path.
    # Each case runs a COPY of this runner, alone in a scratch dir, next to a server that is MISSING or that RAISES
    # when loaded — so what is measured is this file's own start-up, never the real server's.
    lz = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="regen-lazy-")))

    def lazy_run(server_src, *args, stdin=""):
        d = pathlib.Path(tempfile.mkdtemp(dir=lz))
        me = pathlib.Path(__file__).resolve()          # by `__file__`, not by name: the copy is not a call edge
        shutil.copy2(me, d / me.name)
        if server_src is not None:
            (d / "explainer-serve.py").write_text(server_src)
        p = subprocess.run([sys.executable, str(d / me.name), *args], input=stdin, capture_output=True,
                           text=True, timeout=60, cwd=d)
        return p.returncode, p.stdout + p.stderr

    _raising = "raise RuntimeError('lazy-load probe: this server cannot load')\n"
    _merge = json.dumps({"tool_input": {"command": "gh pr merge 5 --squash"}})
    h_rc, h_out = lazy_run(None, "--help")
    b_rc, b_out = lazy_run(None, "--no-such-flag")
    case("⛔ Task 2 r1: --help and an argument error never load the server — a copy with NO explainer-serve.py "
         "prints usage (rc 0) and argparse's own error (rc 2), and neither prints a traceback",
         (h_rc, "usage:" in h_out, b_rc, "unrecognized arguments" in b_out, "Traceback" in h_out + b_out),
         (0, True, 2, True, False))
    rows = [lazy_run(src, *argv, stdin=stdin) for src in (None, _raising)
            for argv, stdin in ((["--all"], ""), (["--hook"], _merge))]
    case("⛔ Task 2 r1: a server that is missing or RAISES on load is a NAMED CANNOT RUN — `--all` and `--hook` exit 2 "
         "(backlog #493) — and never a traceback",
         [(rc, "CANNOT RUN" in out, "explainer-serve.py did not load" in out, "Traceback" in out) for rc, out in rows],
         [(2, True, True, False), (2, True, True, False)] * 2)
    # ⛔ fix-493 r1 (Claude M1): `regen-pages.sh` runs on EVERY Edit/Write. A server that cannot load must not turn
    # an edit that is due no page into exit 2 — the pages due are decided first, without the server. When one IS
    # due, the CANNOT RUN says no banner was raised (the marker is the server's to write).
    _edit_readme = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "/x/README.md"}})
    _m1 = [lazy_run(_raising, "--hook", stdin=_edit_readme), lazy_run(_raising, "--hook", stdin=_merge),
           lazy_run(_raising, "--page", "goals", "--after-edit")]
    case("⛔ fix-493 r1 (Claude M1): a server that RAISES on load leaves an edit that is due no page silent at rc 0; a "
         "merge exits 2 saying NO banner was raised; an edit hook's --page --after-edit exits 75 (could not check)",
         [(rc, out.strip() == "" if i == 0 else "no FAILED banner was raised" in out) for i, (rc, out) in enumerate(_m1)],
         [(0, True), (2, True), (CANNOT_CHECK, True)])
    case("⛔ Task 2 r1: the CANNOT RUN line itself carries the server's own error",
         [ln for ln in rows[2][1].splitlines()
          if "CANNOT RUN" in ln and "RuntimeError: lazy-load probe: this server cannot load" in ln] != [], True)

    # ⛔ Task 2 review r2 (Claude MINOR 1): a stop signal that lands WHILE the server loads is a stop, never a
    # failed load. The copy's server writes a marker and then sleeps; the case signals the copy once the marker
    # exists, so the SIGTERM lands inside `_bind_server`. origin/master exits 143 there; so must this file.
    _slow = ("import pathlib, time\n(pathlib.Path(__file__).parent / 'loading').write_text('x')\n"
             "time.sleep(30)\n")

    def stopped_during_load(*args, stdin=""):
        d = pathlib.Path(tempfile.mkdtemp(dir=lz))
        me = pathlib.Path(__file__).resolve()          # by `__file__`, not by name: the copy is not a call edge
        shutil.copy2(me, d / me.name)
        (d / "explainer-serve.py").write_text(_slow)
        p = subprocess.Popen([sys.executable, str(d / me.name), *args], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=d)
        # fix-493 r1 (Claude M1): `--hook` reads its payload BEFORE it loads the server (which pages are due is
        # decided first), so the payload is handed over up front — else the load is never reached.
        p.stdin.write(stdin)
        p.stdin.close()
        p.stdin = None      # else Python 3.12's communicate() flushes the closed pipe and raises ValueError (3.13+ skips it)
        deadline = time.monotonic() + 20
        while not (d / "loading").exists() and time.monotonic() < deadline and p.poll() is None:
            time.sleep(0.05)
        reached = (d / "loading").exists()
        if p.poll() is None:
            p.send_signal(signal.SIGTERM)
        try:
            out, _ = p.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            p.kill()
            out, _ = p.communicate()
        return reached, p.returncode, "did not load" in out, "Traceback" in out

    case("⛔ Task 2 r2: a SIGTERM that lands while the server is loading exits 143 under `--all` and `--hook` — "
         "a stop, never reported as \"did not load\" (and never rc 0 under the hook)",
         [stopped_during_load("--all"), stopped_during_load("--hook", stdin=_merge)],
         [(True, 143, False, False)] * 2)
    shutil.rmtree(lz, ignore_errors=True)

    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    install_signal_handlers()
    sys.exit(main())
