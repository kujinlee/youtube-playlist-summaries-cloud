#!/usr/bin/env python3
"""Ratchet: every page answers one declared question, and the untyped pages only get fewer (backlog #479).

WHAT IT CHECKS (comprehensibility-suite spec §5, first three DECIDED clauses, and §6.2 Q4-A; plan Task 11)
  * REGISTRY  no two page types declare the same question (case and whitespace folded); every `REGENERABLE` key
              of the registered page runner, and every hand-written type, has a question in
              `page_markup.PAGE_TYPES`.
  * PAGES     a page is every tracked `.html` file under docs/explainers/ that is not a `.fragment.html`. Each
              declares a hand-written type (`page_markup.page_type`) or is a line of the LEGACY LIST,
              scripts/legacy-explainer-pages.txt, and never both. A line with no tracked page fails: the list is an
              inventory. A missing list is a failure, never a skip.
  * SINCE     only with `--base`: no page ADDED since the fork point carries `-brief-` in its name, and the list
              holds no line it did not hold there. Where the fork point has no list (the branch that creates it,
              or one that moves it), the lines allowed are the pages untyped AT the fork point; with PAGES above,
              that makes the list exactly those pages less the ones typed or deleted since.

"NEW" IS READ FROM THE FORK POINT, NOT FROM THE LIST. Seven walkthroughs typed by plan Task 10 keep their
`-brief-` names and, being typed, may not be in the list; a rule "`-brief-` and not listed" would refuse them.

WHAT IT READS. Pages and the list come from HEAD's tree through git, never from the directory, so an untracked or
uncommitted page is NOT judged until it is committed. The registry and the page runner are this checkout's files;
the runner is found through scripts/explainer-pages.json by the server's own `register_pages`, not a second reader.
The base is `git merge-base HEAD <base>`, as check-sweep-growth.py takes it.

EXIT: 0 clean; 1 a problem, each named; 2 CANNOT RUN (treat this as NOT RUN): git failed, the base names no
commit or shares no history with HEAD (a shallow clone), a page or the list is not UTF-8, the registration is
absent or refused, or anything raised.

BOUNDS. Without `--base` the SINCE rules are not checked, and the last line says so. Two differently worded
questions that overlap are read at the architecture review. The order of the list's lines, and a line repeated, are not judged.

NO-CALLER: the CI step is the comprehensibility-suite plan's Task 13, after Task 12 adds the section and owned-number rules; until then it is run by hand.

Usage:
    python3 scripts/check-page-types.py --base origin/master
    python3 scripts/check-page-types.py --self-test  # 31 cases
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
from unittest import mock

SCRIPTS = pathlib.Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import page_markup  # noqa: E402

LEGACY_REL = "scripts/legacy-explainer-pages.txt"
PAGES_REL = "docs/explainers/"
RETIRED_NAME = "-brief-"


class CannotRun(Exception):
    """The gate could not read what it judges. Never a pass, and never a finding."""


def _git(repo: pathlib.Path, *args: str, stdin: bytes = b"") -> bytes:
    """IO. git's stdout as BYTES. Any failure is CannotRun, so no caller can read one as an empty answer."""
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True)
    except OSError as exc:
        raise CannotRun(f"git did not start ({exc})") from None
    if r.returncode != 0:
        why = r.stderr.decode("utf-8", "replace").strip()[:200] or "no message"
        raise CannotRun(f"`git {' '.join(args)}` failed, exit {r.returncode}: {why}")
    return r.stdout


def _decoded(raw: bytes, what: str) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CannotRun(f"{what} is not UTF-8 (byte {exc.start})") from None


def snapshot(repo: pathlib.Path, rev: str) -> "tuple[dict[str, bytes], bytes | None]":
    """IO. What `rev` tracks, as bytes: ({page name: page}, the legacy list or None when it tracks none). A page's
    name is its path under docs/explainers/, as the list spells it; a fragment is the composer's input, not a page."""
    listing = _decoded(_git(repo, "ls-tree", "-r", "-z", rev, "--", PAGES_REL, LEGACY_REL), f"a file name at {rev}")
    records = (rec.partition("\t") for rec in listing.split("\0") if rec)
    ids = {path: meta.split()[2] for meta, _, path in records if path == LEGACY_REL or (
        path.lower().endswith(".html") and not path.lower().endswith(".fragment.html"))}
    raw = _git(repo, "cat-file", "--batch", stdin="".join(f"{oid}\n" for oid in ids.values()).encode("ascii"))
    blobs, at = {}, 0
    for path in ids:
        end = raw.find(b"\n", at)
        header = raw[at:end].split()
        if end < 0 or len(header) != 3 or header[1] != b"blob":
            raise CannotRun(f"{path} at {rev} is not a file git can read ({raw[at:end][:80]!r})")
        start, size = end + 1, int(header[2])
        if len(raw) < start + size:
            raise CannotRun(f"{path} at {rev} was cut short")
        blobs[path] = raw[start:start + size]
        at = start + size + 1
    listed = blobs.pop(LEGACY_REL, None)
    return {path.removeprefix(PAGES_REL): blob for path, blob in blobs.items()}, listed


def page_texts(blobs: dict[str, bytes], rev: str) -> dict[str, str]:
    """PURE. `snapshot`'s pages as text. RAISES CannotRun on one that is not UTF-8."""
    return {name: _decoded(blob, f"{PAGES_REL}{name} at {rev}") for name, blob in blobs.items()}


def list_lines(blob: bytes, rev: str) -> list[str]:
    """PURE. The legacy list's lines, as written: a blank one, or one with a stray character, names no page, and
    `page_problems` says so."""
    text = _decoded(blob, f"{LEGACY_REL} at {rev}")
    return text.removesuffix("\n").split("\n") if text else []


def declaration(text: str) -> "tuple[str | None, str | None]":
    """PURE. (the page's declared type or None, why `page_markup.page_type` refused its declaration or None)."""
    try:
        return page_markup.page_type(text), None
    except ValueError as exc:
        return None, str(exc)


def untyped(pages: dict[str, str]) -> set[str]:
    """PURE. The pages that declare nothing. A refused declaration is not "nothing"; `page_problems` names it."""
    return {name for name, text in pages.items() if declaration(text) == (None, None)}


_SERVER = None


def _server():
    """`explainer-serve.py`, loaded once: `register_pages` is the ONE reader of the registration and its runner."""
    global _SERVER
    if _SERVER is None:
        spec = importlib.util.spec_from_file_location("_page_types_server", SCRIPTS / "explainer-serve.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        _SERVER = mod
    return _SERVER


def generated_types(repo: pathlib.Path) -> list[str]:
    """IO. The `REGENERABLE` keys of the runner `repo`'s registration names. The runner is parsed, never run."""
    server = _server()
    try:
        runner = server.register_pages(repo / "scripts")
    except server.BadRegistration as exc:
        raise CannotRun(str(exc)) from None
    if runner is None:
        raise CannotRun(f"scripts/{server.REGISTRATION} is absent, so the generated page types are unknown")
    return list(server.REGENERABLE)


def registry_problems(types: dict[str, str], hand: tuple[str, ...], generated: list[str]) -> list[str]:
    """PURE. 11.1 and 11.2: every type has a question, and no two have the same one."""
    out, asked = [], {}
    for name in [*generated, *hand]:
        if not types.get(name, "").strip():
            out.append(f"page type {name!r} declares no question in page_markup.PAGE_TYPES")
    for name, question in types.items():
        folded = " ".join(question.casefold().split())
        if folded in asked:
            out.append(f"page types {asked[folded]!r} and {name!r} declare the same question: {question.strip()!r}")
        asked.setdefault(folded, name)
    return out


def page_problems(pages: dict[str, str], listed: list[str]) -> list[str]:
    """PURE. 11.3, 11.6 and 11.7: each page is typed or listed, never both, and each line is a page."""
    out = []
    for name, text in sorted(pages.items()):
        kind, refused = declaration(text)
        if refused is not None:
            out.append(f"{PAGES_REL}{name}: {refused}")
        elif kind is None and name not in listed:
            out.append(f"{PAGES_REL}{name} declares no type: compose it from a fragment with one "
                       f'<meta name="{page_markup.TYPE_META}"> ({" or ".join(page_markup.HAND_TYPES)})')
        elif kind is not None and name in listed:
            out.append(f"{LEGACY_REL} lists {name!r}, which declares type {kind!r}: remove the line")
    for line in listed:
        if line not in pages:
            out.append(f"{LEGACY_REL} lists {line!r}, and HEAD has no tracked page of that name: remove the line")
    return out


def since_problems(added: set[str], listed: list[str], allowed: set[str]) -> list[str]:
    """PURE. 11.4 and 11.5: no page `added` since the fork point is named `-brief-`, and every listed line is one
    `allowed` there."""
    out = [f"{PAGES_REL}{name} is a new page with {RETIRED_NAME} in its name: name it for its type"
           for name in sorted(added) if RETIRED_NAME in name.rpartition("/")[2]]
    out += [f"{LEGACY_REL} gained {line!r}: the list only shrinks, so a new page declares a type instead"
            for line in listed if line not in allowed]
    return out


def fork_point(repo: pathlib.Path, base: str) -> str:
    """IO. `git merge-base HEAD <base>`, so what `base` did after the fork is not read as this branch's."""
    try:
        _git(repo, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}")
    except CannotRun:
        raise CannotRun(f"--base {base!r} names no commit in this repository") from None
    return _git(repo, "merge-base", "HEAD", base).decode("ascii").strip()


def problems(repo: pathlib.Path, base: "str | None") -> list[str]:
    """IO. Every problem, as one sentence each. RAISES CannotRun when something it judges could not be read.
    `base` None skips the SINCE rules; the caller says so. Each rule group only appends: a further one is one more
    line here."""
    out = registry_problems(page_markup.PAGE_TYPES, page_markup.HAND_TYPES, generated_types(repo))
    blobs, list_blob = snapshot(repo, "HEAD")
    if not blobs:
        raise CannotRun(f"HEAD tracks no page under {PAGES_REL}")
    pages = page_texts(blobs, "HEAD")
    listed = [] if list_blob is None else list_lines(list_blob, "HEAD")
    if list_blob is None:
        out.append(f"{LEGACY_REL} is missing from HEAD: it is the inventory of untyped pages, so without it no "
                   "untyped page can be told from a new one")
    else:
        out += page_problems(pages, listed)
    if base is not None:
        fork = fork_point(repo, base)
        there, list_there = snapshot(repo, fork)
        allowed = untyped(page_texts(there, fork)) if list_there is None else set(list_lines(list_there, fork))
        out += since_problems(set(pages) - set(there), listed, allowed)
    return out


def main(argv: list[str] | None = None, root: pathlib.Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--base", help="compare with the fork point from this ref (the SINCE rules)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    try:
        found = problems(root, args.base)
    except CannotRun as exc:
        print(f"CANNOT RUN: {exc} — treat this as NOT RUN", file=sys.stderr)
        return 2
    except Exception as exc:  # an uncaught crash would exit 1, the code of a real finding
        print(f"CANNOT RUN: the check raised {type(exc).__name__}: {exc} — treat this as NOT RUN", file=sys.stderr)
        return 2
    for p in found:
        print(f"FAIL: {p}")
    print(f"page types: {len(found)} problem(s) in HEAD's pages and the registry")
    if args.base is None:
        print(f"NOT CHECKED, no --base: pages added with {RETIRED_NAME} in the name, and lines added to {LEGACY_REL}")
    return 1 if found else 0


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: it builds git repositories (backlog #373)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    with tempfile.TemporaryDirectory() as shelf:
        return _cases(shelf)


def _cases(shelf: str) -> int:
    """Every case. `shelf` is the empty directory the starting repositories are built in."""
    print("check-page-types --self-test")
    cases, failures = 0, 0

    # ⚠ THE FAILURE LINE IS A CONTRACT: `check-plan-code.py` reads `[FAIL] <name>: got … want …`.
    def case(name: str, got, want) -> None:
        nonlocal cases, failures
        cases += 1
        if got == want:
            print(f"  ✓ {name}")
        else:
            failures += 1
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")

    def page(kind: str | None = None, more: str = "") -> str:
        meta = "" if kind is None else f'<meta name="page-type" content="{kind}">'
        return f"<!doctype html><html><head><title>t</title>{meta}{more}</head><body>b</body></html>\n"

    def runner(*keys: str, table: str = "REGENERABLE") -> str:
        return (f"EXPLAINER_PAGE_RUNNER = True\n{table} = {({k: 'gen.py' for k in keys})!r}\n"
                "PAGE_SOURCES = {}\nREGEN_TIMEOUTS = {}\n")

    def listing(*names: str) -> str:
        return "".join(f"{n}\n" for n in names)

    X = "docs/explainers/"
    REG = "scripts/explainer-pages.json"
    GENERATED = ("goal-tree", "backlog-table", "features", "goals")
    OLD, ARCHIVE, WALK = "2026-01-01-brief-old.html", "archive.html", "2026-01-02-brief-walk.html"
    # The real repository's shape: two legacy pages listed; a fragment, never a page; and a page typed AFTER it was
    # named `-brief-` (Task 10's seven). The runner is not called regen-pages.py, so a hard-coded name cannot find it.
    BASE = {REG: json.dumps({"runner": "a-runner.py"}), "scripts/a-runner.py": runner(*GENERATED),
            X + OLD: page(), X + ARCHIVE: page(), X + WALK: page("walkthrough"),
            X + "2026-01-02-brief-walk.fragment.html": "<p>no head</p>\n", X + "notes.md": "n\n",
            LEGACY_REL: listing(OLD, ARCHIVE)}

    def git(root: pathlib.Path, *args: str) -> None:
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root,
                       capture_output=True, check=True)

    def commit(root: pathlib.Path, tree: dict) -> None:
        """Apply `tree` (`{path: str | bytes | None}`, None deletes) over the work tree and commit it."""
        for path, content in tree.items():
            p = root / path
            if content is None:
                p.unlink()
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        git(root, "add", "-A")
        git(root, "commit", "-q", "--allow-empty", "-m", "c")

    built: list = []            # [(the tree, its repository)]: each starting tree is committed ONCE, then copied

    def started(start: dict) -> pathlib.Path:
        """The repository holding `start` on branch `base`, with `work` forked there and checked out."""
        for tree, root in built:
            if tree is start:
                return root
        root = pathlib.Path(shelf) / str(len(built))
        root.mkdir()
        git(root, "init", "-q", "--template=", "-b", "base")
        commit(root, start)
        git(root, "checkout", "-q", "-b", "work")
        built.append((start, root))
        return root

    @contextlib.contextmanager
    def world(head: dict, start: "dict | None" = None, later: "dict | None" = None):
        """A copy of `started(start)` (BASE by default), with `head` committed on `work` (checked out) and `later`
        on `base`, AFTER the fork."""
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td) / "repo"
            shutil.copytree(started(BASE if start is None else start), root)
            if later is not None:
                git(root, "checkout", "-q", "base")
                commit(root, later)
                git(root, "checkout", "-q", "work")
            if head:
                commit(root, head)
            yield root

    def gate(root: pathlib.Path, *args: str) -> tuple[int, list[str], str]:
        """`main` over `root`: (rc, the FAIL lines, everything printed)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = main(list(args), root)
        text = out.getvalue()
        return rc, [ln for ln in text.splitlines() if ln.startswith("FAIL: ")], text

    def run(head: dict, *, base: "str | None" = "base", start: "dict | None" = None,
            later: "dict | None" = None) -> tuple[int, list[str], str]:
        with world(head, start, later) as root:
            return gate(root, *([] if base is None else ["--base", base]))

    def found(result: tuple, *needles: str) -> tuple:
        """(rc, how many problems, whether one problem line holds every needle)."""
        rc, fails, _text = result
        return rc, len(fails), any(all(n in ln for n in needles) for ln in fails)

    def not_run(result: tuple, why: str) -> tuple:
        rc, fails, text = result
        return rc, fails, "treat this as NOT RUN" in text, why in text

    ONE = (1, 1, True)          # exit 1, exactly one problem, and it names what it should
    NOT_RUN = (2, [], True, True)
    NEW = "2026-02-02-topic-new.html"

    def types(**changed) -> dict:
        return {k: v for k, v in {**page_markup.PAGE_TYPES, **changed}.items() if v is not None}

    # ── the registry ──
    same = types(topic="  what CAN the system do, and what is open\tagainst each part? ")
    with mock.patch.object(page_markup, "PAGE_TYPES", same):
        case("11.1 two types with one question (case and spacing apart) fail, naming both",
             found(run({}), "features", "topic"), ONE)
    case("11.2 a REGENERABLE key with no declared question fails, naming it",
         found(run({"scripts/a-runner.py": runner(*GENERATED, "velocity")}), "velocity"), ONE)
    with mock.patch.object(page_markup, "PAGE_TYPES", types(topic=None)):
        case("11.2 a hand-written type with no declared question fails, naming it", found(run({}), "topic"), ONE)
    case("11.2 a blank question is no declaration",
         [ln.split(" declares")[0] for ln in registry_problems({"a": " ", "b": "Why?"}, ("a",), ["b"])],
         ["page type 'a'"])

    # ── the pages and the list ──
    case("11.3 an untyped page that is not in the list fails, naming it",
         found(run({X + NEW: page()}), NEW, "declares no type"), ONE)
    case("11.3 a typed new page, its fragment and a non-page file pass",
         run({X + NEW: page("topic"), X + "2026-02-02-topic-new.fragment.html": "<p>x</p>",
              X + "n.css": ""})[:2], (0, []))
    case("11.3 an untyped page in a subdirectory, its suffix in capitals, is a page too",
         found(run({X + "sub/P.HTML": page()}), "sub/P.HTML"), ONE)
    case("11.3 a page whose declaration page_type refuses fails with its reason, listed or not",
         (found(run({X + NEW: page("goals")}), NEW, "'goals' is not a hand-written page type"),
          found(run({X + OLD: page("topic", '<meta name="page-type" content="walkthrough">')}), OLD, "two page-type")),
         (ONE, ONE))
    case("11.4 a typed page added with -brief- in its name fails, naming it",
         found(run({X + "2026-02-02-brief-new.html": page("topic")}), "2026-02-02-brief-new.html", RETIRED_NAME), ONE)
    grown = {X + "late.html": page(), LEGACY_REL: listing(OLD, ARCHIVE, "late.html")}
    case("11.5 a line the list did not hold at the base fails, naming it", found(run(grown), "late.html", "only shrinks"),
         ONE)
    case("11.5 a list that shrinks, its page typed, passes",
         run({X + ARCHIVE: page("topic"), LEGACY_REL: listing(OLD)})[:2], (0, []))
    case("11.5 the base is the FORK POINT: a line the base dropped after the fork is not this branch's",
         run({}, later={X + ARCHIVE: page("topic"), LEGACY_REL: listing(OLD)})[:2], (0, []))
    no_list = {k: v for k, v in BASE.items() if k != LEGACY_REL}
    case("11.5 no list at the base: the pages untyped there, less those typed or deleted since, pass",
         (run({LEGACY_REL: listing(OLD, ARCHIVE)}, start=no_list)[:2],
          run({LEGACY_REL: listing(OLD), X + ARCHIVE: page("topic")}, start=no_list)[:2],
          run({LEGACY_REL: listing(ARCHIVE), X + OLD: None}, start=no_list)[:2]), ((0, []),) * 3)
    case("11.5 no list at the base: a page that was not untyped there may not be listed",
         found(run(grown, start=no_list), "late.html", "only shrinks"), ONE)
    case("11.6 a line whose page is gone fails, naming the line", found(run({X + OLD: None}), OLD, "no tracked page"), ONE)
    case("11.7 a listed page that declares a type fails: remove the line",
         found(run({X + OLD: page("walkthrough")}), OLD, "remove the line"), ONE)
    case("11.8 a missing list fails, exit 1, naming it", found(run({LEGACY_REL: None}), LEGACY_REL, "missing"), ONE)

    # ── CANNOT RUN ──
    case("11.9 a base that names no commit is CANNOT RUN", not_run(run({}, base="origin/absent"), "origin/absent"), NOT_RUN)
    case("11.9 an EMPTY base is CANNOT RUN, never read as no base", not_run(run({}, base=""), "names no commit"), NOT_RUN)
    with world({X + "notes.md": "w\n"}, later={X + "notes.md": "b\n"}) as deep, tempfile.TemporaryDirectory() as td:
        git(pathlib.Path(td), "clone", "-q", "--depth", "1", "--no-single-branch", "-b", "work", deep.as_uri(), "c")
        case("11.9 a shallow clone that holds no merge base is CANNOT RUN",
             not_run(gate(pathlib.Path(td) / "c", "--base", "origin/base"), "merge-base"), NOT_RUN)
    case("11.10 a registered runner with no REGENERABLE is CANNOT RUN",
         not_run(run({"scripts/a-runner.py": runner(*GENERATED, table="OTHER")}), "REGENERABLE"), NOT_RUN)
    case("11.10 an absent registration is CANNOT RUN", not_run(run({REG: None}), REG), NOT_RUN)
    case("11.10 a malformed registration is CANNOT RUN", not_run(run({REG: "{"}), "cannot be read as JSON"), NOT_RUN)
    case("a page that is not UTF-8 is CANNOT RUN, naming it", not_run(run({X + NEW: b"<p>\xff"}), NEW), NOT_RUN)
    case("a list that is not UTF-8 is CANNOT RUN, naming it", not_run(run({LEGACY_REL: b"\xff\n"}), LEGACY_REL), NOT_RUN)
    case("a HEAD that tracks no page is CANNOT RUN, not a clean gate",
         not_run(run({**{k: None for k in BASE if k.startswith(X)}, LEGACY_REL: ""}), "tracks no page"), NOT_RUN)
    with tempfile.TemporaryDirectory() as td:
        bare = pathlib.Path(td)
        for path in (REG, "scripts/a-runner.py"):
            (bare / path).parent.mkdir(exist_ok=True)
            (bare / path).write_text(BASE[path], encoding="utf-8")
        case("a directory git cannot read is CANNOT RUN, though its registration reads",
             (generated_types(bare), not_run(gate(bare), "git ls-tree")), (list(GENERATED), NOT_RUN))
    with mock.patch.object(page_markup, "page_type", side_effect=RuntimeError("boom")):
        case("anything else that raises is CANNOT RUN, not the exit code of a finding",
             not_run(run({}), "RuntimeError: boom"), NOT_RUN)

    # ── the real shape ──
    rc, fails, text = run({})
    case("11.11 the real repository's shape passes, a page typed after it was named -brief- included",
         (rc, fails, "NOT CHECKED" in text), (0, [], False))
    rc, fails, text = run(grown, base=None)
    case("without --base the SINCE rules are NOT CHECKED, and the last line says so",
         (rc, fails, "NOT CHECKED" in text.splitlines()[-1], LEGACY_REL in text.splitlines()[-1]), (0, [], True, True))
    ours = generated_types(ROOT)
    case("11.11 this checkout's own registry and registered runner pass, and are the four generated types",
         (registry_problems(page_markup.PAGE_TYPES, page_markup.HAND_TYPES, ours), sorted(ours)),
         ([], sorted(GENERATED)))

    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
