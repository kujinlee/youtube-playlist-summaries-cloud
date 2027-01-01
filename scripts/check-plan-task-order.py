#!/usr/bin/env python3
"""Fail if a plan task Consumes a symbol that only a LATER task Produces.

Reads a plan's `### Task N:` blocks (and lettered ones, `### Task 5b:`) and their `- Consumes:` / `- Produces:` bullets and answers one
question: **is anything used before it exists?** That is the question three reviewers got wrong on
the slice A plan — the coordinator found `T3 -> T4`, one reviewer found `T10 -> T4`, and the
Post-Plan Gate found `T8 -> T11` and `T7 -> T8`. A convention catches what you read; a script
catches what is there.

Deliberately NOT a general dependency solver.

WHAT IT CANNOT SEE — stated, not assumed:
  * It compares identifiers in **Interfaces** blocks only. A SQL object named only inside a code
    fence (migration 0026's RPC, for example) is invisible to it. A green run is NOT coverage of
    SQL dependencies.
  * It cannot see a SEMANTIC ordering constraint. `T3 -> T4` and `T10 -> T4` are real and are NOT
    detected here: T4 arms a mechanism that T3 and T10 make safe, and neither produces a symbol T4
    consumes. Those live in the plan's "Hard ordering constraints" section and in the task list's
    blockedBy edges. **This script covers the compile-order half of the graph and nothing else.**
  * A symbol that already exists in the repo is not a forward reference even when a later task
    changes it — a task may consume `fixSummary`'s CURRENT signature while a later task rewrites it.
    Pre-existence is checked against the working tree, so the answer moves as the tree does.
  * The order of the tasks is the order of their KEYS, not of their headings in the file. A plan that puts Task 9
    between Task 5 and Task 6 is read as 5, 6, 9, and nothing is said about it.
  * A heading is seen as a task's only when `Task` is its first word and the number comes next. `### 5b: ...`,
    `### Step 3:`, `### Task No. 2:`, `### DONE Task 5b:` and `### Tasks 5b:` are not: their interfaces are lost, or
    read as those of the task above.
  * A code fence that is never closed hides what follows it: a task heading there in a spelling the check cannot read,
    or the interfaces under one, is not reported.

WHAT IT REPORTS WRONGLY: a bare file name in backticks is read as a symbol. `page_markup.py` in a Consumes reads as
`page_markup`, and is a false forward reference when a later task produces that name. Write the path with its
folder (`scripts/page_markup.py`), which names no symbol.

WHAT IT REFUSES ALTHOUGH THE PLAN IS SOUND: a heading that begins with `Task` and a number, is no task, and has
interfaces in its text, which runs to the next task heading. Two shapes: `#### Task 5 context` above Task 5's own
interfaces, and a closing `## Task 5 review` that mentions `**Interfaces:**`. Word that heading another way
(`#### Context of Task 5`, `## Review of Task 5`).

CANNOT RUN (exit 2): no plan file, no Interfaces block, or task headings that cannot be trusted (`heading_faults`).

Usage:
    python3 scripts/check-plan-task-order.py [PLAN.md ...]     # default: the slice A plan
    python3 scripts/check-plan-task-order.py --self-test       # 38 cases

LETTERED TASKS (2026-12-19). A plan amended in place inserts `### Task 5b:` between Task 5 and Task 6.
The heading pattern once read digits only, so a lettered heading matched nothing: its body folded
into the task above it, and only that task's first Interfaces block was parsed — a lettered task's
Consumes was never checked, and the run still printed a pass (review explain-wave2-plan-amend1 r1,
both halves). A task is now keyed `(number, letter)`, so 5 < 5b < 5c < 6.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PLANS = [ROOT / "docs/superpowers/plans/2026-08-24-corrections-in-cloud-slice-a.md"]

# Words that may precede the identifier inside a backtick span: `class Foo extends Error`.
_LEADING_KEYWORDS = ("export", "declare", "readonly", "const", "let", "class", "interface", "type", "function", "enum", "async")
_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def identifiers_in(line: str) -> set[str]:
    """Every symbol NAMED by a backtick span on this line.

    Takes the leading identifier of each span after stripping declaration keywords, so a full
    signature (`function assertStructurePreserved(before: string): void`) yields the same symbol a
    bare mention (`assertStructurePreserved`) does. The plan's own draft required the whole span to
    be a bare identifier, which would have silently seen nothing in most blocks.
    """
    found: set[str] = set()
    for span in re.findall(r"`([^`]+)`", line):
        span = span.strip()
        # A file path or a file:line citation names no symbol.
        if "/" in span or re.match(r"^[\w.-]+\.\w+:\d", span):
            continue
        tokens = span.split()
        while tokens and tokens[0] in _LEADING_KEYWORDS:
            tokens.pop(0)
        if not tokens:
            continue
        m = _IDENT_RE.match(tokens[0])
        if not m:
            continue  # a type literal like `{ numeral: string }` names nothing
        name = m.group(0)
        if name in _LEADING_KEYWORDS:
            continue
        # A bare, all-lowercase word in backticks is almost always PROSE, not a module-level
        # symbol: the plan writes "a required third `opts` argument" and "status is `ok`". Measured
        # 2026-08-24 — both produced a false forward reference on the first real run. Keep such a
        # word only when the span shows it being declared or called. This errs toward silence on
        # lowercase paren-less symbols, which is the cheaper error for a ratchet nobody re-reads.
        rest = tokens[0][m.end():]
        looks_declared = bool(rest[:1] in ("(", "<", ":", "=")) or len(tokens) > 1
        if name.islower() and "_" not in name and not looks_declared:
            continue
        found.add(name)
    return found


def _work_lines():
    """`gen-work-lines.py`, which holds the one task-heading pattern (it ships with `goal-tree.py`, which reads it too)."""
    spec = importlib.util.spec_from_file_location("_gwl_task_head", Path(__file__).resolve().parent / "gen-work-lines.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# A task heading: a number and an optional lower-case letter (`### Task 5b:`), which orders after its number.
_WORK_LINES = _work_lines()
_TASK_HEAD = _WORK_LINES.TASK_HEAD
# A heading whose first word is `Task`, with a number next, at any level. `## Task ordering` names no task. Not seen as
# a task's: `### Task No. 2`, a word before `Task` (`### DONE Task 5b`), `### Tasks 5b`.
_TASK_LIKE = re.compile(r"^ {0,3}#{1,6}[^\w\n]*task[^\w\n]*\d", re.I)
# Interfaces under a heading: the line `parse_plan` looks for, or a bullet it would read as part of the task above.
_INTERFACES = re.compile(r"\*\*Interfaces:\*\*|^- (?:Consumes|Produces)", re.M)


def task_key(number: str | int, letter: str = "") -> tuple[int, str]:
    """`(5, "")` < `(5, "b")` < `(5, "c")` < `(6, "")`: a lettered task runs after its number, before the next."""
    return int(number), letter


def task_label(key) -> str:
    """`(5, "b")` -> `5b`; a bare int (the self-test's hand-built dicts) prints as itself."""
    return f"{key[0]}{key[1]}" if isinstance(key, tuple) else str(key)


def parse_plan(text: str) -> tuple[dict[tuple[int, str], set[str]], dict[tuple[int, str], set[str]]]:
    """-> (produces, consumes), each {task key: {symbol}}; the key is `task_key`'s."""
    blocks = _TASK_HEAD.split(text)[1:]
    tasks = [(task_key(blocks[i], blocks[i + 1]), blocks[i + 2]) for i in range(0, len(blocks), 3)]

    produces: dict[tuple[int, str], set[str]] = {}
    consumes: dict[tuple[int, str], set[str]] = {}

    for num, body in tasks:
        if "**Interfaces:**" not in body:
            continue
        block = body.split("**Interfaces:**", 1)[1].split("- [ ]", 1)[0]
        mode: str | None = None
        for line in block.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            top_level_bullet = line.startswith("- ")
            if top_level_bullet:
                # A new top-level bullet always re-decides the mode: `- Produces:`,
                # `- Consumes:`, or something else entirely (T4's `- **Unchanged, deliberately:**`,
                # which must NOT count as a Produces).
                if stripped.startswith("- Consumes"):
                    mode = "consumes"
                elif stripped.startswith("- Produces"):
                    mode = "produces"
                else:
                    mode = None
            elif not line.startswith(" "):
                # Un-indented prose after the bullets ends the interfaces list.
                mode = None
            if mode == "consumes":
                consumes.setdefault(num, set()).update(identifiers_in(line))
            elif mode == "produces":
                produces.setdefault(num, set()).update(identifiers_in(line))

    return produces, consumes


def heading_faults(text: str) -> list[str]:
    """Why the task headings of a plan cannot be trusted, one sentence each; empty when they can.

    Two faults. A task key that two headings carry: `parse_plan` joins their interfaces, and a forward reference
    between the two is lost. A task heading in a spelling `parse_plan` cannot read (`### Task 5B:`, `#### Task 5.1:`)
    with interfaces under it: they are lost, or read as those of the task above. Without interfaces it is a part of
    that task, and no fault.

    A repeat inside a code fence counts, because `parse_plan` reads it as a task too. An unreadable heading there does
    not; nor do interfaces there, and no heading there ends the text of an unreadable one.
    """
    lines = text.split("\n")
    prose = _WORK_LINES.unfenced(text).split("\n")
    at: dict[tuple[int, str], list[str]] = {}
    unreadable: list[int] = []
    starts = [n for n, line in enumerate(prose) if _TASK_LIKE.match(line)]  # the readable headings match it too
    for n, line in enumerate(lines):
        head = _TASK_HEAD.match(line)
        if head:
            at.setdefault(task_key(head.group(1), head.group(2)), []).append(f"line {n + 1} `{line.strip()}`")
        elif _TASK_LIKE.match(prose[n]):
            unreadable.append(n)
    faults = [f"Task {task_label(key)} has {len(where)} headings, whose interfaces would be read as one task's: "
              f"{', '.join(where)}" for key, where in at.items() if len(where) > 1]
    for n in unreadable:
        end = min((s for s in starts if s > n), default=len(lines))
        if _INTERFACES.search("\n".join(prose[n:end])):
            faults.append(f"line {n + 1} `{lines[n].strip()}` names a task in a spelling this check cannot read, so the "
                          f"interfaces under it would be lost or read as another task's; write it `### Task N:` or "
                          f"`### Task Nb:`")
    return faults


def repo_exports() -> set[str]:
    """Symbols already exported by the working tree. A task may consume one of these even if a
    later task rewrites it — changing a function is not a forward reference to it."""
    try:
        out = subprocess.run(
            ["git", "grep", "-hoE", r"export (async function|function|const|class|interface|type|enum) [A-Za-z_][A-Za-z0-9_]*",
             "--", "lib", "app", "components", "worker", "scripts"],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        ).stdout
    except (OSError, subprocess.SubprocessError) as exc:  # pragma: no cover
        print(f"CANNOT RUN: git grep failed ({exc}). TREAT THIS AS NOT RUN.", file=sys.stderr)
        raise SystemExit(2)
    return {line.split()[-1] for line in out.splitlines() if line.split()}


def forward_refs(produces, consumes, preexisting: set[str]) -> list[str]:
    problems = []
    for num in sorted(consumes):
        for sym in sorted(consumes[num]):
            if sym in preexisting:
                continue
            owners = [t for t, p in produces.items() if sym in p]
            if owners and all(t > num for t in owners):
                problems.append(
                    f"FORWARD REFERENCE: Task {task_label(num)} consumes `{sym}`, produced only by "
                    f"Task {task_label(min(owners))}"
                )
    return problems


def check(paths: list[Path], preexisting: set[str]) -> int:
    failed = False
    for path in paths:
        if not path.exists():
            print(f"CANNOT RUN: plan not found at {path}. TREAT THIS AS NOT RUN.", file=sys.stderr)
            return 2
        text = path.read_text()
        produces, consumes = parse_plan(text)
        faults = heading_faults(text)
        if faults:
            for f in faults:
                print(f"CANNOT RUN: {path.name}: {f}. TREAT THIS AS NOT RUN.", file=sys.stderr)
            return 2
        if not produces and not consumes:
            print(f"CANNOT RUN: no Interfaces blocks parsed from {path.name} — the plan's shape "
                  f"changed or the parser is broken. TREAT THIS AS NOT RUN.", file=sys.stderr)
            return 2
        problems = forward_refs(produces, consumes, preexisting)
        for p in problems:
            print(f"{path.name}: {p}")
        failed = failed or bool(problems)
        print(f"{path.name}: {len(produces)} tasks produce, {len(consumes)} consume — "
              f"{'❌ forward reference(s) found' if problems else '✅ no forward references'}")
    return 1 if failed else 0


# --------------------------------------------------------------------------------------------
# Self-test. A ratchet that has never been seen to fail is a ratchet nobody has tested.
# --------------------------------------------------------------------------------------------

def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    cases: list[tuple[str, bool]] = []

    def case(name: str, ok: bool) -> None:
        cases.append((name, ok))
        print(f"  PASS  {name}" if ok else f"  [FAIL] {name}: got {ok!r} want {True!r}")

    # -- identifiers_in ------------------------------------------------------------------------
    case("full signature yields the symbol",
         identifiers_in("- Produces: `function applyCorrection(x: In): Promise<Out>`") == {"applyCorrection"})
    case("declaration keywords stripped",
         identifiers_in("  - `class StructuralValidationError extends Error`") == {"StructuralValidationError"})
    case("bare identifier still works", identifiers_in("`MAX_CORRECTIONS_CHARS`") == {"MAX_CORRECTIONS_CHARS"})
    case("file paths name no symbol", identifiers_in("from `lib/html-doc/parse.ts`") == set())
    case("file:line citations name no symbol", identifiers_in("at `parse.ts:42`") == set())
    case("type literals name no symbol", identifiers_in("`{ numeral: string | null }`") == set())
    case("a bare lowercase prose word is not a symbol",
         identifiers_in("a required third `opts` argument; status is `ok`") == set())
    case("a lowercase symbol shown being called IS a symbol",
         identifiers_in("`promote(key)`") == {"promote"})
    # ⟳ 2026-09-07 — MEASURED, not read: the two cases above pass with their OWN guards deleted.
    # `lib/html-doc/parse.ts` and `parse.ts:42` are both stopped by the lowercase-prose rule below,
    # so the `"/" in span` test and the file:line regex were each named by a case that could not
    # fail. They only bite when the first segment is CAPITALISED, which no fixture used:
    # without them, `MyModule/index.ts` yields `MyModule` and `Parse.ts:42` yields `Parse`.
    case("a path whose first segment is CAPITALISED still names no symbol",
         identifiers_in("see `MyModule/index.ts`") == set())
    case("a citation whose file is CAPITALISED still names no symbol",
         identifiers_in("at `Parse.ts:42`") == set())

    # -- parse_plan ----------------------------------------------------------------------------
    plan = """
### Task 1: A

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `function alpha(): void`
  - `type Beta = 'x' | 'y'`
  - `const Gamma = 1`

Prose sitting directly after a LIVE Produces block, mentioning `OmegaProse`.

- [ ] **Step 1**

### Task 2: B

**Interfaces:**
- Consumes:
  - `alpha(): void` from Task 1.
  - `zeta(): void` from Task 3.
- Produces:
  - `function delta(): void`
- **Unchanged, deliberately:** `Epsilon`. Do not touch it.

Some prose mentioning `Omega` that is not an interface at all.

- [ ] **Step 1**

### Task 3: C

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `function zeta(): void`

- [ ] **Step 1**
"""
    produces, consumes = parse_plan(plan)
    # The plan's own draft dropped every sub-bullet after the first: `produces_open` was recomputed
    # per line, so only the line immediately following `- Produces:` was captured.
    case("all Produces sub-bullets captured, not just the first",
         produces.get(task_key(1)) == {"alpha", "Beta", "Gamma"})
    case("Consumes sub-bullets captured", consumes.get(task_key(2)) == {"alpha", "zeta"})
    case("a non-Produces top-level bullet is not a Produces",
         "Epsilon" not in produces.get(task_key(2), set()))
    case("un-indented prose ends the block", "Omega" not in produces.get(task_key(2), set())
         and "Omega" not in consumes.get(task_key(2), set()))
    # ⟳ 2026-09-07 — MEASURED: the case above passes with the prose branch DELETED. In Task 2 the
    # `- **Unchanged, deliberately:**` bullet already reset the mode one line earlier, so `omega`
    # was never reachable and the branch it is named for was never exercised. Task 1 now puts
    # prose directly after a LIVE `- Produces:`, which is the only shape that tests it.
    case("un-indented prose ends a LIVE Produces block",
         "OmegaProse" not in produces.get(task_key(1), set()))

    refs = forward_refs(produces, consumes, preexisting=set())
    case("forward reference detected",
         refs == ["FORWARD REFERENCE: Task 2 consumes `zeta`, produced only by Task 3"])
    case("backward reference is fine", not any("alpha" in r for r in refs))
    case("a symbol that already exists in the repo is not a forward reference",
         forward_refs(produces, consumes, preexisting={"zeta"}) == [])
    # ⟳ 2026-09-07 — MEASURED: `all(t > num for t in owners)` was UNFALSIFIABLE. Every symbol in
    # the fixture above has exactly ONE producer, and with one owner `all` and `any` agree, as do
    # `>` and `>=`. The rule is "produced ONLY later" — both halves of that need a case.
    case("a symbol produced both EARLIER and later is not a forward reference",
         forward_refs({1: {"X"}, 3: {"X"}}, {2: {"X"}}, preexisting=set()) == [])
    case("a task consuming what it also produces is not a forward reference",
         forward_refs({2: {"Y"}}, {2: {"Y"}}, preexisting=set()) == [])

    # -- lettered tasks (2026-12-19, review explain-wave2-plan-amend1 r1) ------------------------
    # Under the digits-only heading `### Task 5b:` matched nothing, so 5b's Interfaces folded into
    # Task 5's body behind Task 5's own block and were never read: this forward reference was silent.
    lettered = """
### Task 5: A

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `function fiveThing(): void`

### Task 5b: B

**Interfaces:**
- Consumes:
  - `sixThing(): void` from Task 6.
- Produces:
  - `function fiveBThing(): void`

### Task 5c: C

**Interfaces:**
- Consumes:
  - `fiveBThing(): void` from Task 5b.
- Produces:
  - `function fiveCThing(): void`

### Task 6: D

**Interfaces:**
- Consumes:
  - `fiveCThing(): void` from Task 5c.
- Produces:
  - `function sixThing(): void`
"""
    lp, lc = parse_plan(lettered)
    case("a lettered task is its own task: Task 5b consuming what only Task 6 produces is refused",
         forward_refs(lp, lc, preexisting=set())
         == ["FORWARD REFERENCE: Task 5b consumes `sixThing`, produced only by Task 6"])
    case("lettered tasks order 5 < 5b < 5c < 6",
         sorted([task_key(6), task_key(5, "c"), task_key(5), task_key(5, "b")])
         == [task_key(5), task_key(5, "b"), task_key(5, "c"), task_key(6)]
         and sorted(lp) == [task_key(5), task_key(5, "b"), task_key(5, "c"), task_key(6)])

    # -- headings (backlog #1006) --------------------------------------------------------------
    def two_tasks(first: str, second: str) -> str:
        """A plan whose first heading consumes `lateThing` and whose second produces it."""
        return (f"{first}\n\n**Interfaces:**\n- Consumes: `lateThing(): void`\n\n- [ ] **Step 1**\n\n"
                f"{second}\n\n**Interfaces:**\n- Produces: `lateThing(): void`\n\n- [ ] **Step 1**\n")

    def said(call) -> tuple[int, str]:
        """(exit code, everything printed) of a call that prints."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = call()
        return code, out.getvalue()

    case("backlog #1006: a repeated task key is a fault that names both headings and their lines",
         [heading_faults(two_tasks("### Task 5b: one", "### Task 5b: two")),
          heading_faults(two_tasks("### Task 7: one", "### Task 07: two"))]
         == [["Task 5b has 2 headings, whose interfaces would be read as one task's: "
              "line 1 `### Task 5b: one`, line 8 `### Task 5b: two`"],
             ["Task 7 has 2 headings, whose interfaces would be read as one task's: "
              "line 1 `### Task 7: one`, line 8 `### Task 07: two`"]])
    case("backlog #1006: a number and its lettered task are two keys, not a repeat",
         heading_faults(two_tasks("### Task 5: one", "### Task 5b: two")) == [])
    odd = ("### Task 5B: one", "### Task 5.1: one", "### Task 5ab: one", "### Task 5b - one", "## Task 5b: one",
           "#### Task 5b: one", "### Task 5 b: one", "###  Task 5b: one", "### task 5b: one", "   ### Task 5b: one",
           "### **Task 5b:** one", "###Task 5b: one")
    case("backlog #1007: a task heading in a spelling the parser cannot read is a fault when interfaces stand under it",
         [heading_faults("### Task 5: zero\n\n" + two_tasks(h, "### Task 6: two")) for h in odd]
         == [[f"line 3 `{h.strip()}` names a task in a spelling this check cannot read, so the interfaces under it "
              f"would be lost or read as another task's; write it `### Task N:` or `### Task Nb:`"] for h in odd])
    case("backlog #1007: a Consumes or Produces bullet with no Interfaces line counts as interfaces",
         [len(heading_faults(f"### Task 5: a\n\n#### Task 5.1: b\n\n- {word}: `lateThing(): void`\n"))
          for word in ("Consumes", "Produces", "Renames")] == [1, 1, 0])
    case("backlog #1007: a part of a task with no interfaces of its own is no fault",
         heading_faults("### Task 3: a\n\n**Interfaces:**\n- Produces: `lateThing(): void`\n\n"
                        "#### Task 3a - the signature alone\n\n- [ ] **Step 1**\n") == [])
    case("backlog #1007: the interfaces of the next task are not those of the part above it",
         heading_faults("#### Task 3b - the hoist\n\n- [ ] **Step 1**\n\n"
                        "### Task 4: next\n\n**Interfaces:**\n- Produces: `lateThing(): void`\n") == [])
    case("backlog #1007: a prose heading that begins with Task is no task heading",
         [heading_faults(two_tasks(h, "### Task 6: two"))
          for h in ("## Task ordering and why", "## Task list (12), with the gate for each", "## Tasks")] == [[], [], []])
    case("backlog #1007: a line inside a code fence is no unreadable heading, and the same line outside one is",
         [len(heading_faults(f"{fence}\n# Task 11's premises\n{fence}\n\n**Interfaces:**\n"
                             f"- Produces: `lateThing(): void`\n")) for fence in ("```", "")] == [0, 1])
    part, consumed = "### Task 5: a\n\n#### Task 5b - b\n\n", "**Interfaces:**\n- Consumes: `lateThing(): void`\n"
    case("backlog #1007: a task heading quoted in a code fence does not end the text of the unreadable heading above it",
         [[f.split(" names a task")[0] for f in heading_faults(f"{part}{quoted}\n\n{consumed}")]
          for quoted in ("```\n### Task 8: example\n```", "### Task 8: real")] == [["line 3 `#### Task 5b - b`"], []])
    case("backlog #1007: interfaces quoted in a code fence are not those of the part above it, and the same text outside one is",
         [len(heading_faults(f"{part}{fence}\n{consumed}{fence}\n")) for fence in ("```", "")] == [0, 1])
    with tempfile.TemporaryDirectory() as tmp:
        twice, once = Path(tmp) / "twice.md", Path(tmp) / "once.md"
        twice.write_text(two_tasks("### Task 5b: one", "### Task 5b: two"), encoding="utf-8")
        once.write_text(two_tasks("### Task 5b: one", "### Task 5c: two"), encoding="utf-8")
        code, out = said(lambda: check([twice], set()))
        case("backlog #1006: a plan with a repeated task key is CANNOT RUN, and nothing says it has no forward reference",
             (code, out.startswith("CANNOT RUN: twice.md: Task 5b has 2 headings"), "no forward references" in out)
             == (2, True, False))
        code, out = said(lambda: check([once], {"otherThing"}))
        known, _ = said(lambda: check([once], {"lateThing"}))
        case("backlog #1006: the same plan with two keys is judged: refused, and passed once the repository has the symbol",
             (code, "FORWARD REFERENCE: Task 5b consumes `lateThing`, produced only by Task 5c" in out, known)
             == (1, True, 0))

        def judged(text: str) -> tuple[int, str]:
            plan_file = Path(tmp) / "plan.md"
            plan_file.write_text(text, encoding="utf-8")
            return said(lambda: check([plan_file], set()))

        case("backlog #1006: a repeated task key is named with its lines in a plan that has no interfaces",
             judged("### Task 5: one\n\n### Task 5: two\n")
             == (2, "CANNOT RUN: plan.md: Task 5 has 2 headings, whose interfaces would be read as one task's: "
                    "line 1 `### Task 5: one`, line 3 `### Task 5: two`. TREAT THIS AS NOT RUN.\n"))
        code, out = judged(two_tasks("## Task 1: one", "## Task 2: two"))
        case("backlog #1007: a plan in which no task heading can be read is refused with each heading and its line",
             (code, [line.split(" names a task")[0] for line in out.splitlines()])
             == (2, ["CANNOT RUN: plan.md: line 1 `## Task 1: one`", "CANNOT RUN: plan.md: line 8 `## Task 2: two`"]))
        case("a plan with no interfaces and no heading fault is CANNOT RUN, in the general sentence",
             [judged(f"{head}\n\nNo interfaces here.\n") for head in ("### Task 1: A", "## Task 1: A")]
             == [(2, "CANNOT RUN: no Interfaces blocks parsed from plan.md — the plan's shape changed or the parser is "
                     "broken. TREAT THIS AS NOT RUN.\n")] * 2)

    # -- fail-closed ---------------------------------------------------------------------------
    empty_p, empty_c = parse_plan("### Task 1: A\n\nNo interfaces block here.\n")
    case("a plan with no Interfaces block parses to nothing (caller must fail closed)",
         empty_p == {} and empty_c == {})

    passed = sum(1 for _, ok in cases if ok)
    print(f"\n{passed}/{len(cases)} self-test cases passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    if "--self-test" in args:
        sys.exit(_self_test())
    plans = [Path(a) for a in args] or DEFAULT_PLANS
    sys.exit(check(plans, repo_exports()))
