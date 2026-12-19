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

Usage:
    python3 scripts/check-plan-task-order.py [PLAN.md ...]     # default: the slice A plan
    python3 scripts/check-plan-task-order.py --self-test       # 25 cases

LETTERED TASKS (2026-12-19). A plan amended in place inserts `### Task 5b:` between Task 5 and Task 6.
The heading pattern once read digits only, so a lettered heading matched nothing: its body folded
into the task above it, and only that task's first Interfaces block was parsed — a lettered task's
Consumes was never checked, and the run still printed a pass (review explain-wave2-plan-amend1 r1,
both halves). A task is now keyed `(number, letter)`, so 5 < 5b < 5c < 6.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PLANS = [ROOT / "docs/superpowers/plans/2026-08-24-corrections-in-cloud-slice-a.md"]

# Words that may precede the identifier inside a backtick span: `class Foo extends Error`.
_LEADING_KEYWORDS = ("export", "declare", "readonly", "const", "let", "class", "interface", "type", "function", "enum", "async")
_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# A bare file NAME with no directory (`page_markup.py`). Measured 2026-12-19: once lettered tasks were parsed,
# `2026-12-12-explainer-subject-backlinks.md` reported "Task 1 consumes `page_markup`, produced only by Task 2b" —
# Task 1 wrote "(all in `page_markup.py`)", a file, and the lowercase-prose rule keeps `page_markup` (it has `_`).
# ⚠ The case below names a file that does NOT exist (`some_helper.py`): a quoted real stem in this file's STRINGS is
# read by check-plan-code's import closure as a load, and pulled this script into docs/backlog.md's reader pin.
# ⟳ 2026-12-19, review explain-wave2-plan-amend1 r2 (Codex MEDIUM): the skip is taken ONLY for a name that is a file
# the repository already tracks (`known_files`, basenames from `git ls-files`). A file-shaped span is also a valid
# dotted symbol (`service_api.json`): skipping every one hid "Task 1 consumes `service_api`, produced only by
# Task 2", which origin/master reports. A name that is not yet a file is read exactly as before the skip existed.
# Bound: a span whose name IS a tracked file but that the plan meant as a symbol is still skipped.
_FILE_NAME = re.compile(r"[\w.-]+\.(?:py|pyi|ts|tsx|js|mjs|cjs|json|jsonl|md|sql|sh|ya?ml|toml|txt|html|css)")


def identifiers_in(line: str, known_files: frozenset[str] = frozenset()) -> set[str]:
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
        if _FILE_NAME.fullmatch(span) and span in known_files:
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


# A task heading: a number and an optional lower-case letter (`### Task 5b:`), which orders after its number.
_TASK_HEAD = re.compile(r"^### Task (\d+)([a-z]?):", re.M)


def task_key(number: str | int, letter: str = "") -> tuple[int, str]:
    """`(5, "")` < `(5, "b")` < `(5, "c")` < `(6, "")`: a lettered task runs after its number, before the next."""
    return int(number), letter


def task_label(key) -> str:
    """`(5, "b")` -> `5b`; a bare int (the self-test's hand-built dicts) prints as itself."""
    return f"{key[0]}{key[1]}" if isinstance(key, tuple) else str(key)


def parse_plan(text: str, known_files: frozenset[str] = frozenset()) -> tuple[dict[tuple[int, str], set[str]], dict[tuple[int, str], set[str]]]:
    """-> (produces, consumes), each {task key: {symbol}}; the key is `task_key`'s. `known_files`: see `_FILE_NAME`."""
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
                consumes.setdefault(num, set()).update(identifiers_in(line, known_files))
            elif mode == "produces":
                produces.setdefault(num, set()).update(identifiers_in(line, known_files))

    return produces, consumes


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


def repo_file_names() -> frozenset[str]:
    """The basename of every file the repository tracks: a file-shaped span names no symbol only if it is one."""
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError) as exc:  # pragma: no cover
        print(f"CANNOT RUN: git ls-files failed ({exc}). TREAT THIS AS NOT RUN.", file=sys.stderr)
        raise SystemExit(2)
    names = frozenset(line.rsplit("/", 1)[-1] for line in out.splitlines() if line)
    if not names:
        print("CANNOT RUN: git ls-files listed no file. TREAT THIS AS NOT RUN.", file=sys.stderr)
        raise SystemExit(2)
    return names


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


def check(paths: list[Path]) -> int:
    preexisting = repo_exports()
    known_files = repo_file_names()
    failed = False
    for path in paths:
        if not path.exists():
            print(f"CANNOT RUN: plan not found at {path}. TREAT THIS AS NOT RUN.", file=sys.stderr)
            return 2
        produces, consumes = parse_plan(path.read_text(), known_files)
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
    case("a bare file name with an underscore names no symbol, and a call on that module still does",
         identifiers_in("(all in `some_helper.py`)", frozenset({"some_helper.py"})) == set()
         and identifiers_in("`some_helper.subject(content)`", frozenset({"some_helper.py"})) == {"some_helper"})
    # ⟳ 2026-12-19, review explain-wave2-plan-amend1 r2 (Codex MEDIUM): the skip once took EVERY file-shaped
    # span, so a dotted symbol no file is named after hid a forward reference origin/master reports. Codex's plan:
    dotted = ("### Task 1: A\n\n**Interfaces:**\n- Consumes:\n  - `service_api.json`\n- Produces: nothing.\n\n"
              "### Task 2: B\n\n**Interfaces:**\n- Consumes: nothing.\n- Produces:\n  - `service_api`\n")
    dp, dc = parse_plan(dotted, frozenset({"some_helper.py"}))
    case("a file-shaped span no tracked file is named after is still a symbol: its forward reference is reported",
         forward_refs(dp, dc, preexisting=set())
         == ["FORWARD REFERENCE: Task 1 consumes `service_api`, produced only by Task 2"])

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
    sys.exit(check(plans))
