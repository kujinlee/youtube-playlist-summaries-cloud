#!/usr/bin/env python3
"""Does the Post-Plan Gate's marker name only plans RECORDED as converged in their present bytes? (backlog #954)

    python3 scripts/check-plan-gate-marker.py --marker .claude/plan-gate-pending --root .
    python3 scripts/check-plan-gate-marker.py --self-test  # 129 cases

`.claude/hooks/check-plan-gate.sh` adds every plan that is written to `.claude/plan-gate-pending`, and
`.claude/hooks/block-implementation-before-plan-gate.sh` refuses an implementation dispatch while that file exists,
unless this script answers FINISHED. THE HARMFUL ERROR is a dispatch let through while a plan is unreviewed, so whatever
cannot be read refuses. That hook does the same with a call that it cannot read (backlog #1049).

THE RECORD. The coordinator round that converges a plan says so in its header, at column 0, about one exact text:

    converged_plan: docs/superpowers/plans/<file>.md <the id `git hash-object <file>` prints>

Nothing else is read: no title, no verdict line, no prose. THE RULE. A plan is finished when a coordinator round on
origin/master records it, and
  (a) the recorded id is the plan's id on origin/master and of the file on disk;
  (b) that round's header reads, and `check-review-decision.round_blocker` finds nothing open in it;
  (c) no other coordinator round of the same subject on origin/master is as new or newer, or cannot be placed. A file
      that is not named as a round, and whose header names the subject, is one that cannot be placed.
Of several records in one subject the newest counts. When several subjects record the plan, (b) and (c) hold for each.
A record that is malformed, repeated, or in a round whose header does not read counts for nothing. It refuses a
recorded plan whose file name is in its line, in any folder. The one exception is a line that holds exactly one path, a
comment included, when that path is, byte for byte, another plan on origin/master and git lists it there as a regular
file: a link or a submodule excuses none. It is shown for any plan without a record.

⚠ NOT RETROACTIVE. A plan that converged before this rule has no record, so it is not finished. A note written into a
plan later gives it another id, so it is unfinished until a coordinator round records the new one. A plan that went ahead
at round 3 with filed findings, or whose file is gone from where it was written, stays unfinished. The way out of all of
these is a check by hand; the hook's refusal text says which line to delete then, and when the file itself may go.

THE MARKER. A line that is not empty, `plan: `, `armed: ` or `clears when: ` refuses. So does a plan path with a control
character or a line or paragraph separator; the writing hook puts `unreadable plan path` in place of such a path. No
wrong pass depends on `plan_rel` refusing the bare folder, a path that climbs or such a character: no such path is a plan
on origin/master. Those clauses are there to give the reader the true reason.

EXIT CODES: 0 = every plan is finished, and the last line starts with FINISHED · 1 = one is not, or it could not be
determined · 2 = usage. The hook wants 0 AND that line, so a crash refuses.

⚠ BOUNDS. origin/master is this clone's last fetch. A review half newer than the round is not looked at: it reviews the
same bytes, and the record is about bytes that did converge. A redesign under another subject is not looked at either. A
symlink in the plan's place on disk refuses; the file's mode is not compared. The disk file is hashed without git's
filters. The first yaml block of a round is its header, as `check-review-decision.py` reads it. It is read line by line
and not as YAML, so a second record in another YAML spelling (an escape in the key, `? key`, braces) is not seen, and a
record line inside a quoted value of several lines counts. Rounds are read in docs/reviews/coordinator/ and below it, and
nowhere else. A file there that is not named as a round is not seen when its header gives the subject in a form that
`check-review-decision.declared_subject` does not read, for example: a key that is quoted, indented, in capitals or
followed by a blank, a subject in other letter case, CRLF line ends, a fence other than ```yaml, a second yaml block, or a
byte that is not UTF-8. One file there whose own name is not UTF-8 stops every plan, whatever its subject, until
origin/master holds it under another name. The round NUMBER stands in for the count of bug hunts in `round_blocker`. A coordinator who records
an unreviewed plan is believed. The time limit is one for each git call, so a run over several plans can add them up, and
what the harness does when its own limit on the hook expires is not controlled here.

FAILS IF: a dispatch is allowed for a plan that no round records in its present bytes; or a marker refuses although
every plan it names is recorded as converged in its present bytes.
"""
from __future__ import annotations

import importlib.util
import os
import re
import shlex
import stat
import subprocess
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

PLANS = "docs/superpowers/plans/"
ROUNDS = "docs/reviews/coordinator/"
MASTER = "refs/remotes/origin/master"
GIT_SECONDS = 10
RECORD = re.compile(rf"converged_plan: ({PLANS}.+\.md) ([0-9a-f]{{40}}|[0-9a-f]{{64}})")
# A header line that means to be a record, whatever is wrong with it. A summary that mentions the key is not one.
RECORD_LIKE = re.compile(r"""[\s"'-]*converged_plan""")
# A word that may be a path: it holds a slash of either kind, or `.md` in any case of letters.
PATH_LIKE = re.compile(r"/|\\|\.md", re.IGNORECASE)

_spec = importlib.util.spec_from_file_location("check_review_decision",
                                               Path(__file__).resolve().parent / "check-review-decision.py")
_crd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_crd)


class Unknown(Exception):
    """Evidence that could not be read. Always a refusal."""


# ── the rule: pure ─────────────────────────────────────────────────────────────────────────────────────────────

def read_marker(text: str) -> "tuple[list[str], list[str]]":
    """PURE. `(plan paths, each once; lines of no known shape)`."""
    lines = text.split("\n")
    return (list(dict.fromkeys(l[len("plan: "):] for l in lines if l.startswith("plan: "))),
            [l for l in lines if l and not l.startswith(("plan: ", "armed: ", "clears when: "))])


def plan_rel(path: str) -> "str | None":
    """PURE. `docs/superpowers/plans/<file>` for an absolute, printable path inside a checkout, else None."""
    _, sep, rest = path.rpartition("/" + PLANS)
    if not sep or not path.startswith("/") or not rest or ".." in path.split("/"):
        return None
    return None if any(unicodedata.category(c) in ("Cc", "Zl", "Zp") for c in path) else PLANS + rest


@dataclass(frozen=True)
class Round:
    """One coordinator file. `why` says what stops it from being read; a record in such a file is not in `plan`."""
    name: str
    subjects: tuple = ()          # whose round it is, or could be
    number: "int | None" = None   # None: undecided
    why: str = ""
    said: tuple = ()              # the header lines that mean to be a record
    head: "dict | None" = None
    plan: str = ""
    blob: str = ""


def read_head(text: str) -> dict:
    """PURE. `parse_header`, for a header read WHOLE. RAISES ValueError on the shapes that reader passes over."""
    raw, body = _crd.parse_round(text), _crd.header_body(text)
    keys = [_crd._norm_key(m["k"]) for m in map(_crd.KEY0.match, body.split("\n")) if m]
    if not body.endswith("\n"):
        raise ValueError("a ``` inside a line cuts its header short")
    if text.partition(f"```yaml\n{body}```")[2].split("\n", 1)[0].strip(" \t"):
        raise ValueError("there is more on the line after its closing ```")
    if len(keys) != len(set(keys)):
        raise ValueError("its header has one key twice")
    none = raw["findings_inline"] == "[]" and raw["findings_rest"] == 0
    listed = raw["findings_dashes"] == len(raw["findings"]) > 0
    if raw["findings_dup_fields"] or not (none or listed):
        raise ValueError("its findings are not `[]` or a list that reads whole")
    return _crd.parse_header(text)


def read_round(name: str, text: "str | None") -> Round:
    """PURE. A coordinator file (`text` None: not UTF-8), placed by `round_owner` and read by `read_head`."""
    base, subjects, number = name.rsplit("/", 1)[-1], (), None
    try:
        said = tuple(l for l in _crd.header_body(text or "").split("\n") if RECORD_LIKE.match(l))
    except ValueError:
        said = ()
    try:
        owner = _crd.round_owner(base, text)
        if owner is not None:
            subjects = owner[:1]
            named = int(re.match(re.escape(owner[0]) + r"-r(\d+)", base)[1])
            if owner[1] is not None:
                number = max(named, owner[1])
            elif base == f"{owner[0]}-r{named}-coordinator.md":
                number = named
        else:
            subjects = tuple(filter(None, [_crd.declared_subject(text or "")]))
            raise ValueError("it is not named <subject>-rN-coordinator.md")
        head = read_head(text)
        found = [RECORD.fullmatch(l) for l in said]
        if None in found:  # two good ones are one key twice, which `read_head` refused
            raise ValueError("it needs one line `converged_plan: <plan file> <id>` and nothing else on it: "
                             + " / ".join(said))
        return Round(name, subjects, number, "", said, head, *(found[0].groups() if found else ()))
    except _crd.RoundRefusal as exc:
        return Round(name, exc.candidates, None, str(exc), said)
    except ValueError as exc:
        return Round(name, subjects, number, str(exc), said)


def names_another(line: str, rel: str, files: "set[str]") -> bool:
    """PURE. Whether a bad record line holds one path only, and that is one of `files` (`on_master`) other than `rel`. A path
    with the plans folder in it twice does not count, because `plan_rel` reads it as a plan of the outer folder."""
    paths = [word for word in line.split() if PATH_LIKE.search(word)]
    return len(paths) == 1 and paths[0] in files and paths[0] != rel and paths[0].count(PLANS) == 1


def lacks(rel: str, disk: str, ids: "dict[str, str]", files: "set[str]", rounds: "list[Round]") -> "list[str]":
    """PURE. THE RULE: every reason this plan is not finished. `disk`: its id there; the rest: what `on_master` read."""
    master = ids.get(rel)
    out, mine = [], sorted((r for r in rounds if r.plan == rel), key=lambda r: r.number)
    if master is None:
        out.append("it is not on origin/master")
    elif disk != master:
        out.append("the file on disk is not the one on origin/master")
    if not mine:
        out.append("no coordinator round on origin/master records it as converged")
    out += [f"{ROUNDS}{r.name} has a converged_plan line that does not count: {r.why}" for r in rounds
            if r.why and r.said and (not mine or any(Path(rel).name in l and not names_another(l, rel, files) for l in r.said))]
    newest = {r.subjects[0]: r for r in mine}
    if mine and master is not None and master not in [r.blob for r in newest.values()]:
        out.append(f"it changed after it was recorded: its id is {master}, and "
                   + ", ".join(f"{r.name} records {r.blob}" for r in newest.values()))
    for subject, r in newest.items():
        still_open = _crd.round_blocker(r.head, r.number, r.number)
        if still_open:
            out.append(f"{r.name} records it and leaves work open: {still_open}")
        out += [f"{o.name} cannot be placed beside the record in {r.name}: {o.why}" if o.number is None else
                f"{o.name} is as new as the record in {r.name}, or newer" for o in rounds
                if o is not r and subject in o.subjects and (o.number is None or o.number >= r.number)]
    return out


# ── the reads: git and disk ────────────────────────────────────────────────────────────────────────────────────

def git(root: Path, *args: str, stdin: bytes = b"") -> bytes:
    """What git printed. RAISES Unknown rather than answering when git did not."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | {"GIT_NO_REPLACE_OBJECTS": "1"}
    try:
        p = subprocess.run(["git", "-C", str(root), *args], input=stdin, capture_output=True, env=env, timeout=GIT_SECONDS)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Unknown(f"git {args[0]} did not run ({type(exc).__name__})") from exc
    if p.returncode:
        raise Unknown(f"git {args[0]} failed with {p.returncode}: {p.stderr.decode('utf-8', 'replace').strip()[:160]}")
    return p.stdout


def on_master(root: Path) -> "tuple[dict[str, str], set[str], list[Round]]":
    """`({plan: its id}, the plans that are regular files, every coordinator round)` on origin/master."""
    # The ref by its exact name: given a name, git would go on to a local branch or tag that is called the same.
    commit = git(root, "show-ref", "--verify", "--hash", MASTER).decode().strip()
    entries = [e.split("\t", 1) for e in git(root, "ls-tree", "-r", "-z", commit, "--", PLANS, ROUNDS)
               .decode("utf-8", "surrogateescape").split("\0") if e]
    ids = {path: meta.split()[2] for meta, path in entries}
    names = [p for p in ids if p.startswith(ROUNDS)]
    for p in names:
        if re.search("[\udc80-\udcff]", p):
            raise Unknown(f"a file name is not UTF-8: {p!r}")
    data, at, rounds = git(root, "cat-file", "--batch", stdin="".join(f"{ids[p]}\n" for p in names).encode()), 0, []
    for p in names:
        end = data.index(b"\n", at)
        found = data[at:end].decode("utf-8", "replace")
        if not re.fullmatch(r"[0-9a-f]+ blob \d+", found):
            raise Unknown(f"git has no file content for {p}: {found}")
        size = int(found.split()[2])
        raw, at = data[end + 1:end + 1 + size], end + size + 2
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = None
        rounds.append(read_round(p[len(ROUNDS):], text))
    plans = {path: meta.split() for meta, path in entries if path.startswith(PLANS)}
    return {p: m[2] for p, m in plans.items()}, {p for p, m in plans.items() if m[0] in ("100644", "100755")}, rounds


def disk_id(root: Path, path: str) -> str:
    """The id git gives the bytes on disk, with no filter, in the hash format of the repository at `root`."""
    try:
        regular = stat.S_ISREG(os.lstat(path).st_mode)
    except OSError as exc:
        raise Unknown(f"the file on disk cannot be read ({type(exc).__name__})") from exc
    if not regular:
        raise Unknown("what is on disk in its place is not a regular file")
    return git(root, "hash-object", "--no-filters", "--", path).decode().strip()


def report(marker: Path, root: Path) -> "tuple[int, str]":
    """`(exit code, text)` for a marker file."""
    try:
        plans, strange = read_marker(marker.read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        return 1, f"NOT FINISHED: the marker cannot be read ({type(exc).__name__})"
    out = [f"NOT FINISHED: the marker has a line this check does not know: {l!r}" for l in strange]
    if not plans:
        out.append('NOT FINISHED: the marker names no plan (no "plan: " line)')
    try:
        ids, files, rounds = on_master(root)
    except Unknown as exc:
        return 1, "\n".join(out + [f"NOT FINISHED: could not determine: {exc}"])
    for path in plans:
        rel = plan_rel(path)
        try:
            why = lacks(rel, disk_id(root, path), ids, files, rounds) if rel else [
                f"it is not a printable, absolute path to a file under {PLANS}"]
        except Unknown as exc:
            why = [f"could not determine: {exc}"]
        if why:
            out += [f"NOT FINISHED: {path!r}"] + [f"  - {w}" for w in why]
    if out:
        return 1, "\n".join(out)
    return 0, f"FINISHED: all {len(plans)} plan(s) recorded as converged in their present bytes"


# ── the cases ──────────────────────────────────────────────────────────────────────────────────────────────────

_ARM, _BLOCK = "check-plan-gate.sh", "block-implementation-before-plan-gate.sh"
# The clauses of the two hooks. The mutation harness edits this script alone, so an entry turns one row's False to True,
# and the fixture then runs the real hook with that clause weakened. A clause not found exactly once raises.
_HOOK_CLAUSES = [
    (_ARM, 'if "docs/superpowers/plans/" in path:', "if path:", False),
    (_ARM, 'in path:', 'in path and "draft" not in path:', False),
    (_ARM, '"Cc", ', "", False),
    (_ARM, '"Cs", ', "", False),
    (_ARM, '"Zl", ', "", False),
    (_ARM, ', "Zp"', "", False),
    (_ARM, "grep -qxF --", "grep -qF --", False),
    (_ARM, "grep -qxF -- ", "grep -qx -- ", False),
    (_ARM, 'grep -qxF -- "$LINE" "$SENTINEL"', "false", False),
    (_ARM, '      "" \\\n', "", False),
    (_ARM, '>> "$SENTINEL"', '> "$SENTINEL"', False),
    (_BLOCK, '[[ -f "$SENTINEL" ]] || exit 0', "", False),
    (_BLOCK, 'if tool == "Skill" and', "if False and", False),
    (_BLOCK, '("subagent-driven-development", "executing-plans")', '("executing-plans",)', False),
    (_BLOCK, 'if tool == "Agent":', "if True:", False),
    (_BLOCK, 'if "review" in blob else', "if False else", False),
    (_BLOCK, "$RC -eq 0 && ", "", False),
    (_BLOCK, "\"${FOUND##*$'\\n'}\" == \"FINISHED: \"*", '"$FOUND" == *"FINISHED: "*', False),
    (_BLOCK, '\n$(cat "$SENTINEL")\n', "\n", False),
    (_BLOCK, 'no line is left in it but empty, "armed: " and "clears when: " ones', 'it has no "plan: " line left', False),
    (_BLOCK, "a line that this check does not know may stand for any plan", "", False),
    (_BLOCK, "Find those files, check them by hand", "", False),
    (_BLOCK, "proceeded at round 3 with filed findings", "", False),
    (_BLOCK, "was deleted or renamed", "", False),
    (_BLOCK, "worktree was removed", "", False),
    (_BLOCK, "${FOUND:-nothing: the check printed no answer}", "", False),
    (_BLOCK, "    exit 2\n", "    exit 0\n", False),
    (_BLOCK, "    d = None\n", "    d = {}\n", False),
    (_BLOCK, "if isinstance(d, dict) else None", "if isinstance(d, dict) else {}", False),
    (_BLOCK, "if not isinstance(ti, dict):", "if ti is None:", False),
    (_BLOCK, 'd.get("tool_input", {})', 'd.get("tool_input")', False),
    (_BLOCK, '|| VERDICT=""', '|| VERDICT="ALLOW"', False),
    (_BLOCK, ' || VERDICT=""', "", False),
    (_BLOCK, "\n  *)\n", "\n  *) exit 0 ;;\n  NEVER)\n", False),
    (_BLOCK, "BLOCK:skill|BLOCK:agent)", "BLOCK:*)", False),
    (_BLOCK, "  exit 2\n}", "  exit 0\n}", False),
    (_BLOCK, " 2>/dev/null) ||", ") ||", False),
]
# What the blocking hook says when it cannot tell what it was asked: what it knows, then a reason and what to do.
ARMED = "BLOCKED: the plan gate is armed (its marker is there), and this call could not be judged: "
UNREADABLE = ("its input could not be read as a JSON object, or its tool_input is not an object",
              "make the input a JSON object in text that python3 can read, with a tool_input that is an object")
NO_ANSWER = ("python3, which reads the call for the hook, is missing, failed or gave an unknown answer",
             "make python3 on the PATH run again")
_REL, _OTHER = PLANS + "2026-01-02-demo.md", PLANS + "2026-01-03-other.md"
_PLAN = "# Demo plan\n\nReviewed in `docs/reviews/coordinator/demo-plan-r1-coordinator.md`.\n"
_EDITED = _PLAN + "\n## Task 9, unreviewed\n"


def _id(body: str) -> str:
    import hashlib
    raw = body.encode()
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


def _rec(body: str = _PLAN, rel: str = _REL) -> str:
    return f"converged_plan: {rel} {_id(body)}\n"


def _round(n: int, record: str = "", title: str = "folded", subject: str = "demo-plan", findings: str = "[]",
           nontrivial: str = "false", after: str = "") -> str:
    return (f"# Round {n} — {title}\n\n```yaml\nround: {n}\nfixes_nontrivial: {nontrivial}\nsubject: {subject}\n"
            f"findings: {findings}\n{record}```\n\nThe plan is `{Path(_REL).name}`.\n{after}")


def _finding(severity: str = "High", more: str = "") -> str:
    return (f"{{id: F1, severity: {severity}, aim: instrument, fix_induced: false, component: c, "
            f"disposition: filed{more}}}")


def _coord(n: int, subject: str = "demo-plan") -> str:
    return f"{ROUNDS}{subject}-r{n}-coordinator.md"


class _World:
    """A repository holding the two hooks, and this script by link. `at` sets what origin/master and the disk hold: a text,
    or a function that puts something else at the path it is given."""

    def __init__(self, root: Path, *init: str):
        self.root, self.marker = root, root / ".claude" / "plan-gate-pending"
        (root / ".claude" / "hooks").mkdir(parents=True)
        self.git("init", "-q", *init)
        for hook in (_ARM, _BLOCK):
            text = real = (Path(__file__).resolve().parent.parent / ".claude" / "hooks" / hook).read_text(encoding="utf-8")
            for where, clause, weak, broken in _HOOK_CLAUSES:
                if where == hook and real.count(clause) != 1:
                    raise RuntimeError(f"{hook} holds {real.count(clause)} of the clause {clause!r}")
                text = text.replace(clause, weak) if where == hook and broken else text
            (root / ".claude" / "hooks" / hook).write_text(text, encoding="utf-8")
        (root / "scripts").mkdir()
        self.link = root / "scripts" / Path(__file__).name
        self.link.symlink_to(Path(__file__).resolve())

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.root), "-c", "user.name=f", "-c", "user.email=f@example.invalid",
                               *args], check=True, capture_output=True, text=True).stdout.strip()

    def at(self, files: dict, merged: bool = True) -> "_World":
        import shutil
        shutil.rmtree(self.root / "docs", ignore_errors=True)
        for rel, body in files.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            if callable(body):
                body(self.root / rel)
            else:
                (self.root / rel).write_bytes(body.encode("utf-8", "surrogateescape"))
        self.git("add", "-A", "docs")
        self.git("commit", "-q", "--allow-empty", "-m", "c")
        if merged:
            self.git("update-ref", MASTER, "HEAD")
        return self

    def hook(self, name: str, tool: str, **tool_input) -> "tuple[int, str]":
        import json
        return self.send(name, json.dumps({"tool_name": tool, "tool_input": tool_input}))

    def send(self, name: str, text: str, path: "str | None" = None) -> "tuple[int, str]":
        """The real hook given `text` as its whole input, with `path` as its PATH when one is given."""
        import shutil
        p = subprocess.run([shutil.which("bash"), str(self.root / ".claude" / "hooks" / name)], capture_output=True,
                           text=True, errors="surrogateescape", input=text, env={**os.environ, **({"PATH": path} if path else {})})
        return p.returncode, p.stderr

    def arm(self, *rels: str) -> str:
        """The marker after a new one was armed by the real hook with each file in turn."""
        self.marker.unlink(missing_ok=True)
        for r in rels:
            self.hook(_ARM, "Write", file_path=str(self.root / r))
        return self.marker.read_bytes().decode("utf-8", "replace") if self.marker.exists() else ""

    def dispatch(self, *rels: str, prompt: str = "build task 1") -> "tuple[int, str]":
        self.arm(*rels)
        return self.hook(_BLOCK, "Agent", prompt=prompt)


def _self_test() -> int:
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import contextlib
    import io
    import shutil
    import tempfile
    from unittest import mock
    ran = failures = 0

    def check(name: str, thunk, want: object = True) -> None:
        nonlocal ran, failures
        ran += 1
        try:
            got = thunk()
        except Exception as exc:  # noqa: BLE001 — the raise IS the observation
            got = f"raised {type(exc).__name__}: {exc}"
        if got != want:
            failures += 1
        print(f"[{'ok' if got == want else 'FAIL'}] {name}" + ("" if got == want else f": got {got!r} want {want!r}"))

    def says(found: "list[str]", *each: "str | tuple") -> object:
        """True when there are exactly as many reasons as `each`, matched in order; else what was found. A tuple in `each`
        holds several parts of one reason."""
        return True if len(found) == len(each) and all(
            part in f for w, f in zip(each, found) for part in ((w,) if isinstance(w, str) else w)) else found

    def why(files: dict, rel: str = _REL, disk: "str | None" = None) -> "list[str]":
        """`lacks` over files as origin/master holds them; `disk` is the plan's text on disk where it differs."""
        files = {_REL: _PLAN, **files}
        ids = {p: _id(t) for p, t in files.items() if p.startswith(PLANS)}
        return lacks(rel, _id(files.get(rel, "") if disk is None else disk), ids, set(ids),
                     [read_round(p[len(ROUNDS):], t) for p, t in files.items() if p.startswith(ROUNDS)])
    NONE, MALFORMED = "no coordinator round on origin/master records it", "line that does not count: it needs one line"
    NEWER, UNPLACED, OPEN = "is as new as the record in ", "cannot be placed beside the record in ", "leaves work open: "

    # the marker
    check("a marker names each plan once, and only on its plan lines",
          lambda: read_marker("plan: /a\narmed: x\nclears when: plan: /z\n\nplan: /b\nplan: /a\n"), (["/a", "/b"], []))
    check("a marker line of no known shape is strange, however close it is",
          lambda: read_marker("plan: /a\n  plan: /b\nplan:/c\n\ufeffplan: /d\nunreadable plan path\n")[1],
          ["  plan: /b", "plan:/c", "\ufeffplan: /d", "unreadable plan path"])
    check("a marker line ends at a newline alone",
          lambda: read_marker("plan: /a\u2028plan: /b\x0bc\rd\n"), (["/a\u2028plan: /b\x0bc\rd"], []))
    check("a plan path is read inside any checkout",
          lambda: plan_rel(f"/r/.claude/worktrees/w/{_REL}"), _REL)
    check("a plan path that is relative is refused", lambda: plan_rel(f"r/{_REL}"), None)
    check("a plan path outside the plans folder is refused", lambda: [plan_rel("/r/docs/x.md"), plan_rel(f"/r/{PLANS}")], [None, None])
    check("a plan path that climbs is refused", lambda: plan_rel(f"/r/{PLANS}../x.md"), None)
    check("a plan path with a control or separator character is refused",
          lambda: [plan_rel(f"/r/{_REL}{c}") for c in "\r\t\x85\u2028\u2029"], [None] * 5)

    # the record
    check("a recorded plan, unchanged, lacks nothing", lambda: why({_coord(1): _round(1), _coord(2): _round(2, _rec())}), [])
    check("words that say CONVERGED are no record", lambda: [why({_coord(1): _round(1, "", t, after=a)}) for t, a in (
        ("CONVERGED", ""), ("CONVERGED on the spec only", ""), ("CONVERGED — round 3 owed", ""),
        ("CONVERGED (Codex half); Claude half still owed", ""), ("CONVERGED withdrawn", ""),
        ("folded", "Verdict: CONVERGED\n"), ("CONVERGED", "Verdict: BLOCKED, do not build\n"))]
        == [[NONE + " as converged"]] * 7)
    check("a record outside the header is not read",
          lambda: [why({_coord(1): _round(1, after=a)}) == [NONE + " as converged"]
                   for a in (_rec(), f"```\n{_rec()}```\n", f"```yaml\n{_rec()}```\n")], [True] * 3)
    check("a record that names another plan is no record of this one",
          lambda: says(why({_OTHER: _PLAN, _coord(1): _round(1, _rec(rel=_OTHER))}), NONE))
    bad = {"indented": " " + _rec(), "no id": f"converged_plan: {_REL}\n", "short id": _rec()[:-2] + "\n",
           "41 digits": _rec()[:-1] + "0\n", "upper case": f"converged_plan: {_REL} {'A' * 40}\n",
           "a word more": _rec()[:-1] + " done\n", "quoted key": _rec().replace("converged_plan", '"converged_plan"'),
           "a list item": "- " + _rec(), "a path elsewhere": f"converged_plan: /r/{_REL} {'0' * 40}\n"}
    check("a malformed record is a refusal that names its file",
          lambda: {k: says(why({_coord(1): _round(1).replace("findings:", r + "findings:")}), NONE,
                           f"{_coord(1)} has a converged_plan {MALFORMED}") for k, r in bad.items()}, dict.fromkeys(bad, True))
    check("a second record in one header is a refusal that names its file",
          lambda: says(why({_coord(1): _round(1, _rec() + _rec("x", _OTHER))}), NONE, (f"{_coord(1)} has a", "one key twice")))
    check("a malformed record that names the plan refuses beside a good one",
          lambda: says(why({_coord(1): _round(1).replace("findings:", f" {_rec()}findings:"), _coord(2): _round(2, _rec())}),
                       f"{_coord(1)} has a converged_plan {MALFORMED}"))
    check("a malformed record of another plan does not touch a recorded one",
          lambda: why({_coord(1, "b"): _round(1, " " + _rec(rel=_OTHER), subject="b"), _coord(2): _round(2, _rec())}), [])
    name, below, twice = Path(_REL).name, f"{PLANS}old/{Path(_REL).name}", PLANS + _REL
    composed, apart = f"{PLANS}caf\u00e9/{name}", f"{PLANS}cafe\u0301/{name}"
    def beside_bad(value: str, rel: str = _REL) -> object:
        """`why` for `rel`, which round 2 records, beside another subject's round with this bad line: True when it refuses
        for that line alone, [] when it does not refuse, else what was found. Origin/master has six plans."""
        found = why({**dict.fromkeys((_OTHER, below, twice, f"{PLANS}my-{name}", apart), _PLAN), _coord(2): _round(2, _rec(rel=rel)),
                     _coord(1, "b"): _round(1, subject="b").replace("findings:", f"converged_plan:{value}\nfindings:")}, rel)
        return found and says(found, f"{_coord(1, 'b')} has a converged_plan {MALFORMED}")
    check("a malformed record with another plan's path does not touch a recorded one of the same name",
          lambda: [beside_bad(f" {p} x", rel) for p, rel in (
              (below, _REL), (f"{PLANS}my-{name}", _REL), (_REL, below), (apart, below))], [[]] * 4)
    itself = (_REL, f"/r/{_REL}", f"./{_REL}", f'"{_REL}"', f"<{_REL}>", f"{_REL}{'0' * 40}", name, f"plans/{name}",
              f"{PLANS}./{name}", f"{PLANS}old/../{name}", f"{PLANS}old//{name}", f"{PLANS} {name}", f"{PLANS}a {name}")
    check("a malformed record refuses the plan itself beside a good one, in each spelling of its path",
          lambda: [p for p in itself if beside_bad(f" {p} x") is not True], [])
    no_plan = [PLANS + d + name for d in ("Old/", "link/", "plans/", "superpowers/plans/", "x", "0" * 40, "0" * 40 + "/")]
    check("a malformed record with a path that is no plan on origin/master, byte for byte, refuses a plan of that file name",
          lambda: [p for p in (*no_plan, composed, f"/r/{below}", f'"{below}"') if beside_bad(f" {p} x") is not True], [])
    check("a malformed record with the plans folder twice in its path refuses a plan of that file name",
          lambda: beside_bad(f" {twice} x"))
    second = (_REL, name, name.upper(), name[:-3] + ".Md", f"{PLANS}{name[:-3]}", f"plans\\{name[:-3]}", f"x # see {name}", "x # see README.md")
    check("a malformed record with a second path in it refuses a plan whose file name it holds",
          lambda: [t for p in second for t in (f"{below} {p}", f"{p.replace('x # ', '')} {below}") if beside_bad(" " + t) is not True], [])
    check("a malformed record without the plan's file name refuses no recorded plan",
          lambda: [v for v in ("", " none", " n/a", f" {PLANS}<file>.md <id>", f" {_OTHER[:-3]} x", f" {_OTHER} {'0' * 40} # see README.md")
                   for rel in (_REL, below) if beside_bad(v, rel) != []], [])
    check("a summary that mentions the key is no record",
          lambda: why({_coord(2): _round(2, _rec() + 'note: "the converged_plan line"\n')}), [])
    check("a record in a file not named as a round does not count",
          lambda: says(why({ROUNDS + "demo-plan-r1.md": _round(1, _rec())}), NONE, "is not named"))

    # the header is read whole
    def unread(text: str, reason: str) -> object:
        return says(why({_coord(2): text}), NONE, reason)
    check("a record in a header that does not parse does not count",
          lambda: unread(_round(2, _rec()).replace("fixes_nontrivial: false\n", ""), "fixes_nontrivial"))
    check("a record in a header with one key twice does not count",
          lambda: unread(_round(2, "fixes_nontrivial: true\n" + _rec()), "one key twice"))
    check("a record in a header that a fence cuts short does not count",
          lambda: unread(_round(2, _rec() + "note: a ``` b\nfixes_nontrivial: true\n"), "cuts its header short"))
    def closed(more: str) -> str:
        """A round whose header ends at a fence with `more` after it, and goes on to say that its fixes were not trivial."""
        return _round(2, _rec()).replace("```\n\n", f"```{more}\nfixes_nontrivial: true\n```\n\n")
    check("a record in a header whose closing fence has more than blanks after it does not count",
          lambda: ([unread(closed(more), "after its closing ```") for more in (" note", "note", "`", "\u00a0")],
                   [why({_coord(2): closed(more)}) for more in ("", " ", "\t ")]), ([True] * 4, [[]] * 3))
    check("a record beside findings written on one line does not count",
          lambda: unread(_round(2, _rec(), findings=f"[{_finding()}]"), "reads whole"))
    check("a record beside lines under an empty findings list does not count",
          lambda: unread(_round(2, _rec(), findings="[]\n  High, open"), "reads whole"))
    check("a record beside a finding the header reader passes over does not count",
          lambda: unread(_round(2, _rec(), findings="\n  - " + _finding("Low") + "\n- " + _finding()).replace("s: \n", "s:\n"), "reads whole"))
    check("a record beside findings with no list at all does not count",
          lambda: unread(_round(2, _rec(), findings="").replace("findings: \n", "findings:\n"), "reads whole"))
    check("a record beside a finding with one field twice does not count",
          lambda: unread(_round(2, _rec(), findings="\n  - " + _finding(more=", disposition: fixed")).replace("s: \n", "s:\n"), "reads whole"))

    # (a) the ids
    check("a plan absent from origin/master is not finished",
          lambda: says(why({_coord(1): _round(1, _rec(rel=_OTHER))}, _OTHER, _PLAN), "is not on origin/master"))
    check("a plan edited on disk is not finished, white space included",
          lambda: [says(why({_coord(1): _round(1, _rec())}, disk=d), "the file on disk is not the one")
                   for d in (_EDITED, _PLAN + "\n", _PLAN.replace("\n", "\r\n"))], [True] * 3)
    check("a plan edited after its record is not finished",
          lambda: says(why({_REL: _EDITED, _coord(1): _round(1, _rec())}), f"its id is {_id(_EDITED)}, and"))
    check("a plan recorded again after an edit is finished",
          lambda: why({_REL: _EDITED, _coord(1): _round(1, _rec()), _coord(2): _round(2, _rec(_EDITED))}), [])
    check("a subject's older record does not stand in for its newest",
          lambda: says(why({_coord(1): _round(1, _rec()), _coord(2): _round(2, _rec(_EDITED))}), "it changed after"))

    # (b) nothing open
    check("a record in a round with work open is not finished",
          lambda: [says(why({_coord(2): t}), (OPEN, what)) for t, what in (
              (_round(2, _rec(), nontrivial="true"), "fixes were non-trivial"),
              (_round(2, _rec(), findings="\n  - " + _finding()).replace("s: \n", "s:\n"), "High is still open"))], [True, True])
    check("a High filed at round 4 is answered",
          lambda: why({_coord(4): _round(4, _rec(), findings="\n  - " + _finding()).replace("s: \n", "s:\n")}), [])

    # (c) nothing newer
    def beside(name: str, text: "str | None") -> "list[str]":
        ids = _id(_PLAN)
        return lacks(_REL, ids, {_REL: ids}, {_REL}, [read_round("demo-plan-r9-coordinator.md", _round(9, _rec())), read_round(name, text)])
    check("a newer round is not missed, by its number and not by its name's order",
          lambda: says(beside("demo-plan-r10-coordinator.md", _round(10)), NEWER))
    check("an older round costs nothing, readable or not",
          lambda: [beside("demo-plan-r8-coordinator.md", t) for t in (_round(8), "# no header")], [[], []])
    check("a second file for the record's own round number is undecided",
          lambda: says(beside("demo-plan-r9-again-coordinator.md", _round(9)), NEWER))
    check("a suffixed round counts by the number in its header",
          lambda: says(beside("demo-plan-r8-phase6-coordinator.md", _round(10)), NEWER))
    check("a suffixed round counts by the number in its name when that is higher",
          lambda: says(beside("demo-plan-r10-phase6-coordinator.md", _round(8)), NEWER))
    check("a newer round without a header is not missed", lambda: says(beside("demo-plan-r10-coordinator.md", "# no header"), NEWER))
    check("a suffixed round without a header cannot be placed",
          lambda: says(beside("demo-plan-r8-phase6-coordinator.md", "# no header"), (UNPLACED, "no ```yaml header")))
    check("a file that is not UTF-8 cannot be placed",
          lambda: says(beside("demo-plan-r10-coordinator.md", None), (UNPLACED, "UTF-8")))
    check("a name that disagrees with its header cannot be placed",
          lambda: says(beside("demo-plan-r8-coordinator.md", _round(10)), (UNPLACED, "its header says `round: 10`")))
    check("a newer round of another subject costs nothing", lambda: beside(_coord(10, "b")[len(ROUNDS):], _round(10, subject="b")), [])
    # Beside a record in round 9. Each property of the file takes each of its values beside each value of the others.
    off = [folder + name for folder in ("", "old/") for name in (
        "demo-plan-R10-coordinator.md", "demo-plan-r10.md", "demo-plan-phase6-coordinator.md", "demo-plan-r10-coordinator-more.md",
        "notes.md", "r10-demo-plan-coordinator.md")]
    def headed(subject: str) -> "list[str]":
        """A lower round number, the record's own, a higher one, and none."""
        return [_round(n, subject=subject) for n in (8, 9, 10)] + [_round(10, subject=subject).replace("round: 10\n", "")]
    check("a file not named as a round cannot be placed when its header names the subject",
          lambda: [(n, t) for n in off for t in headed("demo-plan")
                   if says(beside(n, t), (UNPLACED, "it is not named <subject>-rN")) is not True], [])
    check("a file not named as a round costs nothing when its header names another subject, or none",
          lambda: [(n, t) for n in off for t in (*headed("b"), "# no header", None) if beside(n, t)], [])
    def asked(text: "str | None", subject: str) -> "list[str]":
        """`lacks` for a record in round 9 of `subject`, beside a file whose name could be of three subjects."""
        ids = _id(_PLAN)
        return lacks(_REL, ids, {_REL: ids}, {_REL}, [read_round(f"{subject}-r9-coordinator.md", _round(9, _rec(), subject=subject)),
                                      read_round("demo-r4-plan-r5-more-r3-coordinator.md", text)])
    three = ("demo", "demo-r4-plan", "demo-r4-plan-r5-more")
    check("a round that could be of several subjects cannot be placed in any of them, and costs another nothing",
          lambda: ([(s, t) for t, reason, subjects in (("# no header", "could be a round of", three), (None, "UTF-8", three),
                                                       (_round(3, subject="copied"), "cannot mean", (*three, "copied")))
                    for s in subjects if says(asked(t, s), (UNPLACED, reason)) is not True], asked("# no header", "b")), ([], []))

    # two subjects record it
    def two(record: str, **b) -> "list[str]":
        return why({_coord(1): _round(1, _rec()), _coord(1, "b"): _round(1, record, subject="b", **b),
                    **({_coord(2, "b"): _round(2, subject="b")} if not b else {})})
    check("of two subjects that record it, one with something newer refuses", lambda: says(two(_rec()), "b-r2-coordinator.md " + NEWER))
    check("of two subjects that record it, one with work open refuses",
          lambda: says(two(_rec(), nontrivial="true"), ("b-r1-coordinator.md", OPEN, "fixes were non-trivial")))
    check("of two subjects that record it, one with an older text does not refuse", lambda: two(_rec("old"), title="x"), [])

    # the reads and the two hooks, over a real repository
    tmp = Path(tempfile.mkdtemp(prefix="plan-gate-marker-"))
    try:
        w = _World(tmp / "w")
        good = {_REL: _PLAN, _coord(1): _round(1), _coord(2): _round(2, _rec())}
        w.at({**good, _OTHER: "# Other\n"})

        def judged(text: "str | None" = None, root: Path = w.root) -> "list[str]":
            """The lines of `report` for a marker with this text; by default one that names the recorded plan."""
            w.marker.write_bytes((f"plan: {w.root / _REL}\n" if text is None else text).encode("utf-8", "surrogateescape"))
            rc, out = report(w.marker, root)
            return out.split("\n") if rc == 1 else [f"exit {rc}: {out}"]
        check("the check answers FINISHED for a recorded plan", lambda: says(judged(), "exit 0: FINISHED: all 1"))
        check("a marker that names no plan is not finished", lambda: [says(judged(t), "names no plan") for t in ("", "armed: x\n")], [True] * 2)
        check("a marker with a strange line is not finished, and the line is shown",
              lambda: says(judged(f"plan: {w.root / _REL}\n  plan: /b\n"), "'  plan: /b'"))
        check("a marker that is not UTF-8 is not finished",
              lambda: says(judged("plan: \udcff\n"), "the marker cannot be read (UnicodeDecodeError)"))
        check("a marker that is not there is not finished", lambda: report(tmp / "none", w.root),
              (1, "NOT FINISHED: the marker cannot be read (FileNotFoundError)"))
        check("a path the check cannot use is not finished", lambda: says(judged(f"plan: {_REL}\n"), "NOT FINISHED", "not a printable"))

        def in_place(make) -> "list[str]":
            """`judged` while `make` has put something else in the plan's place on disk."""
            p = w.root / _REL
            p.unlink()
            try:
                make(p)
                return judged()
            finally:
                p.unlink(missing_ok=True)
                p.write_text(_PLAN)
        (tmp / "same.md").write_text(_PLAN)
        check("a plan whose file is gone is not finished", lambda: says(in_place(lambda p: None), "NOT FINISHED", "cannot be read"))
        check("a link to the same bytes in the plan's place is not finished",
              lambda: says(in_place(lambda p: p.symlink_to(tmp / "same.md")), "NOT FINISHED", "not a regular file"))

        def filtered() -> "list[str]":
            attributes = w.root / ".git" / "info" / "attributes"
            attributes.parent.mkdir(exist_ok=True)
            attributes.write_text("*.md text eol=crlf\n")
            try:
                return in_place(lambda p: p.write_bytes(_PLAN.replace("\n", "\r\n").encode()))
            finally:
                attributes.unlink()
        check("the bytes on disk are compared, not what a git filter makes of them",
              lambda: says(filtered(), "NOT FINISHED", "the file on disk is not the one"))

        # git itself
        check("a clone without origin/master could not be determined",
              lambda: says(judged(root=_World(tmp / "empty").root), "could not determine: git show-ref failed with 128"))
        def lost(error) -> "list[str]":
            with mock.patch.object(subprocess, "run", side_effect=error):
                return judged()
        check("git that is missing could not be determined", lambda: says(lost(FileNotFoundError()), "did not run (FileNotFoundError)"))
        check("git that times out could not be determined",
              lambda: says(lost(subprocess.TimeoutExpired("git", 1)), "did not run (TimeoutExpired)"))
        def limit() -> object:
            with mock.patch.object(subprocess, "run", side_effect=OSError) as run, contextlib.suppress(Unknown):
                git(w.root, "version")
            return run.call_args.kwargs.get("timeout")
        check("each git call has a time limit", limit, GIT_SECONDS)
        check("git is given its input", lambda: git(tmp, "hash-object", "--stdin", stdin=_PLAN.encode()).decode().strip(), _id(_PLAN))
        def elsewhere() -> "list[str]":
            with mock.patch.dict(os.environ, {"GIT_DIR": str(tmp / "empty" / ".git")}):
                return judged()
        check("a caller's GIT_DIR does not choose the repository", lambda: says(elsewhere(), "exit 0: FINISHED"))

        def answer(command) -> "tuple[int, str]":
            with contextlib.redirect_stdout(io.StringIO()) as said, contextlib.redirect_stderr(said):
                return command(), said.getvalue().split(":")[0]
        check("the command exits 0 for a finished marker, 1 for another, 2 for usage", lambda: (
            judged(), answer(lambda: main(["--marker", str(w.marker), "--root", str(w.root)])),
            answer(lambda: main(["--marker", str(tmp / "none"), "--root", str(w.root)])), answer(lambda: main(["--marker", "x"])))[1:],
            ((0, "FINISHED"), (1, "NOT FINISHED"), (2, "usage")))

        def refused(result: "tuple[int, str]", *each: "str | tuple") -> object:
            """True when the dispatch was refused and `each` is what the check found, line by line; else the exit code and that."""
            found = result[1].partition("(scripts/check-plan-gate-marker.py):\n")[2].partition("\n\ndev-process.md")[0].split("\n")
            return True if result[0] == 2 and says(found, *each) is True else (result[0], found)

        # the hook that arms
        def named(*rels: str) -> "list[str]":
            return [Path(p).name for p in read_marker(w.arm(*rels))[0]]
        check("arming a second plan keeps the first", lambda: named(_OTHER, _REL), [Path(_OTHER).name, Path(_REL).name])
        kinds = ["2026-01-04-draft-plan.md", "draft.md", "2026-01-05-Upper CASE.md", "no-date.md", "old/2026-01-06-below.md",
                 "2026-01-07-\u00e4-letter.md", "2026-01-08-wip_template.v2.md", "README.md", "notes.txt", "no-extension"]
        check("a plan of each kind of name is armed, a draft included",
              lambda: [p[len(f"{w.root}/{PLANS}"):] for p in read_marker(w.arm(*(PLANS + k for k in kinds)))[0]], kinds)
        check("arming one plan twice lists it once", lambda: w.arm(_REL, _REL).count("plan: "), 1)
        check("a plan is armed beside one whose name begins with its own", lambda: len(named(_REL + ".bak.md", _REL)), 2)
        check("a plan is armed beside one its name matches as a pattern", lambda: len(named(PLANS + "aXmd", PLANS + "a.md")), 2)
        check("a file that is no plan arms nothing", lambda: w.arm("docs/x.md"), "")
        def arm_after_ragged() -> int:
            w.arm(_REL)
            w.marker.write_text("clears when: by hand")
            w.hook(_ARM, "Write", file_path=str(w.root / _REL))
            return len(read_marker(w.marker.read_text())[0])
        check("a plan is armed after a last line without a newline", arm_after_ragged, 1)
        def odd(char: str) -> object:
            """A name that begins as the finished plan's whole path, then `char`: how it is armed, and the dispatch."""
            result = w.dispatch(f"{_REL}{char}unreviewed.md")
            return refused(result, "does not know: 'unreadable plan path'", "names no plan"), read_marker(w.marker.read_bytes().decode("utf-8", "replace"))
        for what, char in (("a newline", "\n"), ("U+2028", "\u2028"), ("U+2029", "\u2029"), ("a lone surrogate", "\ud800")):
            check(f"a plan name with {what} is armed as unreadable, and refuses",
                  lambda char=char: odd(char), (True, ([], ["unreadable plan path"])))

        # the hook that blocks
        def through(files: dict, *rels: str) -> "tuple[int, str]":
            return w.at({**good, **files}).dispatch(*rels)
        check("a build dispatch goes through for a recorded plan, and the marker stays",
              lambda: (through({}, _REL)[0], w.marker.exists()), (0, True))
        check("a plan edited in the squash commit that holds its round is refused",
              lambda: refused(through({_REL: _EDITED}, _REL), "NOT FINISHED", "it changed after it was recorded"))
        stray = {_coord(1, "b"): _round(1, subject="b").replace("findings:", f"converged_plan: {below} x\nfindings:")}
        check("a dispatch beside a bad record line of a plan of the same name goes through only when origin/master has that plan",
              lambda: [through({**stray, **more}, _REL)[0] for more in ({below: _PLAN}, {})], [0, 2])
        def executable(path: Path) -> None:
            path.write_text(_PLAN)
            path.chmod(0o755)
        check("a bad record line is excused by another plan that is an executable file",
              lambda: through({**stray, below: executable}, _REL)[0], 0)
        for what, put in (("a link to the plan itself", lambda p: p.symlink_to(f"../{name}")),
                          ("a submodule", lambda p: _World(p).at({_REL: _PLAN}))):
            check(f"a bad record line is not excused by {what} in another plan's place", lambda put=put: refused(
                through({**stray, below: put}, _REL), "NOT FINISHED", f"{_coord(1, 'b')} has a converged_plan {MALFORMED}"))
        check("a newer round in a folder below is not missed",
              lambda: refused(through({f"{ROUNDS}old/demo-plan-r10-coordinator.md": "# no header\n"}, _REL),
                              "NOT FINISHED", "old/demo-plan-r10-coordinator.md " + NEWER))
        def off_pattern(name: str) -> object:
            """A dispatch beside a newer file among the rounds that names the subject in its header alone."""
            return refused(through({ROUNDS + name: _round(10)}, _REL), "NOT FINISHED", (name, UNPLACED, "it is not named"))
        check("on origin/master, a .md file not named as a round is not missed", lambda: off_pattern("notes.md"))
        check("on origin/master, a file not named as a round is not missed when its name does not end in .md",
              lambda: off_pattern("demo-plan-r10-coordinator.txt"))

        def linked(body: "str | None", *armed: str) -> "tuple[int, str]":
            """A dispatch while a linked worktree holds the plan as `body` (None: the worktree was removed) and the main
            checkout holds the recorded bytes. `armed` says whose copy is armed, in order."""
            tree = w.at(good).root / ".claude" / "worktrees" / "t"
            w.git("worktree", "add", "-q", "--detach", str(tree), "HEAD")
            try:
                if body is None:
                    w.git("worktree", "remove", str(tree))
                else:
                    (tree / _REL).write_text(body)
                return w.dispatch(*({"tree": str(tree / _REL), "main": _REL}[a] for a in armed))
            finally:
                if tree.exists():
                    w.git("worktree", "remove", "--force", str(tree))
        in_tree = "NOT FINISHED", f"/.claude/worktrees/t/{_REL}"
        check("a plan in a linked worktree is judged by the bytes there, not by the main checkout's copy", lambda: (
            linked(_PLAN, "tree")[0], refused(linked(_EDITED, "tree"), in_tree, "the file on disk is not the one")), (0, True))
        check("of two copies of one plan, an edited one in a linked worktree refuses, in either order",
              lambda: [refused(linked(_EDITED, *armed), in_tree, "the file on disk is not the one")
                       for armed in (("tree", "main"), ("main", "tree"))], [True] * 2)
        check("a plan whose linked worktree was removed is refused",
              lambda: refused(linked(None, "tree"), in_tree, "the file on disk cannot be read"))
        check("a record that is committed and not on origin/master is not read",
              lambda: refused(w.at({_REL: _PLAN}).at(good, merged=False).dispatch(_REL), "NOT FINISHED", NONE))
        sibling = {_OTHER: f"Same shape as {_coord(2)}, see {_coord(1, 'demo-spec')}\n",
                   _coord(3): _round(3, _rec(), "CONVERGED", after=f"The sibling {Path(_OTHER).name} is not reviewed.\n"),
                   _coord(1, "demo-spec"): _round(1, title="CONVERGED", subject="demo-spec", after=f"{_OTHER}\n")}
        check("a plan is refused on a sibling's or a spec's converged review",
              lambda: refused(through(sibling, _OTHER), "NOT FINISHED", NONE))
        check("of two plans, one unfinished refuses, in either order",
              lambda: [refused(through({_OTHER: "x\n"}, *rels), ("NOT FINISHED", _OTHER), NONE)
                       for rels in ((_REL, _OTHER), (_OTHER, _REL))], [True, True])
        def refusal() -> "list[bool]":
            rc, text = through({_OTHER: "x\n"}, _OTHER)
            return [rc == 2 and t in text for t in (f"\nplan: {w.root / _OTHER}\n", NONE, "converged_plan: docs/", "git hash-object")]
        check("the refusal shows the marker, what is missing and how to record it", refusal, [True] * 4)
        def tells(*each: str) -> "list[bool]":
            rc, text = w.dispatch(_OTHER)
            return [rc == 2 and t in " ".join(text.split()) for t in each]
        check("the refusal keeps the marker while a line of any other kind is in it, and says how to resolve one", lambda: tells(
            'Delete the file itself only when no line is left in it but empty, "armed: " and "clears when: " ones.',
            "a line that this check does not know may stand for any plan. Find those files, check them by hand, then delete that line"),
            [True] * 2)
        check("the refusal names the plans that only a check by hand clears", lambda: tells(
            "proceeded at round 3 with filed findings", "was deleted or renamed", "worktree was removed",
            'by hand, then delete ITS "plan: " line'), [True] * 4)
        check("a review agent goes through for an unfinished plan", lambda: w.dispatch(_OTHER, prompt="Review the plan")[0], 0)
        check("an execution skill is refused for an unfinished plan",
              lambda: [refused((w.arm(_OTHER), w.hook(_BLOCK, "Skill", skill=f"superpowers:{s}", args="review"))[1],
                               "NOT FINISHED", NONE) for s in ("executing-plans", "subagent-driven-development")], [True] * 2)
        check("another tool goes through for an unfinished plan",
              lambda: (w.arm(_OTHER), w.hook(_BLOCK, "Skill", skill="tdd")[0])[1], 0)

        # the hook that blocks, when it cannot tell what it was asked
        SECRET = "zq-words-of-the-call"
        not_json = ("", SECRET, '{"tool_name": "Skill", "tool_input": {"skill": "' + SECRET,
                    '\ufeff{"tool_name": "Skill", "said": "' + SECRET + '"}', "\udcff{}")   # a byte order mark; the byte 0xff
        not_objects = ("null", f'["{SECRET}"]', f'"review {SECRET}"')
        odd_input = ("null", "[]", f'"review {SECRET}"', f'["review {SECRET}"]')
        calls = tuple(f'{{"tool_name": "{t}", "tool_input": {i}}}' for t in ("Agent", "Skill") for i in odd_input)

        def blind(text: str, path: "str | None" = None, armed: str = _OTHER) -> "tuple[int, list[str]]":
            """The exit code for `text` while `armed` waits, and the lines that were said."""
            w.arm(armed)
            rc, said = w.send(_BLOCK, text, path)
            return rc, said.strip().split("\n")

        def cannot_tell(result: "tuple[int, list[str]]", why: "tuple[str, str]") -> object:
            """True for a refusal in two lines, the first with ARMED and the reason, the second with what to do,
            that holds no word of the call and does not send the reader to the marker; else the result."""
            rc, lines = result
            text = "\n".join(lines)
            return True if (rc == 2 and len(lines) == 2 and ARMED + why[0] in lines[0] and why[1] in lines[1]
                            and "send the call again" in lines[1]
                            and SECRET not in text and "plan-gate-pending" not in text and "delete" not in text.lower()) else result
        check("input that is not JSON is refused, with the reason and what to do",
              lambda: [cannot_tell(blind(t), UNREADABLE) for t in not_json], [True] * 5)
        check("input that is JSON and not an object is refused the same way",
              lambda: [cannot_tell(blind(t), UNREADABLE) for t in not_objects], [True] * 3)
        check("a tool_input that is not an object is refused the same way, whatever words it holds",
              lambda: [cannot_tell(blind(t), UNREADABLE) for t in calls], [True] * 8)
        check("a call without a tool_input is judged as one that says nothing",
              lambda: (refused((w.arm(_OTHER), w.send(_BLOCK, '{"tool_name": "Agent"}'))[1], "NOT FINISHED", NONE),
                       blind('{"tool_name": "Skill"}')[0]), (True, 0))

        def with_python(body: "str | None", text: str, armed: str = _OTHER) -> "tuple[int, list[str]]":
            """`blind` with a PATH that holds the tools the hook needs, and `body` as its python3, or none."""
            tools = tmp / "tools"
            tools.mkdir()
            try:
                for tool in ("cat", "dirname", "git"):
                    (tools / tool).symlink_to(shutil.which(tool))
                if body is not None:
                    (tools / "python3").write_text(f"#!{shutil.which('bash')}\n{body}\n")
                    (tools / "python3").chmod(0o755)
                return blind(text, str(tools), armed)
            finally:
                shutil.rmtree(tools)
        reviewer = '{"tool_name": "Agent", "tool_input": {"prompt": "Review the plan"}}'
        real = f'exec {shlex.quote(sys.executable)} "$@"'
        check("the stand-in tools are enough for the hook when its python3 works",
              lambda: with_python(real, reviewer)[0], 0)
        check("a python3 that is missing is refused, with the reason and what to do",
              lambda: cannot_tell(with_python(None, reviewer), NO_ANSWER))
        check("a python3 that fails is refused, whatever it printed first",
              lambda: [cannot_tell(with_python(b, reviewer), NO_ANSWER) 
                       for b in ("exit 1", "echo ALLOW; exit 3", f"echo {SECRET} >&2; exit 1")], [True] * 3)
        check("an answer of python3 that the hook does not know is refused, and is not repeated",
              lambda: [cannot_tell(with_python(b, reviewer, _REL), NO_ANSWER)
                       for b in (":", f"echo {SECRET}", "echo ALLOW; echo ALLOW", "echo BLOCK:other")], [True] * 4)

        def unarmed(text: str) -> "tuple[int, str]":
            w.marker.unlink(missing_ok=True)
            return w.send(_BLOCK, text)
        check("without a marker, input that cannot be read goes through and nothing is said",
              lambda: [unarmed(t) for t in (*not_json, *not_objects, *calls)], [(0, "")] * 16)
        check("without a marker a dispatch goes through", lambda: (w.dispatch()[0], w.marker.exists()), (0, False))

        def instead(body: "str | None") -> "tuple[int, str]":
            """A dispatch for the recorded plan while the check is another program."""
            w.link.unlink()
            if body is not None:
                w.link.write_text(body)
            try:
                return w.at(good).dispatch(_REL)
            finally:
                w.link.unlink(missing_ok=True)
                w.link.symlink_to(Path(__file__).resolve())
        check("a check that is missing or crashes refuses", lambda: [(rc, reason in text) for (rc, text), reason in (
            (instead(None), "can't open file"), (instead("raise OSError"), "Traceback"))], [(2, True)] * 2)
        check("a check that prints nothing refuses and says so", lambda: refused(instead(""), "the check printed no answer"))
        check("FINISHED with another exit code refuses",
              lambda: refused(instead("print('FINISHED: x'); raise SystemExit(1)"), "FINISHED: x"))
        check("FINISHED anywhere but at the start of the last line refuses",
              lambda: [refused(instead("print('FINISHED: x\\nmore')"), "FINISHED: x", "more"),
                       refused(instead("print('NOT FINISHED: x')"), "NOT FINISHED: x")], [True, True])

        def refuses(files: dict, *reasons: str) -> object:
            """`report` over a repository whose origin/master holds the plan and these files."""
            w.at({_REL: _PLAN, **files})
            return says(judged(), "NOT FINISHED", *reasons)
        filed = "\n  - " + _finding(), "\n  - " + _finding("Medium").replace("instrument", "deliverable")
        check("on origin/master, a newer round that is not UTF-8 refuses",
              lambda: refuses({_coord(2): _round(2, _rec()), _coord(3): "\udcff"}, (UNPLACED, "UTF-8")))
        check("on origin/master, a High filed at round 3 is still open",
              lambda: refuses({_coord(3): _round(3, _rec(), findings=filed[0]).replace("s: \n", "s:\n")},
                              (OPEN, "High is still open")))
        check("on origin/master, a defect of the deliverable filed at round 2 is still open",
              lambda: refuses({_coord(2): _round(2, _rec(), findings=filed[1]).replace("s: \n", "s:\n")},
                              (OPEN, "a defect open in the deliverable")))
        check("on origin/master, a header key repeated in quotes is one key twice",
              lambda: refuses({_coord(2): _round(2, _rec() + '"fixes_nontrivial": true\n')}, NONE, "one key twice"))

        def replaced(what: str) -> object:
            """`refuses`, while a local replacement ref gives git the recording version of `what` for the one it holds."""
            bare = {_REL: _PLAN, _coord(2): _round(2)}
            new = w.at(good).git("rev-parse", what)
            w.git("replace", w.at(bare).git("rev-parse", what), new)
            try:
                return says(judged(), "NOT FINISHED", NONE)
            finally:
                w.git("replace", "-d", w.git("--no-replace-objects", "rev-parse", what))
        check("a local replacement of a round is not read", lambda: replaced(f"HEAD:{_coord(2)}"))
        check("a local replacement of the commit is not read", lambda: replaced("HEAD"))

        def stand_in(ref: str, remote: bool) -> "list[str]":
            """`judged` when `ref` alone holds the record; origin/master holds the plan without it, or is not there."""
            w.at({_REL: _PLAN}).at(good, merged=False).git("update-ref", ref, "HEAD")
            if not remote:
                w.git("update-ref", "-d", MASTER)
            try:
                return judged()
            finally:
                w.git("update-ref", "-d", ref)
        check("without origin/master, no other ref that git would find under its name stands in for it",
              lambda: [says(stand_in(f"refs/{kind}{MASTER}", False), "could not determine: git show-ref failed with 128")
                       for kind in ("heads/", "tags/", "")], [True] * 3)
        check("a local branch named origin/master does not stand in for the remote one",
              lambda: says(stand_in("refs/heads/origin/master", True), "NOT FINISHED", NONE))

        def planted(*entries: "tuple[str, str, str]") -> "list[str]":
            """`judged` when origin/master holds these too, each `(mode, id, name)`, among the rounds."""
            w.at(good)
            for mode, oid, name in entries:
                w.git("update-index", "--add", "--cacheinfo", f"{mode},{oid},{ROUNDS}{name}")
            w.git("update-ref", MASTER, w.git("commit-tree", "-m", "c", w.git("write-tree", "--missing-ok")))
            return judged()
        def unreadable(mode: str, oid: str) -> object:
            return says(planted((mode, oid, "odd")), f"could not determine: git has no file content for {ROUNDS}odd: {oid}")
        check("a round whose content is missing, or a submodule in its place, could not be determined",
              lambda: [unreadable("100644", "1" * 40), unreadable("160000", "1" * 40),
                       unreadable("160000", w.at(good).git("rev-parse", "HEAD"))], [True] * 3)
        def misnamed() -> "list[str]":
            """Two names that differ in a byte that is not UTF-8; the first file names the subject, the second another."""
            return planted(*(("100644", git(w.root, "hash-object", "-w", "--stdin", stdin=_round(9, subject=s).encode()).decode().strip(),
                              f"n{c}.md") for c, s in (("\udcfe", "demo-plan"), ("\udcff", "b"))))
        check("a file among the rounds whose name is not UTF-8 could not be determined, and its name is shown escaped",
              lambda: says(misnamed(), f"could not determine: a file name is not UTF-8: '{ROUNDS}n\\udcfe.md'"))

        def long_ids() -> "tuple[int, int]":
            """The plan's name holds a space and a letter that git quotes in its listings."""
            rel = PLANS + "2026-01-02-d\u00e4mo plan.md"
            v = _World(tmp / "sha256", "--object-format=sha256").at({rel: _PLAN})
            line = f"converged_plan: {rel} {v.git('hash-object', rel)}\n"
            return len(line.split()[-1]), v.at({rel: _PLAN, _coord(1): _round(1, line)}).dispatch(rel)[0]
        check("a repository with 64-digit ids is read too, and a plan name that git quotes", long_ids, (64, 0))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{ran - failures}/{ran} self-test cases passed")
    return 1 if failures else 0


def main(argv: "list[str]") -> int:
    if argv == ["--self-test"]:
        return _self_test()
    if len(argv) == 4 and argv[0] == "--marker" and argv[2] == "--root":
        rc, text = report(Path(argv[1]), Path(argv[3]))
        print(text)
        return rc
    print("usage: check-plan-gate-marker.py --marker <file> --root <checkout> | --self-test", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
