#!/usr/bin/env python3
"""Is every plan the Post-Plan Gate's marker names FINISHED — reviewed to convergence and merged? (backlog #954)

    python3 scripts/check-plan-gate-marker.py --marker .claude/plan-gate-pending --root .
    python3 scripts/check-plan-gate-marker.py --self-test  # 56 cases

WHY THIS EXISTS. `.claude/hooks/check-plan-gate.sh` arms `.claude/plan-gate-pending` when a plan is written, and
`.claude/hooks/block-implementation-before-plan-gate.sh` refuses to dispatch an implementation agent while the file
exists. Nothing but a hand `rm` ever ended it, so a plan that had converged and merged still blocked every later
dispatch. The blocking hook now asks this script before it refuses. The marker is never cleared: the evidence is read
again on every dispatch, so an edit after convergence refuses again.

THE HARMFUL ERROR is a dispatch let through while a plan is unreviewed. So a plan is finished only on ALL of this, and
anything this script cannot read is a missing piece, never a pass:

  1. CONTENT   the plan on disk is byte for byte the plan on origin/master.
  2. SUBJECT   exactly one review subject belongs to the plan (below).
  3. RECORD    that subject's newest coordinator round on origin/master says CONVERGED in its title or on a line that
               starts with "Verdict", says nothing else there, and its header leaves nothing open
               (`check-review-decision.round_blocker`).
  4. ORDER     the plan last changed on origin/master no later than the commit that added that round.
  5. NOTHING NEWER  no review file on disk that origin/master lacks belongs to the plan, and no half has a higher
               round number than the newest coordinator round.

HOW A PLAN IS TIED TO ITS REVIEW. Not by name: a plan's file name does not say its subject (measured 2026-12-24, see
backlog #954). The tie is a MUTUAL CITATION: the plan cites `docs/reviews/<dir>/<subject>-rN-...`, and a review file of
that subject names the plan's file. A second subject tied the same way, or one that extends the first one's name
(`plan-586` and `plan-586-redesign`), makes the answer undecided. So does a plan subject that names this plan and is
tied to no other plan.

EXIT CODES: 0 = every plan is finished, and the last line starts with FINISHED · 1 = at least one is not, or could not
be determined; each missing piece is printed · 2 = usage. The hook lets a dispatch through only on 0 AND the FINISHED
line, so a crash refuses.

⚠ BOUNDS, stated. origin/master is this clone's last fetch. A round that exists only in a third checkout is not seen.
The round NUMBER stands in for the count of bug hunts in `round_blocker`, so a High filed at round 4 or later is
answered even when some earlier rounds were re-checks. A coordinator who writes CONVERGED over an unreviewed plan is
believed.

FAILS IF: a dispatch is allowed for a plan with any of the five pieces missing; or a marker whose plans have all five
still refuses.
"""
from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

PLANS = "docs/superpowers/plans/"
REVIEWS = "docs/reviews/"
WRITERS = ("coordinator", "codex", "claude")
MASTER = "refs/remotes/origin/master"
GIT_SECONDS = 10
CITATION = re.compile(r"docs/reviews/(?:%s)/([A-Za-z0-9][A-Za-z0-9._-]*?)-r\d+(?=[-.*`{\s]|$)" % "|".join(WRITERS))
HALF_FILE = re.compile(r"^(?P<subject>.+)-r(?P<n>\d+)(?:-[a-z0-9]+)*\.md$")
# A verdict word that is anything but a plain statement. Any of these beside CONVERGED refuses.
HEDGE = re.compile(r"\b(?:not|never|cannot|no longer|pending|until|unless|if|once|should|would|will|might|expected)\b"
                   r"|n't\b|\?", re.I)

_spec = importlib.util.spec_from_file_location("check_review_decision",
                                               Path(__file__).resolve().parent / "check-review-decision.py")
_crd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_crd)


class Unknown(Exception):
    """Evidence that could not be read. Always a refusal."""


# ── the rule: pure ─────────────────────────────────────────────────────────────────────────────────────────────

def marked_plans(marker: str) -> list[str]:
    """PURE. The plans a marker names, in order, each once."""
    return list(dict.fromkeys(l[len("plan: "):] for l in marker.splitlines() if l.startswith("plan: ")))


def plan_rel(path: str) -> "str | None":
    """PURE. `docs/superpowers/plans/<file>` for an absolute path inside a checkout, else None."""
    head, sep, rest = path.rpartition("/" + PLANS)
    if not sep or not path.startswith("/") or not rest or ".." in path.split("/"):
        return None
    return PLANS + rest


def cited_subjects(plan_text: str) -> set[str]:
    """PURE. The review subjects a plan cites a round of."""
    return set(CITATION.findall(plan_text))


def subject_of(name: str) -> "tuple[str, int] | None":
    """PURE. `(subject, round)` a review file's NAME claims, else None."""
    m = HALF_FILE.match(name)
    return (m["subject"], int(m["n"])) if m else None


def is_plan_subject(subject: str) -> bool:
    return "plan" in subject.split("-")


def tie(cited: set[str], naming: set[str], owned_elsewhere: set[str], every: set[str]) -> "tuple[str | None, str]":
    """PURE. `(subject, "")`, or `(None, why)`. `cited`: subjects the plan cites. `naming`: subjects with a review file
    that names the plan. `owned_elsewhere`: subjects of `naming` tied to ANOTHER plan. `every`: every subject there is."""
    mutual = sorted(cited & naming)
    if not mutual:
        return None, ("no review subject is tied to it: a tie needs the plan to cite docs/reviews/<dir>/<subject>-rN-… "
                      "and a review file of that subject to name the plan's file "
                      f"(cites: {_some(cited)}; named by: {_some(naming)})")
    if len(mutual) > 1:
        return None, f"it is tied to more than one review subject: {', '.join(mutual)}"
    subject = mutual[0]
    family = sorted(s for s in every if s.startswith(subject + "-"))
    if family:
        return None, f"its review subject {subject} has a later relative, so which one is newest is undecided: {', '.join(family)}"
    stray = sorted(s for s in naming - {subject} - owned_elsewhere if is_plan_subject(s))
    if stray:
        return None, f"another plan review names it and belongs to no other plan: {', '.join(stray)}"
    return subject, ""


def _some(names: set[str]) -> str:
    shown = sorted(names)[:5]
    return ", ".join(shown) + (f" and {len(names) - 5} more" if len(names) > 5 else "") if shown else "none"


def recorded_verdict(text: str) -> "tuple[bool, str]":
    """PURE. `(converged, why not)` from the round's own verdict lines: its title, and each line starting "Verdict"."""
    lines = text.splitlines()
    title = next((l for l in lines if l.startswith("# ")), "")
    said = [l for l in [title] + [l for l in lines if re.match(r"[\s*#✅>-]*verdict\b", l, re.I)]
            if re.search(r"converged", l, re.I)]
    if not said:
        return False, 'it does not say CONVERGED in its title or on a line starting with "Verdict"'
    for l in said:
        if not re.search(r"\bCONVERGED\b", l) or HEDGE.search(l):
            return False, f"its verdict is not a plain CONVERGED: {l.strip()[:160]}"
    return True, ""


def newest_round(files: "list[tuple[str, str | None]]", subject: str) -> "tuple[str, dict]":
    """PURE. `(file name, header)` of the subject's newest coordinator round. RAISES Unknown when undecidable."""
    owned, refused = _crd.round_index(files)
    bad = [str(r) for r in refused if subject in r.candidates]
    if bad:
        raise Unknown(f"a coordinator round of {subject} cannot be placed: {bad[0]}")
    texts, numbers = dict(files), []
    for name in owned.get(subject, []):
        # An OLDER round's header may be odd and costs nothing; its number still counts, from the name when it has none.
        header = _crd.round_owner(name, texts[name])[1]
        numbers.append((subject_of(name)[1] if header is None else header, name))
    if not numbers:
        raise Unknown(f"{subject} has no coordinator round on origin/master")
    top = max(n for n, _ in numbers)
    names = [name for n, name in numbers if n == top]
    if len(names) > 1:
        raise Unknown(f"{subject} has two coordinator files for round {top}: {', '.join(names)}")
    try:
        return names[0], _crd.parse_header(texts[names[0]])
    except (ValueError, KeyError) as exc:
        raise Unknown(f"the newest round, {names[0]}, has no readable header ({exc})") from exc


@dataclass
class Evidence:
    """What the reads found about one plan. A field left at its default is a piece nobody found."""
    disk: "bytes | None" = None
    master: "bytes | None" = None
    subject: "str | None" = None
    why_no_subject: str = "it was not looked up"
    round_name: str = ""
    round_text: str = ""
    head: "dict | None" = None
    half_rounds: list[int] = field(default_factory=list)
    unmerged: list[str] = field(default_factory=list)
    in_order: bool = False
    unknown: list[str] = field(default_factory=list)


def missing(ev: Evidence) -> list[str]:
    """PURE. THE RULE: every piece of evidence this plan lacks. Empty means finished."""
    out = []
    if ev.disk is None:
        out.append("the plan file cannot be read on disk")
    if ev.master is None:
        out.append("the plan is not on origin/master")
    if ev.disk is not None and ev.master is not None and ev.disk != ev.master:
        out.append("the plan on disk differs from origin/master: it was edited since, or never merged in this form")
    if ev.subject is None:
        out.append(ev.why_no_subject)
    elif ev.head is not None:
        n, where = ev.head["round"], f"round {ev.head['round']} ({ev.round_name})"
        ok, why = recorded_verdict(ev.round_text)
        if not ok:
            out.append(f"{where} does not record convergence: {why}")
        still_open = _crd.round_blocker(ev.head, n, n)
        if still_open:
            out.append(f"{where} leaves work open: {still_open}")
        if ev.half_rounds and max(ev.half_rounds) > n:
            out.append(f"a review half exists for round {max(ev.half_rounds)}, newer than {where}")
        if not ev.in_order:
            out.append(f"the plan changed on origin/master after {where} was added, so that round did not review it")
    elif not ev.unknown:
        out.append(f"no coordinator round of {ev.subject} was read")
    if ev.unmerged:
        out.append(f"review files that origin/master does not have in this form: {_some(set(ev.unmerged))}")
    return out + [f"could not determine: {u}" for u in ev.unknown]


# ── the reads: git and disk ────────────────────────────────────────────────────────────────────────────────────

class Repo:
    """origin/master of one clone. Every read raises Unknown rather than answering when git did not."""

    def __init__(self, root: Path):
        self.root = root

    def git(self, *args: str, ok: tuple = (0,), stdin: "bytes | None" = None) -> "tuple[int, bytes]":
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        try:
            p = subprocess.run(["git", "-C", str(self.root), *args], input=stdin, capture_output=True, env=env,
                               timeout=GIT_SECONDS)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Unknown(f"git {args[0]} did not run ({type(exc).__name__})") from exc
        if p.returncode not in ok:
            said = p.stderr.decode("utf-8", "replace").strip().splitlines()
            raise Unknown(f"git {args[0]} failed with {p.returncode}: {said[0][:160] if said else 'no message'}")
        return p.returncode, p.stdout

    def paths(self, *under: str) -> list[str]:
        return [p for p in self.git("ls-tree", "-r", "-z", "--name-only", MASTER, "--", *under)[1].decode().split("\0") if p]

    def blob(self, path: str) -> bytes:
        return self.git("cat-file", "blob", f"{MASTER}:{path}")[1]

    def naming(self, needle: str, *under: str) -> set[str]:
        """The files on origin/master whose text holds `needle`."""
        out = self.git("grep", "-l", "-z", "-F", "-e", needle, MASTER, "--", *under, ok=(0, 1))[1].decode()
        return {p[len(MASTER) + 1:] for p in out.split("\0") if p}

    def last_commit(self, path: str, *how: str) -> str:
        out = self.git("log", "-1", "--format=%H", *how, MASTER, "--", path)[1].decode().strip()
        if not out:
            raise Unknown(f"origin/master has no commit for {path}")
        return out

    def is_ancestor(self, a: str, b: str) -> bool:
        return self.git("merge-base", "--is-ancestor", a, b, ok=(0, 1))[0] == 0


def _subjects(paths) -> set[str]:
    return {s[0] for s in (subject_of(p.rsplit("/", 1)[-1]) for p in paths) if s}


def _text(raw: bytes, what: str) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Unknown(f"{what} is not UTF-8") from exc


def _find_subject(repo: Repo, rel: str, plan_text: str, reviews: list[str]) -> "tuple[str | None, str]":
    naming = _subjects(repo.naming(Path(rel).name, *(REVIEWS + w for w in WRITERS)))
    cited = cited_subjects(plan_text)
    elsewhere = set()
    for s in sorted(naming - cited):
        if not is_plan_subject(s):
            continue
        files = [p for p in reviews if (subject_of(p.rsplit("/", 1)[-1]) or ("",))[0] == s]
        for other in sorted(repo.naming(f"/{s}-r", PLANS) - {rel}):
            if s in cited_subjects(_text(repo.blob(other), other)) and repo.naming(Path(other).name, *files):
                elsewhere.add(s)
                break
    return tie(cited, naming, elsewhere, _subjects(reviews))


def _unmerged(repo: Repo, roots: "list[Path]", reviews: list[str], rel: str, subject: "str | None",
              newest: str) -> list[str]:
    """Review files on disk that belong to this plan and that origin/master lacks, or a newest round that differs."""
    known, out = set(reviews), []
    for root in roots:
        for w in WRITERS:
            folder = root / REVIEWS / w
            for f in sorted(folder.iterdir()) if folder.is_dir() else []:
                path = f"{REVIEWS}{w}/{f.name}"
                if path in known and path != newest:
                    continue
                try:
                    raw = f.read_bytes()
                except OSError as exc:
                    raise Unknown(f"{f} cannot be read ({type(exc).__name__})") from exc
                if path == newest:
                    if raw != repo.blob(path):
                        out.append(path)
                    continue
                s = (subject_of(f.name) or ("",))[0]
                if Path(rel).name.encode() in raw or (subject and (s == subject or s.startswith(subject + "-"))):
                    out.append(path)
    return out


def gather(repo: Repo, path: str, rel: str) -> Evidence:
    """Every read for one plan. A read that fails is recorded and the rest go on, so the refusal names all of it."""
    ev = Evidence()
    try:
        ev.disk = Path(path).read_bytes()
    except OSError:
        pass
    try:
        if not repo.paths(rel):
            ev.why_no_subject = "its review was not looked up, because the plan is not on origin/master"
            return ev
        ev.master = repo.blob(rel)
        reviews = repo.paths(*(REVIEWS + w for w in WRITERS))
        ev.subject, ev.why_no_subject = _find_subject(repo, rel, _text(ev.master, rel), reviews)
        newest = ""
        if ev.subject:
            mine = [p for p in reviews if (subject_of(p.rsplit("/", 1)[-1]) or ("",))[0] == ev.subject]
            ev.half_rounds = [subject_of(p.rsplit("/", 1)[-1])[1] for p in mine if "/coordinator/" not in p]
            files = [(p.rsplit("/", 1)[-1], _text(repo.blob(p), p)) for p in reviews if "/coordinator/" in p
                     and ev.subject in (_crd.name_claims(p.rsplit("/", 1)[-1]) or [])]
            ev.round_name, head = newest_round(files, ev.subject)
            ev.round_text, ev.head = dict(files)[ev.round_name], head
            newest = f"{REVIEWS}coordinator/{ev.round_name}"
            ev.in_order = repo.is_ancestor(repo.last_commit(rel), repo.last_commit(newest, "--diff-filter=A"))
        checkout = Path(path[:-len(rel)])
        roots = [repo.root] + ([checkout] if checkout.resolve() != repo.root.resolve() else [])
        ev.unmerged = _unmerged(repo, roots, reviews, rel, ev.subject, newest)
    except Unknown as exc:
        ev.unknown.append(str(exc))
    return ev


def report(marker: Path, root: Path) -> "tuple[int, str]":
    """`(rc, text)` for a marker file."""
    try:
        plans = marked_plans(marker.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        return 1, f"NOT FINISHED: the marker cannot be read ({type(exc).__name__})"
    if not plans:
        return 1, 'NOT FINISHED: the marker names no plan (no "plan: " line)'
    repo, out, unfinished = Repo(root), [], 0
    for path in plans:
        rel = plan_rel(path)
        lacks = missing(gather(repo, path, rel)) if rel else [f"its path is not an absolute path to a file under {PLANS}"]
        unfinished += bool(lacks)
        out += [f"{'NOT FINISHED' if lacks else 'finished'}: {path}"] + [f"  - {why}" for why in lacks]
    if unfinished:
        return 1, "\n".join(out)
    return 0, "\n".join(out + [f"FINISHED: all {len(plans)} plan(s) converged and merged"])


# ── the cases ──────────────────────────────────────────────────────────────────────────────────────────────────

_HOOKS = Path(__file__).resolve().parent.parent / ".claude" / "hooks"
_REL = PLANS + "2026-01-02-demo.md"
_PLAN = "# Demo plan\n\nReviewed in `docs/reviews/coordinator/demo-plan-r1-coordinator.md`.\n"


def _round(n: int, title: str, body: str = "", nontrivial: str = "false", findings: str = " []") -> str:
    return (f"# Round {n} — {title}\n\n```yaml\nround: {n}\nfixes_nontrivial: {nontrivial}\nsubject: demo-plan\n"
            f"findings:{findings}\n```\n\nThe plan is `{Path(_REL).name}`.\n{body}")


def _finding(severity: str, disposition: str) -> str:
    return (f"\n  - {{id: F1, severity: {severity}, aim: instrument, fix_induced: false, component: c, "
            f"disposition: {disposition}}}")


def _coord(n: int) -> str:
    return f"{REVIEWS}coordinator/demo-plan-r{n}-coordinator.md"


class _World:
    """A repository whose HEAD is its origin/master, holding the two hooks and this script by link."""

    def __init__(self, root: Path, files: dict):
        self.root = root
        root.mkdir(parents=True)
        self.git("init", "-q")
        self.commit(files)
        (root / ".claude" / "hooks").mkdir(parents=True)
        for hook in ("check-plan-gate.sh", "block-implementation-before-plan-gate.sh"):
            (root / ".claude" / "hooks" / hook).write_bytes((_HOOKS / hook).read_bytes())
        (root / "scripts").mkdir()
        (root / "scripts" / Path(__file__).name).symlink_to(Path(__file__).resolve())
        self.marker = root / ".claude" / "plan-gate-pending"

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=f", "-c", "user.email=f@example.invalid", *args],
                       check=True, capture_output=True)

    def write(self, files: dict) -> None:
        for rel, body in files.items():
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(body if isinstance(body, bytes) else body.encode())

    def commit(self, files: dict) -> None:
        self.write(files)
        self.git("add", "--", *files)
        self.git("commit", "-q", "-m", "c")
        self.git("update-ref", MASTER, "HEAD")

    def hook(self, name: str, payload: dict) -> "tuple[int, str]":
        import json
        p = subprocess.run(["bash", str(self.root / ".claude" / "hooks" / name)], input=json.dumps(payload),
                           capture_output=True, text=True)
        return p.returncode, p.stderr

    def arm(self, rel: str = _REL) -> str:
        self.hook("check-plan-gate.sh", {"tool_name": "Write", "tool_input": {"file_path": str(self.root / rel)}})
        return self.marker.read_text()

    def dispatch(self, prompt: str = "build task 1") -> "tuple[int, str]":
        return self.hook("block-implementation-before-plan-gate.sh",
                         {"tool_name": "Agent", "tool_input": {"prompt": prompt}})

    def lacks(self, rel: str = _REL) -> list[str]:
        return missing(gather(Repo(self.root), str(self.root / rel), rel))


def _self_test() -> int:
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import contextlib
    import io
    import shutil
    import tempfile
    ran = failures = 0

    def check(name: str, thunk, want) -> None:
        nonlocal ran, failures
        ran += 1
        try:
            got = thunk()
        except Exception as exc:  # noqa: BLE001 — the raise IS the observation
            got = f"raised {type(exc).__name__}: {exc}"
        if got != want:
            failures += 1
        print(f"[{'ok' if got == want else 'FAIL'}] {name}" + ("" if got == want else f": got {got!r} want {want!r}"))

    def unknown(thunk) -> str:
        try:
            return f"answered {thunk()!r}"
        except Unknown as exc:
            return str(exc)

    def says(found: list[str], *each: str) -> object:
        """True when there are exactly as many pieces as `each`, matched in order; else what was found."""
        return True if len(found) == len(each) and all(w in f for w, f in zip(each, found)) else found

    # the marker and the names
    check("a marker names each plan once, and only on its plan lines",
          lambda: marked_plans("plan: /a\narmed: x\nclears when: plan: /z\n\nplan: /b\nplan: /a\n"), ["/a", "/b"])
    check("a plan path is read inside any checkout, and refused when relative, climbing, or outside the plans folder",
          lambda: [plan_rel(f"/r/.claude/worktrees/w/{_REL}"), plan_rel(_REL), plan_rel(f"/r/{PLANS}../x.md"),
                   plan_rel("/r/docs/x.md"), plan_rel(f"/r/{PLANS}")],
          [_REL, None, None, None, None])
    check("a citation is a round file under a review folder, not a bare subject name",
          lambda: sorted(cited_subjects("docs/reviews/codex/a-plan-r1-codex.md docs/reviews/coordinator/b-r12-coordinator.md "
                                        "c-plan docs/reviews/c-plan-r1-codex.md docs/reviews/claude/d-plan-r2`")),
          ["a-plan", "b", "d-plan"])
    check("a plan that cites no round cites no subject", lambda: cited_subjects("# Plan\nreviewed later\n"), set())

    # the tie
    check("a plan and one subject that cite each other are tied",
          lambda: tie({"a-plan", "x"}, {"a-plan", "build"}, set(), {"a-plan", "x", "build"}), ("a-plan", ""))
    check("a subject that only the plan cites is no tie", lambda: tie({"a-plan"}, set(), set(), {"a-plan"})[0], None)
    check("a subject that only names the plan is no tie", lambda: tie(set(), {"a-plan"}, set(), {"a-plan"})[0], None)
    check("two subjects tied to one plan are undecided",
          lambda: tie({"a-plan", "b-plan"}, {"a-plan", "b-plan"}, set(), {"a-plan", "b-plan"}),
          (None, "it is tied to more than one review subject: a-plan, b-plan"))
    check("a redesign of the tied subject makes it undecided",
          lambda: "a-plan-redesign" in tie({"a-plan"}, {"a-plan"}, set(), {"a-plan", "a-plan-redesign"})[1], True)
    check("another plan review that names the plan makes it undecided, unless it belongs to another plan",
          lambda: [tie({"a-plan"}, {"a-plan", "b-plan"}, own, {"a-plan", "b-plan"})[0] for own in (set(), {"b-plan"})],
          [None, "a-plan"])

    # the recorded verdict
    check("CONVERGED counts in the title or on a Verdict line",
          lambda: [recorded_verdict(t)[0] for t in ("# R4 — ✅ CONVERGED (Codex)", "# R4\n\nVerdict CONVERGED, no findings.",
                                                    "# R4\n\n**Verdict: ✅ CONVERGED (cap)**")], [True, True, True])
    check("CONVERGED anywhere else in the round does not count",
          lambda: recorded_verdict("# R4\n\nCodex said CONVERGED.\n## CONVERGED")[0], False)
    check("a negated or conditional CONVERGED is not convergence",
          lambda: [recorded_verdict(f"# R4 — {t}")[0] for t in (
              "NOT CONVERGED", "NOT-CONVERGED", "not yet CONVERGED", "CONVERGED once folded", "CONVERGED?",
              "UNCONVERGED", "CONVERGED if r5 agrees", "hasn't CONVERGED")], [False] * 8)
    check("a Verdict line that disagrees with a CONVERGED title is not convergence",
          lambda: recorded_verdict("# R4 — CONVERGED\n\nVerdict: NOT CONVERGED")[0], False)

    # the newest round
    def rounds(*texts: tuple) -> list:
        return [(f"demo-plan-r{n}-coordinator.md", t) for n, t in texts]
    check("the newest round is the highest number, not the last name",
          lambda: newest_round(rounds((9, _round(9, "x")), (10, _round(10, "x"))), "demo-plan")[0], "demo-plan-r10-coordinator.md")
    check("an older round without a header does not hide the newest",
          lambda: newest_round(rounds((1, "# r1"), (2, _round(2, "x"))), "demo-plan")[0], "demo-plan-r2-coordinator.md")
    check("a newest round without a header is unreadable, never skipped",
          lambda: "demo-plan-r2-coordinator.md, has no readable header" in
          unknown(lambda: newest_round(rounds((1, _round(1, "x")), (2, "# r2")), "demo-plan")), True)
    check("a subject with no coordinator round is not answered with another subject's",
          lambda: "other-plan has no coordinator round" in
          unknown(lambda: newest_round(rounds((1, _round(1, "x"))), "other-plan")), True)
    check("two files for the newest round are undecided",
          lambda: "two coordinator files for round 2" in unknown(lambda: newest_round(
              rounds((2, _round(2, "x"))) + [("demo-plan-r2-extra-coordinator.md", _round(2, "x"))], "demo-plan")), True)

    # the rule, one missing piece at a time
    def full(**change) -> Evidence:
        ev = Evidence(disk=b"p", master=b"p", subject="demo-plan", why_no_subject="", round_name="R", in_order=True,
                      round_text=_round(4, "CONVERGED"), head=_crd.parse_header(_round(4, "CONVERGED")), half_rounds=[4])
        for k, v in change.items():
            setattr(ev, k, v)
        return ev
    check("a plan with every piece of evidence is finished", lambda: missing(full()), [])
    check("nothing gathered is never finished", lambda: len(missing(Evidence())), 3)
    check("an unreadable plan file is a missing piece", lambda: says(missing(full(disk=None)), "cannot be read on disk"), True)
    check("a plan absent from origin/master is a missing piece", lambda: says(missing(full(master=None)), "not on origin/master"), True)
    check("a plan that differs from origin/master is a missing piece", lambda: says(missing(full(disk=b"q")), "differs from origin/master"), True)
    check("a plan with no review subject is a missing piece",
          lambda: says(missing(full(subject=None, why_no_subject="no tie")), "no tie"), True)
    check("a subject whose round was never read is a missing piece",
          lambda: says(missing(full(head=None)), "no coordinator round of demo-plan was read"), True)
    check("a round that does not say CONVERGED is a missing piece",
          lambda: says(missing(full(round_text=_round(4, "folded"))), "does not record convergence"), True)
    check("a round with non-trivial fixes or an open Blocking leaves work open",
          lambda: [says(missing(full(head=_crd.parse_header(t))), "leaves work open") for t in (
              _round(4, "CONVERGED", nontrivial="true"), _round(4, "CONVERGED", findings=_finding("Blocking", "filed")))],
          [True, True])
    check("a review half newer than the newest coordinator round is a missing piece",
          lambda: says(missing(full(half_rounds=[4, 5])), "a review half exists for round 5"), True)
    check("a plan changed after its newest round is a missing piece",
          lambda: says(missing(full(in_order=False)), "changed on origin/master after"), True)
    check("an unmerged review file is a missing piece", lambda: says(missing(full(unmerged=["x"])), "does not have in this form: x"), True)
    check("a read that failed is a missing piece", lambda: says(missing(full(unknown=["no git"])), "could not determine: no git"), True)

    # the reads, over a real repository
    tmp = Path(tempfile.mkdtemp(prefix="plan-gate-marker-"))
    try:
        base = {_REL: _PLAN, _coord(1): _round(1, "folded", nontrivial="true"), _coord(2): _round(2, "CONVERGED"),
                f"{REVIEWS}codex/demo-plan-r2-codex.md": "VERDICT: CONVERGED\n"}

        def world(name: str, **files) -> _World:
            return _World(tmp / name, {**base, **files.get("files", {})})
        w = world("w")
        check("a converged plan that merged with its round is finished", lambda: w.lacks(), [])

        def on_disk(rel: str, body, root: "Path | None" = None) -> list[str]:
            """What is missing while `rel` holds `body` on disk only (None: the file is gone); then as before."""
            p = (root or w.root) / rel
            was = p.read_bytes() if p.exists() else None
            p.parent.mkdir(parents=True, exist_ok=True)
            try:
                p.unlink() if body is None else p.write_bytes(body.encode())
                return w.lacks()
            finally:
                p.unlink(missing_ok=True) if was is None else p.write_bytes(was)
        check("an edit after convergence arms the plan again", lambda: says(on_disk(_REL, _PLAN + "x\n"), "differs"), True)
        check("a plan whose file is gone is not finished", lambda: says(on_disk(_REL, None), "cannot be read on disk"), True)
        check("a round or a redesign on disk that never merged is not ignored, even when it does not name the plan",
              lambda: [says(on_disk(f"{REVIEWS}coordinator/{n}", "# folded"), n)
                       for n in ("demo-plan-r3-coordinator.md", "demo-plan-redesign-r1-coordinator.md")], [True, True])
        check("a new subject's unmerged review that names the plan is not ignored",
              lambda: says(on_disk(f"{REVIEWS}claude/other-r1-claude.md", f"reads {_REL}"), "other-r1-claude.md"), True)
        check("a newest round edited on disk is not the merged one",
              lambda: says(on_disk(_coord(2), _round(2, "NOT CONVERGED")), "demo-plan-r2-coordinator.md"), True)

        def linked() -> object:
            w.git("worktree", "add", "-q", "--detach", str(tmp / "linked"))
            there = tmp / "linked"
            clean = missing(gather(Repo(w.root), str(there / _REL), _REL))
            (there / _coord(3)).write_text(_round(3, "folded"))
            return clean, says(missing(gather(Repo(w.root), str(there / _REL), _REL)), "demo-plan-r3-coordinator.md")
        check("a plan in a linked worktree is judged with that worktree's own reviews", linked, ([], True))

        def later(name: str, *steps: dict) -> list[str]:
            v = world(name)
            for s in steps:
                v.commit(s)
            return v.lacks()
        check("a plan edited on origin/master after its newest round is not finished",
              lambda: says(later("late", {_REL: _PLAN + "later\n"}), "changed on origin/master after"), True)
        check("rewording the round later does not bless a plan edit that came before it",
              lambda: says(later("bless", {_REL: _PLAN + "later\n"}, {_coord(2): _round(2, "CONVERGED", "reworded\n")}),
                           "changed on origin/master after"), True)
        check("a newer round that did not converge outranks an older one that did",
              lambda: says(later("r3", {_coord(3): _round(3, "folded")}), "does not record convergence"), True)
        check("a review that is not UTF-8 could not be determined",
              lambda: says(later("bytes", {_coord(3): b"\xff\xfe"}), "is not UTF-8"), True)
        other = PLANS + "2026-01-03-other.md"
        o_round = f"{REVIEWS}coordinator/other-plan-r1-coordinator.md"
        names_both = f"{Path(_REL).name} and {Path(other).name}\n"
        check("another plan's review that mentions this plan does not make it undecided, a homeless one does",
              lambda: (later("own", {other: f"see {o_round}\n", o_round: names_both}),
                       says(later("stray", {o_round: names_both}), "belongs to no other plan: other-plan")), ([], True))

        def no_master() -> list[str]:
            v = world("nomaster")
            v.git("update-ref", "-d", MASTER)
            return v.lacks()
        def no_git() -> list[str]:
            bare = tmp / "nogit"
            (bare / PLANS).mkdir(parents=True)
            (bare / other).write_text("p\n")
            return missing(gather(Repo(bare), str(bare / other), other))
        check("a folder that is no git repository could not be determined",
              lambda: says(no_git(), "not on origin/master", "not looked up", "could not determine: git ls-tree failed"), True)
        check("a clone without origin/master could not be determined",
              lambda: says(no_master(), "not on origin/master", "not looked up", "could not determine: git ls-tree failed"), True)

        # the marker and the two hooks
        def judged(*rels: str, v: _World = w) -> "tuple[int, str]":
            v.marker.write_text("".join(f"plan: {v.root / r}\narmed: x\n" for r in rels))
            return report(v.marker, v.root)
        check("a marker is finished only when every plan it names is",
              lambda: (judged(_REL)[0], judged(_REL, other)[0], judged(other, _REL)[0], judged()[0]), (0, 1, 1, 1))
        check("a marker that cannot be read is not finished", lambda: report(tmp / "none", w.root)[0], 1)

        def ran_main(*rels: str) -> "tuple[int, str]":
            judged(*rels)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = main(["--marker", str(w.marker), "--root", str(w.root)])
            return rc, out.getvalue().splitlines()[-1].split(":")[0]
        check("the command answers 0 and ends with FINISHED only for a finished marker",
              lambda: [ran_main(_REL), ran_main(other)[0]], [(0, "FINISHED"), 1])

        def usage() -> int:
            with contextlib.redirect_stderr(io.StringIO()):
                return main(["--marker", str(w.marker)])
        check("a command line it does not know is usage, never an answer", usage, 2)

        def armed(v: _World, *rels: str) -> str:
            v.marker.unlink(missing_ok=True)
            for r in rels:
                v.arm(r)
            return v.marker.read_text()
        check("arming a second plan keeps the first, and arming one twice lists it once",
              lambda: marked_plans(armed(w, other, _REL, _REL)) + [armed(w, _REL, _REL).count("plan: ")],
              [str(w.root / other), str(w.root / _REL), 1])

        def arm_after_ragged() -> list[str]:
            w.marker.write_text(f"plan: {w.root / _REL}\nclears when: by hand")
            w.arm(other)
            return marked_plans(w.marker.read_text())
        check("arming after a marker with no final newline still lists the new plan", arm_after_ragged,
              [str(w.root / _REL), str(w.root / other)])
        check("the hook lets a build dispatch through for a finished plan, and leaves the marker",
              lambda: (armed(w, _REL) and w.dispatch(), w.marker.exists()), ((0, ""), True))
        check("the hook refuses a build dispatch for an unfinished plan, naming it and what is missing",
              lambda: (armed(w, other) and w.dispatch()[0],
                       [t in w.dispatch()[1] for t in (str(w.root / other), "is not on origin/master", "BLOCKED")]),
              (2, [True, True, True]))
        check("the hook still lets a review agent through for an unfinished plan",
              lambda: armed(w, other) and w.dispatch("review the plan")[0], 0)

        def without_script(body: "str | None") -> int:
            armed(w, _REL)
            link = w.root / "scripts" / Path(__file__).name
            link.unlink()
            if body is not None:
                link.write_text(body)
            try:
                return w.dispatch()[0]
            finally:
                link.unlink(missing_ok=True)
                link.symlink_to(Path(__file__).resolve())
        check("the hook refuses when the script is missing, crashes, or answers 0 without the FINISHED line",
              lambda: [without_script(b) for b in (None, "raise SystemExit('boom')", "print('hello')")], [2, 2, 2])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{ran - failures}/{ran} self-test cases passed")
    return 1 if failures else 0


def main(argv: list[str]) -> int:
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
