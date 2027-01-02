#!/usr/bin/env python3
"""Every living spec and plan declares the GOAL it belongs to, by a name that survives renames.

    python3 scripts/check-anchors.py             # audit the repo
    python3 scripts/check-anchors.py --self-test # 41 cases against synthetic trees

WHY THIS EXISTS
---------------
2026-08-24: asked for "the plan for stable blob addressing", I failed to find
`docs/superpowers/plans/2026-08-22-append-only-generations-roadmap.md` — which IS that plan — and
spent an hour re-deriving it, reaching a conclusion the document had already corrected in itself.
The feature spans THREE vocabularies after two honest renames (`stable-blob-addressing`,
`append-only-generations`, `cloud-blob-key-encoding`) and they share no keyword. Membership by
keyword returns 7 of 162 specs/plans and misses `2026-08-22-m1-honest-card.md`, a member the roadmap
names in its own fifth line.

Decision and rejected alternatives: `docs/adr/0010-documents-declare-their-anchor.md`.
Names: the node tree, `docs/features.md` (ADR-0016).

WHAT IT ASSERTS, AND WHY EACH RULE EARNS ITS KEEP
-------------------------------------------------
⟳ 2026-11-24 (goal node tree, plan Task 6; ADR-0016): the names live in ONE tree, `docs/features.md`,
read by `check-features.parse_features` (its owner). The separate registry file is deleted (Task 11). Its
"every anchor is claimed by a document" rule is DROPPED: a node with no document is a node nobody has
written about yet, never a defect.

R1  A spec/plan dated >= CUTOFF carries `Anchor:` and `Goal:` in its first HEAD_LINES lines.
        Catches new work drifting out of the scheme. Old files are NOT retroactively required —
        this is a ratchet, and ~140 historical documents will never carry one.
G1  Any declared anchor — in a spec or plan of ANY date, or in an ADR — is a CURRENT node slug.
        A `was:` slug fails and names the slug it was renamed to; a `proposed:` node (a name awaiting
        the owner's pick, spec §2.7) cannot anchor a document. An ADR's header sits under a longer
        preamble, so an ADR is read up to its first `## ` heading (`adr_head`), not HEAD_LINES.
        ADRs are read for G1 only: never required to carry a header, never counted toward the floor.
R3  Any declared ADR number in a spec/plan resolves to a file in docs/adr/.
        A dangling decision reference is the failure the anchor exists to prevent, one level down.
G3  The `roots` keys of docs/backlog-page.json are current node slugs, and every `depends` root is a
        row number or a current node slug. The data file is read with `json.load` for those two keys and
        nothing else; no generator is read (explain wave 2, plan Task 9, cut F′). The backlog had an anchor mechanism before this one; two
        vocabularies for one concern is what `check-vocabulary-collisions.py` exists to catch.
R6  At least FLOOR specs/plans carry a valid header.
        R1 only guards NEW files, so without this the 2026-08-24 backfill could be deleted wholesale
        and every other rule would still pass. The floor is the anti-regression.

FAILS IF
--------
any of R1, G1, R3, G3, R6 is violated; or `docs/features.md` is missing, malformed or declares no node,
or `docs/backlog-page.json` is missing, is not JSON or lacks `roots` or `depends`, or the repo layout moved such that the check cannot reach what it measures (exit 2, and treat that as
NOT RUN).
"""
from __future__ import annotations

import bisect
import importlib.util
import json
import pathlib
import re
import sys
import tempfile
from typing import NamedTuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DATA = DOCS / "backlog-page.json"
FEATURES_REL = "features.md"
SUBDIRS = ("superpowers/specs", "superpowers/plans")
ADR_SUB = "adr"

# Documents dated from here on must declare an anchor. Set to the day the scheme landed: everything
# written afterwards is written under it, and nothing before is retroactively wrong.
CUTOFF = "2026-08-25"

# The header must be readable without scrolling — it sits under the H1 or it is not a header.
HEAD_LINES = 10

# R6. The 2026-08-24 backfill covered the 22 living documents. Raising this is a normal part of
# adding documents; LOWERING it means a header was deleted, and that is the event this catches.
FLOOR = 22

DATED = re.compile(r"^(\d{4}-\d{2}-\d{2})-")
ANCHOR = re.compile(r"^>\s*\*\*Anchor:\*\*\s*`([a-z0-9-]+)`\s*—\s*\*\*ADR:\*\*\s*(none|[\d,\s]+?)\s*$")
GOAL = re.compile(r"^>\s*\*\*Goal:\*\*\s*(\S.*)$")
# ⟳ backlog #731: the ONE tokenizer's loose grammar. An anchor CLAIM is any `**Anchor:** `x`` in the
# first CLAIM_HEAD_LINES lines — bare or blockquoted, with or without the ADR part — or, without the
# backticks, a word in a slug's letters that `— **ADR:**` follows on its line. It answers "which
# slugs does this head name", never "is this header well formed"; `ANCHOR` (above) answers that, and a
# claim on a line `ANCHOR` matches inside the strict window is marked `well_formed`.
ANCHOR_CLAIM = re.compile(r"\*\*Anchor:\*\*(?:\s*`([^`]+)`|[ \t]*([a-z0-9-]+)(?=[ \t]*—[ \t]*\*\*ADR:\*\*))")
CLAIM_HEAD_LINES = 18
G3_KEYS = ("roots", "depends")
# A row number, by the data file's row-key rule (plan Task 8), restated here because G3 reads no generator. `[0-9]` in
# `re` is ASCII only: `str.isdigit` passes "²" and "٣" (r1 CX-M2). A depends key must match it, and a depends root is
# read as a row number only when it does — otherwise it is judged as a slug.
ROW_NUMBER = re.compile(r"[1-9][0-9]{0,5}")


class DataUnreadable(Exception):
    """docs/backlog-page.json is missing, is not JSON, or lacks a key G3 reads: G3 cannot be checked."""


def read_data(path: pathlib.Path) -> dict:
    """The two keys G3 reads from the data file at `path` — `roots` (slug → object) and `depends` (row → a list of
    three strings, the root second) — and nothing else of it. Raises `DataUnreadable` naming the file, and the key
    when a key is what is missing or malformed."""
    if not path.is_file():
        raise DataUnreadable(f"{path} is missing")
    try:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise DataUnreadable(f"{path} is not readable JSON: {e}") from e
    if not isinstance(data, dict):
        raise DataUnreadable(f"{path} is not a JSON object")
    for key in G3_KEYS:
        if key not in data:
            raise DataUnreadable(f"{path} lacks {key}")
        if not isinstance(data[key], dict):
            raise DataUnreadable(f"{path}: {key} is not an object")
    for n in data["depends"]:
        # ASCII decimal, written canonically — never `isdigit`, which passes "²" and "٣" (r1 CX-M2).
        if ROW_NUMBER.fullmatch(n) is None:
            raise DataUnreadable(f"{path}: depends key {n!r} is no row number written canonically (1-999999, ASCII "
                                 f"digits, no leading zero)")
    if not all(isinstance(v, list) and len(v) == 3 and all(isinstance(s, str) for s in v)
               for v in data["depends"].values()):
        raise DataUnreadable(f"{path}: a depends value is not a list of three strings")
    return {key: data[key] for key in G3_KEYS}


def _load(stem: str):
    """Import a hyphenated sibling script. A plain `import` cannot name these files."""
    spec = importlib.util.spec_from_file_location(
        stem.replace("-", "_"), pathlib.Path(__file__).with_name(f"{stem}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


check_features = _load("check-features")


class TreeUnreadable(Exception):
    """`docs/features.md` is missing, malformed or holds no node: G1 and G3 cannot be judged."""


def read_tree(path: pathlib.Path) -> list:
    """The nodes of the tree at `path`, read by `check-features.parse_features` (its owner). Raises
    `TreeUnreadable` rather than return a list a caller could mistake for an empty vocabulary."""
    if not path.is_file():
        raise TreeUnreadable(f"{path} is missing")
    nodes, problems = check_features.parse_features(path.read_text())
    if problems:
        raise TreeUnreadable(f"{path} is malformed ({len(problems)} grammar problem(s); first: {problems[0]})")
    if not nodes:
        raise TreeUnreadable(f"{path} declares no node")
    return nodes


class AnchorClaim(NamedTuple):
    """One anchor-like claim in a document's head."""
    line: int                # 0-based line index
    slug: str                # as WRITTEN; G1 / `name_problem` says whether it is a node
    well_formed: bool        # the whole line matches `ANCHOR` inside the strict window
    adrs: tuple[str, ...]    # the declared ADR numbers; only a well-formed claim carries any


def anchor_claims(text: str, head_lines: int = HEAD_LINES) -> list[AnchorClaim]:
    """Every anchor claim in a document's head, in order. PURE. THE ONE TOKENIZER (backlog #731).

    A claim is `well_formed` when its line matches `ANCHOR` within the first `head_lines` lines (an
    ADR passes `adr_head`). Every other `ANCHOR_CLAIM` match in the first `CLAIM_HEAD_LINES` lines is
    a loose claim. No claim is preferred over another here: precedence is each consumer's own rule,
    stated where it is applied (`parse_header` takes the last well-formed claim; `check-goal-status`
    enforces when ANY claim names an armed slug)."""
    lines = text.split("\n")
    by_line: dict[int, list[AnchorClaim]] = {}
    for i, line in enumerate(lines[:head_lines]):
        if m := ANCHOR.match(line):
            raw = m.group(2)
            adrs = () if raw == "none" else tuple(n.strip() for n in raw.split(",") if n.strip())
            by_line[i] = [AnchorClaim(i, m.group(1), True, adrs)]
    well_formed_lines = set(by_line)
    starts, pos = [], 0
    for line in lines[:CLAIM_HEAD_LINES]:
        starts.append(pos)
        pos += len(line) + 1
    for m in ANCHOR_CLAIM.finditer("\n".join(lines[:CLAIM_HEAD_LINES])):
        i = bisect.bisect_right(starts, m.start()) - 1
        if i not in well_formed_lines:     # a well-formed line's own match is that claim, once
            by_line.setdefault(i, []).append(AnchorClaim(i, m.group(1) or m.group(2), False, ()))
    return [c for i in sorted(by_line) for c in by_line[i]]


def parse_header(text: str, head_lines: int = HEAD_LINES) -> tuple[str | None, list[str], bool]:
    """(anchor, adr numbers, has_goal) from a document's opening. PURE. The anchor is the LAST
    well-formed claim of `anchor_claims` (the strict reader's long-standing rule; a head naming two
    goals is backlog B2's to refuse)."""
    well_formed = [c for c in anchor_claims(text, head_lines) if c.well_formed]
    anchor, adrs = (well_formed[-1].slug, list(well_formed[-1].adrs)) if well_formed else (None, [])
    has_goal = any(GOAL.match(line) for line in text.split("\n")[:head_lines])
    return anchor, adrs, has_goal


def adr_head(text: str) -> int:
    """How many lines of an ADR are its header: those before the first `## ` heading, or the whole
    file when it has none. PURE. An ADR's frontmatter and title sit above its header, so a fixed
    window would miss most of them (measured: lines 8-13 on the six ADRs that carry one)."""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("## "):
            return i
    return len(lines)


def _documents(docs: pathlib.Path, subdirs: tuple[str, ...]):
    """(rel, text, is_adr) for every spec and plan, then every ADR. A missing spec/plan directory is
    yielded as (rel, None, False) so the caller can report it; a missing ADR directory holds no ADR."""
    for sub in subdirs:
        d = docs / sub
        if not d.is_dir():
            yield f"docs/{sub}", None, False
            continue
        for f in sorted(d.glob("*.md")):
            yield f"docs/{sub}/{f.name}", f.read_text(), False
    for f in sorted((docs / ADR_SUB).glob("*.md")):
        yield f"docs/{ADR_SUB}/{f.name}", f.read_text(), True


def _header(text: str, is_adr: bool) -> tuple[str | None, list[str], bool]:
    return parse_header(text, adr_head(text) if is_adr else HEAD_LINES)


def anchored_slugs(docs: pathlib.Path) -> dict[str, list[str]]:
    """Node slug → the repo-relative paths of the specs, plans and ADRs whose header names it, in
    file order. The slug is as WRITTEN: G1 is what says whether it is a current one."""
    out: dict[str, list[str]] = {}
    for rel, text, is_adr in _documents(docs, SUBDIRS):
        if text is None:
            continue
        anchor = _header(text, is_adr)[0]
        if anchor is not None:
            out.setdefault(anchor, []).append(rel)
    return out


def name_problem(nodes: list, slug: str) -> str | None:
    """Why `slug` cannot name a node, or None when it is a current, settled node slug. G1 and G3.
    ⛔ A NEW value is checked against the CURRENT slugs; `resolve` only words the refusal."""
    if slug in check_features.current_slugs(nodes):
        if any(n.slug == slug and n.proposed for n in nodes):
            return (f"`{slug}` is a proposed name awaiting the owner's pick — it cannot anchor a "
                    f"document until it is settled (spec §2.7)")
        return None
    renamed = check_features.resolve(nodes, slug)
    if renamed is not None:
        return f"`{slug}` is a former name — it was renamed to `{renamed}` in docs/{FEATURES_REL}"
    return f"`{slug}` is not a node in docs/{FEATURES_REL}"


def _depends_roots(data: dict) -> list[tuple[str, str]]:
    """(item, root) for every entry of the data file's `depends` — the root is the value's second string. PURE."""
    return [(item, v[1]) for item, v in data["depends"].items()]


def audit(
    docs: pathlib.Path,
    nodes: list,
    subdirs: tuple[str, ...] = SUBDIRS,
    cutoff: str = CUTOFF,
    floor: int = FLOOR,
    data: dict | None = None,
) -> list[str]:
    """Findings; empty means the constraint holds. PURE apart from reading `docs`."""
    problems: list[str] = []

    known_adrs = {p.name[:4] for p in (docs / ADR_SUB).glob("[0-9][0-9][0-9][0-9]-*.md")}
    with_header = 0

    for rel, text, is_adr in _documents(docs, subdirs):
        if text is None:
            problems.append(f"CANNOT RUN — no directory at {rel}")
            continue
        anchor, adrs, has_goal = _header(text, is_adr)

        if anchor is not None and (why := name_problem(nodes, anchor)):  # G1, any date, ADRs too
            problems.append(f"{rel} claims anchor {why}")
        if is_adr:
            continue  # an ADR is read for G1 only

        dated = DATED.match(rel.rsplit("/", 1)[1])
        required = bool(dated) and dated.group(1) >= cutoff
        if anchor is None:
            if required and dated:  # R1
                problems.append(
                    f"{rel} is dated {dated.group(1)} (>= {cutoff}) and declares no Anchor — "
                    f"name a node of docs/{FEATURES_REL}"
                )
            continue

        if not has_goal:  # R1
            problems.append(f"{rel} declares an Anchor but no Goal line")
        else:
            with_header += 1

        for n in adrs:  # R3
            if n not in known_adrs:
                problems.append(f"{rel} cites ADR-{n}, which has no file in docs/adr/")

    data = data or {"roots": {}, "depends": {}}
    for key in data["roots"]:  # G3
        if why := name_problem(nodes, key):
            problems.append(f"docs/backlog-page.json roots key {why} — one vocabulary, not two")

    for item, root in _depends_roots(data):  # G3
        # Two lines on purpose: "the slug check skipped" and "isdigit again" need distinct mutation anchors.
        is_row = ROW_NUMBER.fullmatch(root) is not None
        if not is_row and (why := name_problem(nodes, root)):
            problems.append(f"docs/backlog-page.json depends #{item} root {why} — a root is a row "
                            f"number or a current node slug")

    if with_header < floor:  # R6
        problems.append(
            f"only {with_header} documents carry a valid anchor header, below the floor of {floor} "
            f"— a header was deleted, or FLOOR is wrong"
        )

    return problems


# ------------------------------------------------------------------ self-test
TREE = """# Feature map
## PRODUCT
### alpha
state: built
for: A thing.
was: old-alpha

### quiet
state: built
for: A node no document names.

### fresh
for: A name awaiting the owner's pick.
proposed: 2026-11-23 10:00
"""
HDR = "# T\n\n> **Anchor:** `alpha` — **ADR:** 0001\n> **Goal:** A goal.\n"


def _nodes(tree: str = TREE) -> list:
    nodes, problems = check_features.parse_features(tree)
    assert nodes and not problems, problems
    return nodes


def _adr(header_line: int, slug: str, h2: bool = True) -> str:
    """An ADR whose `Anchor:` header sits on line `header_line` (1-based); with `h2`, a `## ` heading
    follows it and a second header BELOW that heading, which must never be read."""
    lines = (["---", "status: accepted", "---", "", "# ADR"] + [""] * 40)[:header_line - 1]
    lines += [f"> **Anchor:** `{slug}` — **ADR:** none", "", "Context."]
    if h2:
        lines += ["## Decision", "", "> **Anchor:** `below-the-heading` — **ADR:** none"]
    return "\n".join(lines) + "\n"


def _tree(tmp: pathlib.Path, files: dict[str, str],
          adrs: tuple[str, ...] = ("0001-a.md",)) -> pathlib.Path:
    docs = tmp / "docs"
    for rel, body in files.items():
        p = docs / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
    for sub in SUBDIRS:  # the audit requires both directories to exist
        (docs / sub).mkdir(parents=True, exist_ok=True)
    (docs / ADR_SUB).mkdir(parents=True, exist_ok=True)
    for a in adrs:
        (docs / ADR_SUB / a).write_text("---\nstatus: accepted\n---\n")
    return docs


def _report_case(label: str, ok: bool, got, want, tally: list) -> None:
    """One case of the suite: whether it passed goes into `tally`, and its line is printed.
    ⛔ `[FAIL] {label}: got … want …` IS A CONTRACT with check-plan-code.py, which attributes a killed mutation from
    lines STARTING WITH "[FAIL] " via `.strip()[7:].rsplit(": got ", 1)[0]`. A `✗` is invisible to it, so every
    mutation aimed here would redden the suite UNATTRIBUTABLY."""
    tally.append(ok)
    print(f"  ok     {label}" if ok else f"  [FAIL] {label}: got {got!r} want {want!r}")


def _end_suite(tally: list, not_run: int) -> int:
    """Print the total of the cases that RAN; the suite's exit code, with `not_run` cases that did not."""
    import fixture_git
    print(f"\n{sum(tally)}/{len(tally)} self-test cases passed")
    return fixture_git.suite_rc(sum(tally), len(tally), not_run)


SHIPPED_CASE = "G3 reads the shipped data file at docs/backlog-page.json, and it holds roots and depends"


def _shipped_case(root: pathlib.Path, data: pathlib.Path, check_eq, not_run) -> None:
    """The one case whose point is this repository's own data file: NOT RUN in any other project, which is one that holds
    no `fixture_git.SOURCE_MARKER`; that file alone decides, not the data file."""
    import fixture_git
    if not fixture_git.is_source_repository(root):
        not_run(SHIPPED_CASE, f"{root.name} is not this repository (it holds no {fixture_git.SOURCE_MARKER})")
        return
    try:
        got = data.relative_to(root).as_posix(), sorted(read_data(data))
    except Exception as e:  # noqa: BLE001 — a raise is this case's `got`, never the suite's end (r2 CL2-M1: any raise)
        got = f"RAISED {type(e).__name__}: {e}"
    check_eq(SHIPPED_CASE, got, ("docs/backlog-page.json", ["depends", "roots"]))


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import fixture_git
    tally: list[bool] = []

    def report(label: str, ok: bool, got, want) -> None:
        _report_case(label, ok, got, want, tally)

    def check(label: str, got: list[str], want: bool, needle: str = "") -> None:
        report(label, (len(got) > 0) == want and (not needle or any(needle in g for g in got)), got, want)

    def check_eq(label: str, got, want) -> None:
        report(label, got == want, got, want)

    def reported(cases, not_run):
        """What a suite of these cases prints, the tally it keeps and its exit code: none of it this suite's. Each line is
        cut at `: got `: in this case's own failure line, the harness would read the last one as the end of the name."""
        import contextlib
        import io
        out, own = io.StringIO(), []
        with contextlib.redirect_stdout(out):
            for label, got, want in cases:
                _report_case(label, got == want, got, want, own)
            rc = _end_suite(own, not_run)
        return [line.split(": got ") for line in out.getvalue().splitlines()], own, rc
    check_eq("explain wave 3 cut N: a passed case prints `  ok     <name>`, a failed one the line it always did, and a suite "
             "with a case NOT RUN and none failed exits 4",
             [reported([("two boats", 2, 2), ("three boats", 2, 3)], 1), reported([("a net", "n", "n")], 1),
              reported([("a net", "n", "n")], 0)],
             [([["  ok     two boats"], ["  [FAIL] three boats", "2 want 3"], [""], ["1/2 self-test cases passed"]], [True, False], 1),
              ([["  ok     a net"], [""], ["1/1 self-test cases passed"]], [True], 4),
              ([["  ok     a net"], [""], ["1/1 self-test cases passed"]], [True], 0)])

    N = _nodes()
    # backlog #731: ONE tokenizer. `parse_header` is strict (well-formed, first ten lines);
    # `anchor_claims` reports every claim in 18 lines, marking which are well formed, in order.
    _bare, _deep = "# T\n\n**Anchor:** `alpha`\n", "# T\n" + "\n" * 11 + "> **Anchor:** `alpha` — **ADR:** none\n"
    check_eq("parse_header is STRICT: a bare line or one on lines 11-18 is no header, unless the window is widened",
             [parse_header(_bare)[0], parse_header(_deep)[0], parse_header(_deep, 13)[0]],
             [None, None, "alpha"])
    check_eq("anchor_claims: bare, short and lines 11-18 are claims, line 19+ is not; a wider window makes it well formed",
             [[(c.slug, c.well_formed) for c in anchor_claims(t, n)]
              for t, n in ((_bare, HEAD_LINES), (_deep, HEAD_LINES), ("# T\n" + "\n" * 18 + _bare, HEAD_LINES),
                           (_deep, 13), ("# T\n" + "\n" * 18 + _deep, 40))],
             [[("alpha", False)], [("alpha", False)], [], [("alpha", True)], [("alpha", True)]])
    _two = ("# T\n**Anchor:** `beta` in prose\n> **Anchor:** `alpha` — **ADR:** 0001, 0002\n"
            "> **Anchor:** `gamma`\n")
    check_eq("anchor_claims: every claim in ORDER, the well-formed one marked with its ADRs, no precedence",
             [(c.line, c.slug, c.well_formed, c.adrs) for c in anchor_claims(_two)],
             [(1, "beta", False, ()), (2, "alpha", True, ("0001", "0002")), (3, "gamma", False, ())])
    check_eq("parse_header reads the LAST well-formed claim and ignores loose ones",
             parse_header(_two + "> **Anchor:** `delta` — **ADR:** none\n")[:2], ("delta", []))
    def _heads(*lines):
        """What is claimed by a document for each of `lines`, as (slug, well formed), its last line with text under it."""
        return [[(c.slug, c.well_formed) for c in anchor_claims(f"# T\n\n{x}\nmore — **ADR:** text\n")] for x in lines]
    check_eq("backlog #1147: a header without the backticks, or without its `ADR:` part, is a claim that is not well formed, a right "
             "one is well formed, and prose after the word `Anchor:` is none",
             [_heads("> **Anchor:** site-pages — **ADR:** none", "> **Anchor:** `site-pages`", "**Anchor:** old-site — **ADR:** 0001"),
              _heads("> **Anchor:** `site-pages` — **ADR:** none", "> **Anchor:** `old-site` — **ADR:** 0001"),
              _heads("**Anchor:** the — page explains the design.", "**Anchor:** none", "**Anchor:** the page", "**Anchor:** none.",
                     "**Anchor:** word")],
             [[[("site-pages", False)], [("site-pages", False)], [("old-site", False)]],
              [[("site-pages", True)], [("old-site", True)]], [[]] * 5])
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)
        S, P, A = "superpowers/specs", "superpowers/plans", ADR_SUB

        d = _tree(tmp / "a", {f"{S}/2026-09-01-x.md": HDR})
        check("clean tree passes", audit(d, N, floor=1), False)

        # R1
        d = _tree(tmp / "b", {f"{S}/2026-09-01-x.md": "# T\n\nno header\n"})
        check("R1 new doc without a header caught", audit(d, N, floor=0), True, "declares no Anchor")

        d = _tree(tmp / "c", {f"{S}/2026-01-01-old.md": "# T\n\nno header\n",
                              f"{S}/2026-09-01-x.md": HDR})
        check("R1 OLD doc without a header is fine", audit(d, N, floor=1), False)

        d = _tree(tmp / "d", {f"{S}/2026-09-01-x.md": "# T\n\n> **Anchor:** `alpha` — **ADR:** 0001\n"})
        check("R1 anchor without a goal caught", audit(d, N, floor=0), True, "no Goal line")

        d = _tree(tmp / "e", {f"{S}/x.md": "# T\n\nundated, no header\n", f"{S}/2026-09-01-y.md": HDR})
        check("R1 undated file is not required", audit(d, N, floor=1), False)

        body = "# T\n" + "\n" * 12 + "> **Anchor:** `alpha` — **ADR:** 0001\n> **Goal:** g.\n"
        d = _tree(tmp / "f", {f"{S}/2026-09-01-x.md": body})
        check("R1 header below the fold does not count", audit(d, N, floor=0), True, "declares no Anchor")

        # G1
        d = _tree(tmp / "g1", {f"{S}/2026-09-01-x.md": HDR, f"{P}/2026-09-02-x.md": HDR,
                               f"{A}/0002-b.md": _adr(8, "alpha")})
        check_eq("G1: a current slug passes in a spec, a plan and an ADR",
                 (audit(d, N, floor=2), anchored_slugs(d)),
                 ([], {"alpha": [f"docs/{S}/2026-09-01-x.md", f"docs/{P}/2026-09-02-x.md",
                                 f"docs/{A}/0002-b.md"]}))

        d = _tree(tmp / "g2", {f"{S}/2026-09-01-x.md": HDR.replace("`alpha`", "`old-alpha`"),
                               f"{A}/0002-b.md": _adr(8, "old-alpha")})
        check_eq("G1: a was: slug fails and names the current slug",
                 sorted(g.split(" claims")[0] for g in audit(d, N, floor=0)
                        if "`old-alpha` is a former name — it was renamed to `alpha`" in g),
                 [f"docs/{A}/0002-b.md", f"docs/{S}/2026-09-01-x.md"])

        d = _tree(tmp / "g3", {f"{S}/2026-09-01-x.md": HDR.replace("`alpha`", "`beta`")})
        check("G1: an unknown slug fails", audit(d, N, floor=0), True, "`beta` is not a node in docs/features.md")
        check("G1: the same slug passes once the tree holds it",
              audit(d, _nodes(TREE + "\n### beta\nstate: built\nfor: B.\n"), floor=0), False)

        d = _tree(tmp / "g4", {f"{S}/2026-09-01-x.md": HDR.replace("`alpha`", "`fresh`")})
        check("G1: a proposed node cannot anchor a document", audit(d, N, floor=0), True,
              "`fresh` is a proposed name")

        d = _tree(tmp / "g5", {f"{A}/{2 + i:04d}-b.md": _adr(line, f"nope-{line}")
                               for i, line in enumerate(range(8, 14))})
        check_eq("G1: ADR headers at lines 8 to 13 are all read",
                 sorted(g.split("`")[1] for g in audit(d, N, floor=0)),
                 sorted(f"nope-{n}" for n in range(8, 14)))

        d = _tree(tmp / "g6", {f"{A}/0002-b.md": _adr(30, "nope-whole", h2=False)})
        check("G1: an ADR with no ## heading is read whole", audit(d, N, floor=0), True, "`nope-whole`")

        d = _tree(tmp / "g7", {f"{A}/0002-b.md": "---\nstatus: accepted\n---\n\n# ADR\n\n## Context\n"})
        check_eq("G1: an ADR without a header is fine", (audit(d, N, floor=0), anchored_slugs(d)), ([], {}))

        d = _tree(tmp / "g8", {f"{S}/2025-01-01-old.md": HDR.replace("`alpha`", "`old-alpha`")})
        check("G1: an old spec with a bad header still fails", audit(d, N, floor=0), True, "renamed to `alpha`")

        d = _tree(tmp / "g9", {f"{S}/2026-09-01-x.md": HDR})
        check("a node with no document is fine", audit(d, N, floor=1), False)

        # R3
        # The needle is the BARE number. check-docs.py scans every script for `\bADR-(\d{4})\b` and
        # reads any such literal as a real, dangling decision reference — so the prefixed form must
        # not appear anywhere in this file, including in a comment explaining why. Measured twice on
        # 2026-08-24: once in the assertion, then again in the comment written to explain the first.
        d = _tree(tmp / "h", {f"{S}/2026-09-01-x.md": HDR.replace("0001\n", "0001, 0042\n")})
        check("R3 dangling ADR caught", audit(d, N, floor=0), True, "0042")

        d = _tree(tmp / "i", {f"{S}/2026-09-01-x.md": HDR.replace("**ADR:** 0001", "**ADR:** none")})
        check("R3 'none' is legal", audit(d, N, floor=1), False)

        # G3 — over the data file's `roots` and `depends` (plan Task 9, cut F′)
        d = _tree(tmp / "k", {f"{S}/2026-09-01-x.md": HDR})
        check("G3: a ROOTS key must be a current slug",
              audit(d, N, floor=1, data={"roots": {"old-alpha": {}}, "depends": {}}), True, "renamed to `alpha`")
        check("G3: a ROOTS key that is a current slug passes",
              audit(d, N, floor=1, data={"roots": {"alpha": {}}, "depends": {}}), False)

        def dep(root):
            return {"roots": {}, "depends": {"19": ["survives", "alpha", "x"], "20": ["blocked-by", "19", ""],
                                             "21": ["dissolved-by", root, ""]}}
        tail = " — a root is a row number or a current node slug"
        check_eq("G3: a DEPENDS root must be a row or a current slug",
                 [audit(d, N, floor=1, data=dep(r)) for r in ("alpha", "old-alpha", "beta")],
                 [[], ["docs/backlog-page.json depends #21 root `old-alpha` is a former name — it was renamed "
                       "to `alpha` in docs/features.md" + tail],
                  ["docs/backlog-page.json depends #21 root `beta` is not a node in docs/features.md" + tail]])

        # G3 through `main`, over a tree and a data file written here (plan Task 9 behaviours 1-3).
        def run_main(data_obj, write=True):
            import contextlib
            import io
            import json
            docs = _tree(tmp / f"m{len(list(tmp.iterdir()))}", {"features.md": TREE, f"{S}/2026-09-01-x.md": HDR})
            data = docs / "backlog-page.json"
            if write:
                data.write_text(json.dumps(data_obj))
            g, saved = globals(), (globals()["DOCS"], globals().get("DATA"), sys.argv)
            g["DOCS"], g["DATA"], sys.argv = docs, data, sys.argv[:1]   # argv[0] only: main reads no flag
            out = io.StringIO()
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    rc = main()
            except Exception as e:  # noqa: BLE001 — r2 CL2-M1: a raise is the calling case's `got`, never the suite's end
                rc = f"RAISED {type(e).__name__}: {e}"
            finally:
                g["DOCS"], g["DATA"], sys.argv = saved
            return rc, out.getvalue()

        def g3_named():
            rc, out = run_main({"roots": {"alpha": {}, "w2-stale-root": {}},
                                "depends": {"19": ["survives", "alpha", ""], "21": ["survives", "w2-stale-dep", ""]}})
            return rc, "`w2-stale-root`" in out, "`w2-stale-dep`" in out
        check_eq("behaviour 1: a stale roots key and a stale depends root planted in the data file are each refused "
                 "by name through main", g3_named(), (1, True, True))

        def cannot_run(data_obj, needle, write=True):
            rc, out = run_main(data_obj, write)
            line = next((ln for ln in out.splitlines() if ln.startswith("CANNOT RUN")), "")
            return rc, "backlog-page.json" in line and needle in line
        check_eq("behaviour 2: a data file without depends, or without roots, is rc 2 CANNOT RUN naming the key",
                 [cannot_run({"roots": {"alpha": {}}}, "depends"), cannot_run({"depends": {}}, "roots")],
                 [(2, True), (2, True)])
        check_eq("behaviour 3: no data file is rc 2 CANNOT RUN naming it as missing",
                 cannot_run(None, "missing", write=False), (2, True))

        # R6
        d = _tree(tmp / "l", {f"{S}/2026-09-01-x.md": HDR, f"{A}/0002-b.md": _adr(8, "alpha")})
        check("R6 floor breach caught (an ADR header never counts)", audit(d, N, floor=2), True,
              "below the floor")

        # the tree itself
        readable = []
        for name, body in (("missing", None), ("malformed", "## T\n### x\nfor: x.\nproposed: 2026-11-24\n"),
                           ("empty", "# Feature map\n"), ("good", TREE)):
            p = tmp / f"features-{name}.md"
            if body is not None:
                p.write_text(body)
            try:
                read_tree(p)
                readable.append(name)
            except TreeUnreadable:
                pass
        check_eq("the tree unreadable is CANNOT RUN", readable, ["good"])

        # plan Task 9: G3's data file, read with json.load
        bad = {"not JSON": "{", "a list": "[]", "a depends value of length 2": '{"roots": {}, "depends": {"1": ["a", "b"]}}',
               "roots a list": '{"roots": [], "depends": {}}', "good": '{"roots": {"alpha": {}}, "depends": {}, "x": 1}'}
        read = {}
        for name, body in bad.items():
            p = tmp / "data.json"
            p.write_text(body)
            try:
                read[name] = sorted(read_data(p))
            except DataUnreadable as e:
                read[name] = "data.json" in str(e)
            except Exception as e:  # noqa: BLE001 — r2 CL2-M1: a raise is this case's `got`, never the suite's end
                read[name] = f"RAISED {type(e).__name__}: {e}"
        check_eq("read_data: each malformed file is DataUnreadable naming the file; a good one yields only its two keys",
                 read, {"not JSON": True, "a list": True, "a depends value of length 2": True, "roots a list": True,
                        "good": ["depends", "roots"]})

        # r1 CX-M2: a depends key is an ASCII decimal row number written canonically, never `isdigit`.
        def key_refused(key):
            """`main` over a data file with one depends entry keyed `key`: (rc, ONE line names the data file,
            `depends`, the key and a negation). A raise is this case's `got`, never the suite's end."""
            try:
                rc, out = run_main({"roots": {}, "depends": {key: ["survives", "alpha", ""]}})
            except Exception as e:  # noqa: BLE001
                return f"RAISED {type(e).__name__}: {e}"
            line = next((ln for ln in out.splitlines() if ln.startswith("CANNOT RUN")), "")
            return rc, all(w in line for w in ("backlog-page.json", "depends", repr(key), "no "))
        check_eq("r1 CX-M2: a depends key that is not an ASCII decimal row number is rc 2 CANNOT RUN naming it",
                 [key_refused(k) for k in ("\u00b2", "\u0663", "+3", "03")], [(2, True)] * 4)
        def g3_reached(root):
            """(no CANNOT RUN, `root` named as a G3 finding) for `main` over a depends entry keyed "3" onto `root`.
            By output, never rc: the one-document tree is below R6's floor, so `main` is rc 1 either way."""
            _rc, out = run_main({"roots": {}, "depends": {"3": ["survives", root, ""]}})
            return "CANNOT RUN" not in out, f"depends #3 root `{root}`" in out
        check_eq("r1 CX-M2: a canonical depends key, \"3\", still reaches G3: a current root passes, a stale one is named",
                 [g3_reached("alpha"), g3_reached("w2-x")], [(True, False), (True, True)])
        check_eq("r1 CX-M2: a depends ROOT is a row number only in ASCII decimal: a \"\u00b2\" or \"\u0663\" root is "
                 "judged as a slug, so refused",
                 [len(audit(d, N, floor=1, data={"roots": {}, "depends": {"19": ["blocked-by", r, ""]}}))
                  for r in ("19", "\u00b2", "\u0663")], [0, 1, 1])

        # r1 CL-L3: the verdict comes from the data file G3 is handed, never from this repository's own file.
        def reflects(root):
            """The G3 findings `main` prints over a data file whose one roots key is `root` (by output: the
            one-document tree is below R6's floor, so rc is 1 either way). A raise inside `main` is the result."""
            rc, out = run_main({"roots": {root: {}}, "depends": {}})
            if isinstance(rc, str):
                return rc
            return [ln.strip() for ln in out.splitlines() if "roots key" in ln]
        check_eq("r1 CL-L3: G3 takes its roots from the data file it is handed: a planted root this repository's file "
                 "lacks is judged",
                 [reflects("alpha"), reflects("w2-temp-only-root")],
                 [[], ["✗ docs/backlog-page.json roots key `w2-temp-only-root` is not a node in docs/features.md — "
                       "one vocabulary, not two"]])

        # r2 CL2-M1: a raise inside `main` is the calling case's `got`, never the suite's end — so the "old location"
        # mutation, whose read of the generator's literal raises once plan Task 10 deletes it, stays attributed.
        def raise_in_main():
            """(run_main's rc, reflects' result) while `read_data` raises AttributeError; an escaped raise is named."""
            def _gone(_path):
                raise AttributeError("module 'gen_backlog_page' has no attribute 'ROOTS'")
            g, saved_read = globals(), globals()["read_data"]
            g["read_data"] = _gone
            try:
                return run_main({"roots": {}, "depends": {}})[0], reflects("alpha")
            except Exception as e:  # noqa: BLE001
                return f"ESCAPED {type(e).__name__}"
            finally:
                g["read_data"] = saved_read
        check_eq("r2 CL2-M1: a raise inside main is recorded as the case's result (run_main and reflects), never the "
                 "suite's end", raise_in_main(),
                 ("RAISED AttributeError: module 'gen_backlog_page' has no attribute 'ROOTS'",
                  "RAISED AttributeError: module 'gen_backlog_page' has no attribute 'ROOTS'"))

    def shipped_in(name: str, *files: str) -> tuple:
        """In a project named `name` that holds `files`: (the case's name and whether it passed, if it ran), and (the name
        said to be NOT RUN and whether the reason names the project, if it did not)."""
        ran, skipped = [], []
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td) / name
            for rel in files:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text('{"roots": {}, "depends": {}}')
            _shipped_case(root, root / "docs" / "backlog-page.json", lambda label, got, want: ran.append((label, got == want)),
                          lambda label, why: skipped.append((label, f"{name} is not this repository" in why)))
        return ran, skipped
    _marker, _file = fixture_git.SOURCE_MARKER, "docs/backlog-page.json"
    _g3 = "G3 reads the shipped data file at docs/backlog-page.json, and it holds roots and depends"
    check_eq("explain wave 3 cut N: outside this repository the case on the shipped data file is NOT RUN, by its whole name, with "
             "a data file there or without; in this repository it runs, and fails when the file is gone",
             [shipped_in("harbour"), shipped_in("orchard", _file), shipped_in("here", _marker, _file), shipped_in("bare", _marker)],
             [([], [(_g3, True)]), ([], [(_g3, True)]), ([(_g3, True)], []), ([(_g3, False)], [])])
    _shipped_case(ROOT, DATA, check_eq, fixture_git.not_run)
    _src = pathlib.Path(__file__).read_text()
    _body = _src[:_src.index("\ndef self_test()")] + _src[_src.index("\ndef main()"):]
    check_eq("behaviour 9: outside the suite nothing names gen-backlog-page or a literal parser — G3 needs no generator",
             ("gen-backlog-page" in _body, "ROOTS_KEY" in _body, "DEPENDS_ROOT" in _body), (False, False, False))

    return _end_suite(tally, fixture_git.report_not_run())


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()

    if not DOCS.is_dir():
        print(f"CANNOT RUN — no docs directory at {DOCS}. Treat this as NOT RUN.", file=sys.stderr)
        return 2

    try:
        data = read_data(DATA)
    except DataUnreadable as e:
        print(f"CANNOT RUN — {e}, so G3 cannot be checked. Treat this as NOT RUN.", file=sys.stderr)
        return 2

    try:
        nodes = read_tree(DOCS / FEATURES_REL)
    except TreeUnreadable as e:
        print(f"CANNOT RUN — {e}, so no anchor can be judged. Treat this as NOT RUN.", file=sys.stderr)
        return 2

    problems = audit(DOCS, nodes, data=data)
    if problems:
        print(f"FAILED — {len(problems)} anchor problem(s):\n")
        for p in problems:
            print(f"  ✗ {p}")
        print(f"\nThe names are docs/{FEATURES_REL}; the decision is docs/adr/0016-*.md.")
        return 1

    anchored = anchored_slugs(DOCS)
    adr_headers = sum(1 for paths in anchored.values() for p in paths if p.startswith(f"docs/{ADR_SUB}/"))
    print(f"anchors: {sum(map(len, anchored.values()))} headers name {len(anchored)} nodes of "
          f"docs/{FEATURES_REL}; {adr_headers} ADR headers read; every spec/plan dated >= {CUTOFF} "
          f"declares one; floor {FLOOR} held")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
