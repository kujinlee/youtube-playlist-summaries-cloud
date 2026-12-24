# Explain plugin, wave 1 — implementation plan (slices S1–S7)

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

<!-- lands-as: explain wave 1 -->

**Status:** 🟠 current — DRAFT plan, written 2026-11-29 from the approved spec
`docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md` (owner approved 2026-11-29, 21:05–21:10 PST,
with §8's answers Q1-A1, Q2-A, Q3-A, Q4-A, Q7-A, Q8-A). Phase 2: dual adversarial review to convergence or the
round cap (`docs/review-method.md` §0 Q4c) before any task is dispatched. Nothing is built.

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax. Read the spec section each task
> names before writing anything; this plan argues from the spec and does not restate it.

**Goal:** The 8 wave-1 components can be copied into a second git repository, and there a person can compose an
explain page, serve it and read it, with nothing else from this repository present (spec §2).

**Architecture:** The server stops naming anything it uses only when installed. The page tables move to the
runner (`regen-pages.py`), the runner's name moves to a registration file shipped with the runner, the serve
copy's code moves into the server, and the hook's four cases move to a script shipped with the hook (spec §5).
Two instruments prove it: a component-graph closure command (done item 1) and a `--closure` subset mode over a
materialised tree (done item 2). Both read one declaration of the set. A third script holds every measured
target as a named, re-runnable case, red until the slice that owns it.

**Tech Stack:** Python 3 standard library only; each script's own `--self-test`; mutation manifests under
`scripts/mutations/`; JSON data under `docs/marketplace/`; `scripts/mkt_isolate.py` for the acceptance world.

**Spec:** `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md` — executors read both. ADR:
`docs/adr/0015-*`. Backlog #762 (this plan's Task 1).

---

## Global Constraints

- **The spec's decisions are closed** (§8). A task that seems to need a different answer STOPS and notifies; it
  does not choose. The points the spec left open are listed in *Choices the spec left open*; each is marked
  there as this plan's choice, and a reviewer may overturn it.
- **No target or figure of the spec changes.** The targets are: `skill-explain-topic` 22 components / 15.75 h →
  **8 / 4.25 h**; `explainer-serve` 20 / 14.75 h → **6 / 3.25 h**; `gen-features-page` 20 / 14.75 h →
  **9 / 6.25 h**; `regen-pages` 20 / 14.75 h → 19 / 14.25 h; `brief-compose` stays 3 / 1.5 h; `goal-tree` is not
  touched (13 / 9.25 h; cut C is wave 4's, spec §8 Q2).
- **A cut removes no feature.** In this repository every response of the server and every page is what it is
  today (spec §5). FAILS IF, for every slice: any `--self-test` this plan touches exits non-zero in this
  repository, or any `python3 scripts/check-*` step of `.github/workflows/ci.yml` is red.
- **Slice order is S1 → S2 → S3 → S4 → S5 → S6 → S7**, one pull request per slice, each cut from a fresh
  `origin/master` after the previous slice merged. S4 touches no file S2 or S3 touches except
  `docs/marketplace/*.json` and `.github/workflows/ci.yml`; it may be BUILT in parallel in its own worktree and
  is merged in order. A DRAFT pull request is opened at each slice's start so CI runs the selected mutation sweep.
- **An edge is gone only when the name is gone from the file's text** (spec §5). An existence check, a comment
  and a docstring all keep the edge. After every edit to `explainer-serve.py` or `gen-features-page.py`, run the
  closure command of Task 1; do not reason about it.
- **Every script edit is a two-file edit** with `scripts/mutations/<stem>.json`. Every manifest entry's `file`
  is its own manifest's script (measured 2026-11-29: 6,964 entries, 0 exceptions), so code that moves between
  scripts takes its mutations to the destination's manifest, with a case of the destination's suite that goes
  red. After any edit, run the all-manifest anchor resolve before pushing.
- **A self-test failure line keeps the shape `[FAIL] <case name>: …`**, and the last line stays the summary
  `N/M … passed`; the mutation harness and `check-selftest-counts.py` parse both.
- **rc 2 is CANNOT RUN and is treated as NOT RUN, never as a gate firing** (spec §6). rc 4 is NOT RUN cases
  (Task 8). This repository requires rc 0 of every self-test.
- **Never the owner's home, never `~/explainers`, never port 7391.** Every tree, server and world a case builds
  lives under a temporary directory, with `HOME`, `EXPLAINER_SERVE_ROOT` and `EXPLAINER_SERVE_PORT` pointing
  inside it and a port the case found free.
- **No fixture or case quotes the owner's words.** Fixture pages carry invented text.
- **Cite code by symbol, never by line number**, in code comments, commit messages and review documents.
- **Every agent run is recorded when it ends**: a line in `docs/marketplace/spend-log.md` (Task 12 gives the
  table) with start and end clock times from `date`, in the slice's own pull request. A run with no line cannot
  be summed (spec §7).
- **Backlog and roadmap ticks ride the slice's own pull request.** Never read anything under `.claude/plans/`.

### Wiring pins — owed by every task that edits a self-tested script

- The script's declared case count (its docstring line, read by `scripts/check-selftest-counts.py --changed`).
- Its manifest, re-resolved: every anchor occurs exactly once, every `expect` names a case that exists.
- `python3 scripts/check-plan-code.py --mutate . --only <script>` green for each script the task edits.
- `python3 scripts/check-shipping-sets.py --self-test`, `--map docs/marketplace/components.json` and
  `--closure docs/marketplace/shipping-sets.json` whenever a file is added, moved or renamed.
- `python3 scripts/check-ratchet-contract.py` whenever a `check-*` script is added.

### The standard per-task footer — every task's last step cites it

Written once here and cited by each task as **"Footer"**, so the twelve tasks cannot drift apart. It is
`docs/process-checklists.md` → *Per-Task Checklist* applied to this plan; where the two differ, the checklist wins.

1. **Track.** At the task's start, `TaskCreate` one item per line of the Per-Task Checklist; `TaskUpdate` each to
   `completed` as it is done, never in a batch. A skipped line stays open.
2. **The behaviours table's adversarial review, when the checklist requires it — BEFORE any test is written.**
   The checklist's words (`docs/process-checklists.md` → *Behaviors adversarial review (conditional)*): "After
   enumerating behaviors and before writing tests, run Codex adversarial review of the behaviors table when the
   task has any of: >8 behaviors, SSE/async state machine, multiple error paths, or concurrent interactions. Skip
   for simple rendering, pure data transforms, or single-function tasks." Run it with
   `python3 scripts/codex-review.py --prompt-file <file> --review-id explain-w1-task<N>-behaviours-r1-codex --out
   "$(mktemp -d)/r.md"`, asking whether the table is wrong, missing a row, or underspecified; fold its findings
   into the table before the red step.
   - **⟳ r3 fold — the id and the gap line.** The id is `<subject>-r<N>-<writer>` with the subject
     `explain-w1-task<N>-behaviours` and round 1: the wrapper refuses an id with no round (`codex-review.py`,
     `review_identity`; the block below runs every id this footer prescribes through it).
   - This review has ONE half by the checklist's own words, so the subject needs a stated gap or
     `check-review-rounds.py` fails it (measured on a copy: rc 1, "only codex — claude neither ran nor recorded a
     `REVIEW GAP:` line"; rc for that subject clean once the file below exists). The Codex half cannot carry the
     line, because the wrapper files Codex's final message and Codex writes no file. So the coordinator writes
     `docs/reviews/coordinator/explain-w1-task<N>-behaviours-r1-coordinator.md` in the same commit as the filed
     Codex half. It holds the line
     `REVIEW GAP: claude — the behaviours-table review is Codex-only (docs/process-checklists.md)` and one line
     per finding with its disposition (folded into the table / rejected, with the evidence).
   - A second pass over the same table, if one is run, is `-r2-` with its own coordinator file and the same line.

   This plan's reading of the conditions, which the executor re-checks
   against the table as it stands when the task starts (a table that grew past 8 rows qualifies):

   | Task | Rows | Qualifies by | Review? |
   |---|---|---|---|
   | 1 | 18 | >8 behaviours; multiple error paths (rc 1 / rc 2 / refusals) | **yes** |
   | 2 | 6 | concurrent interactions (the moved serve-copy lock and its wait) | **yes** |
   | 3 | 13 | >8 behaviours; multiple error paths; a registration changing while the server runs | **yes** |
   | 8 | 7 | multiple error paths (rc 4, rc 2, the control's CANNOT RUN) | **yes** |
   | 10 | 8 | multiple error paths (a missing root, a file, an empty root) | **yes** |
   | 11 | 12 | >8 behaviours; multiple error paths; a server's lifecycle inside one record | **yes** |
   | 4, 5, 6, 7, 9, 12 | 3–6 | none of the four: fixture rewrites, a case move, one mode, two documentation rows | skip |

3. **Red first.** The task's Enumerated Behaviors table is the contract. Its red step is run and its failure is
   read for the RIGHT reason before any implementation; for a documentation task (7, 12) the red step is the
   re-derivation script run before the row exists, and it must report the row absent.
4. **Review, both halves, per task.** Commit first, then:
   - Claude half: a NEW subagent (`superpowers:requesting-code-review`, adversarial mandate) writes
     `docs/reviews/claude/explain-w1-task<N>-r<k>-claude.md`; its verdict is recorded with
     `scripts/record-review-verdict.py` before any fold edit.
   - Codex half: `python3 scripts/codex-review.py --prompt-file <file> --review-id explain-w1-task<N>-r<k>-codex
     --out "$(mktemp -d)/r.md"`; it is filed under `docs/reviews/codex/`. Codex unavailable → the Claude
     adversarial fallback of `docs/plugins.md`, with the gap written in the round document.
   - Round topology and the cap are `docs/review-method.md`'s: both halves in round 1, one half per round after
     (a `REVIEW GAP: <half> — alternation` line for the other), from round 4 only a BLOCKER is folded.
   - Each fold is a NEW subagent; it writes `docs/reviews/coordinator/explain-w1-task<N>-r<k>-coordinator.md`
     with every finding's disposition. `python3 scripts/check-review-rounds.py` exits 0 before the push.
5. **Address** every BLOCKER and MAJOR; re-run the task's suites; commit with explicit paths and `git commit -F`.
6. **Record the run** in `docs/marketplace/spend-log.md` (Global Constraints, last-but-one bullet).

**The footer's ids, as code (r3 fold).** Every review id above is run through the two scripts that judge it. A
fold that changes an id in this footer re-runs this block first; an id written here and not in the block is a
defect of the fold.

```python
# The footer's review ids, through the two scripts that judge them. Run from a repository root:
import importlib.util, sys
sys.path.insert(0, "scripts")
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod; spec.loader.exec_module(mod); return mod
wrapper = load("codex_review", "scripts/codex-review.py"); rounds = load("check_review_rounds", "scripts/check-review-rounds.py")
for n in (1, 2, 3, 8, 10, 11):
    task = f"explain-w1-task{n}"
    assert wrapper.review_identity(f"{task}-behaviours-r1-codex")[0] == "codex"         # footer step 2
    assert rounds.parse(f"{task}-behaviours-r1-codex.md") == (f"{task}-behaviours", 1, "codex")
    assert rounds.parse(f"{task}-behaviours-r1-coordinator.md") == (f"{task}-behaviours", 1, "coordinator")
    assert wrapper.review_identity(f"{task}-behaviours-codex")[0] is None               # the id round 2 wrote: refused
for n in range(1, 13):
    task = f"explain-w1-task{n}"
    assert wrapper.review_identity(f"{task}-r1-codex")[0] == "codex"                    # footer step 4
    assert rounds.parse(f"{task}-r1-claude.md") == (task, 1, "claude")
    assert rounds.parse(f"{task}-r1-coordinator.md") == (task, 1, "coordinator")
gap = "REVIEW GAP: claude — the behaviours-table review is Codex-only (docs/process-checklists.md)"
assert rounds.GAP.search(gap)
print("footer ids: ok")
```

---

## Review Focus

Inputs the spec implies and no FAILS IF of the spec names, most likely to bite first. Each has its case in the
task named.

1. **A registration file that is malformed rather than wrong**: not JSON, a JSON list, an extra key, a runner
   name with a `/` or `..`, a name not ending `.py`, an empty file. Expected: the start refuses, rc 2, one
   `FAIL:` line naming `scripts/explainer-pages.json` and the reason; no traceback (Task 3).
2. **A runner whose table is not all bare script names**, or whose marker is assigned something other than the
   literal `True`, or is assigned inside a function. Expected: refused the same way; the runner's code is never
   executed to find out (Task 3).
3. **A registration that appears or changes while the server runs.** Expected: the running server keeps the
   tables it started with; a restart reads the new file. `--stop` and `--status` work throughout (Task 3).
4. **`EXPLAINER_SERVE_ROOT` set to a directory that does not exist, or to a file.** Expected: `brief-compose.py`
   refuses with a sentence naming the path and the variable, as the server does (Task 10).
5. **A first page composed where no page has a tray.** Expected: the refusal names the seed page and the exact
   `--source` argument to pass; following it produces a page with `id="qbox"` (Task 10).
6. **A self-test where every case is NOT RUN.** Expected: rc 2 (nothing ran), never rc 4 (Task 8).

---

## Slice map

| Slice | Branch | Tasks | What merges | Outward-facing? |
|---|---|---|---|---|
| S1 | `explain-w1-s1-instruments` | 1 | The set's declaration, the closure command, and every target as a named case (red ones not yet required) | no |
| S2 | `explain-w1-s2-serve-copy` | 2 | The serve copy's code lives in the server; nothing a reader sees changes | no |
| S3 | `explain-w1-s3-registration` | 3, 4 | Registration, the three Refresh states, the trust rule, the suite's own fixture registration (cut A done) | no |
| S4 | `explain-w1-s4-hook-cases` | 5 | The hook's cases ship with the hook (cut D done) | no |
| S5 | `explain-w1-s5-gate` | 6, 7 | The `--closure` subset gate in CI; the cuts' row in the spend log | no |
| S6 | `explain-w1-s6-fresh-repo` | 8, 9, 10 | rc 4, self-built fixtures, a per-project page root and a seed tray | no |
| S7 | `explain-w1-s7-acceptance` | 11, 12 | The acceptance run's record; the component row; roadmap and backlog ticks | no (see *Human steps*) |

**Why this order keeps master green.** S1 lands the red targets as cases of a script whose CI step requires
only the targets that are met today; a target that turns green must be added to the required list in the same
pull request (Task 1, behaviour 14), so the list can only grow. S2 is a move with no behaviour change. S3 and S4
each turn their own targets green. S5 needs S3 (the subset has 5 gaps until the tables leave the server). S6
needs S3 (the server's suite must already run without the generators). S7 needs everything.

## File map

| File | Created or changed by | Responsibility after wave 1 |
|---|---|---|
| `scripts/check-shipping-sets.py` | 1, 6 | + `subsets` in the map; `--component-closure`; `--closure … --subset` |
| `docs/marketplace/components.json` | 1, 3, 5 | + `subsets.explain-wave-1`; two new files join two components; one exclusion |
| `docs/marketplace/shipping-sets.json` | 3, 5 | the two new files join the `comprehensibility` declaration |
| `scripts/check-explain-wave1.py` (new) | 1, 6, 11 | every measured target as a case; the acceptance run |
| `scripts/explainer-serve.py` | 2, 3, 4, 8, 9 | serve copy's code; `register_pages`; no page table, no runner name |
| `scripts/regen-pages.py` | 2, 3 | owns the page tables and the marker; binds the serve copy from the server |
| `scripts/explainer-pages.json` (new) | 3 | `{"runner": "regen-pages.py"}`; ships in the `regen-pages` component |
| `scripts/check-regen-features-hook.py` (new) | 5 | the hook's four cases; ships in `hook-regen-features-page` |
| `scripts/gen-features-page.py` | 5 | no longer names the hook |
| `scripts/fixture_git.py` | 8 | + the one rule for a suite's rc |
| `scripts/check-plan-code.py`, `scripts/check-selftest-counts.py` | 8 | read rc 4 as "not every case ran" |
| `scripts/ask_answerer.py`, `scripts/brief-compose.py` | 8, 9, 10 | self-built fixtures; rc 4; one page-root rule |
| `.agents/skills/explain-topic/seed-page.html` (new) | 10 | the first page's tray source |
| `.agents/skills/shared/explainer-delivery.md`, `.agents/skills/explain-topic/SKILL.md` | 10 | the per-project root, in words |
| `docs/marketplace/spend-log.md`, `docs/roadmap-to-launch.md`, `docs/backlog.md` | 7, 12, every slice | the record |
| `scripts/mutations/{check-shipping-sets,explainer-serve,regen-pages,gen-features-page,fixture_git,check-plan-code,ask_answerer,brief-compose}.json` | as each task says | bindings follow the code |
| `scripts/mutations/{check-explain-wave1,check-regen-features-hook}.json` (new) | 1, 5 | new scripts are mutated |

---

## Slice S1 — the instruments

### Task 1: Backlog #762 — the measuring command, and the prototype's behaviour as failing cases

Spec §2 (done items 1 and 2), §5 (*FAILS IF*), §9. Two deliverables, one task, because backlog #762 asks for
both in the plan's first task: **Part A** the committed command, **Part B** the cases.

**Files:**
- Modify: `scripts/check-shipping-sets.py` (`load_map`, `ComponentMap`, `main`; new `file_edges`,
  `component_closure`, `component_closure_main`)
- Modify: `docs/marketplace/components.json` (`subsets`; one `exclusions` entry for the new script, the way
  `scripts/mkt_isolate.py` is accounted for)
- Create: `scripts/check-explain-wave1.py`, `scripts/mutations/check-explain-wave1.json`
- Modify: `scripts/mutations/check-shipping-sets.json`, `.github/workflows/ci.yml`
- Modify: `docs/backlog.md` (row 762), `docs/roadmap-to-launch.md` (a wave-1 block with one checkbox per slice)

**Mutation manifests touched:** `check-shipping-sets.json` (new entries, below); `check-explain-wave1.json` (new).

**Interfaces — Part A (produces):**

The declaration, in `docs/marketplace/components.json`, beside `components`:

```json
{"subsets": {"explain-wave-1": {"package": "comprehensibility", "components": [
  "skill-explain-topic", "contract-explainer-delivery", "explainer-serve", "ask-answerer",
  "brief-compose", "page-chrome", "page-markup", "fixture-git"]}}}
```

- `load_map` refuses (`Refused`): `subsets` not an object; a subset with no `package` that is a key of
  `packages`; `components` not a non-empty list of distinct ids; an id that is no component, or a component of
  another package that does not list this package in `shared_with`. `ComponentMap` gains a last field
  `subsets: dict`, default `{}`.
- `file_edges(root: Path, rel: str) -> set[str]` and `component_closure(m: ComponentMap, start: str, root: Path)
  -> set[str]`, as below. They call `exec_edges` and `read_tokens`; they add no pattern of their own.
- CLI: `python3 scripts/check-shipping-sets.py --component-closure <map> <component> (--subset <name> |
  --expect <id,id,…>) [--inventory <path>]`. `--inventory` defaults to `docs/marketplace/inventory.json`
  beside the map.
- Output, in this order: one line `outside: <id>` for each component the closure reaches and the expected set
  lacks, sorted; one line `missing: <id>` for each expected id the closure does not reach, sorted; then exactly
  one summary line `<component>: <N> components, <H> h next-project, <P> h public` (hours printed with `%g`,
  summed from each row's `cost.next_project_hours` and `cost.public_bar_hours`).
- rc **0** only when there is no `outside:` and no `missing:` line; **1** otherwise; **2** with a line beginning
  `CANNOT RUN` for an unreadable map or inventory, an unknown component or subset, or a reached component with
  no inventory row.

The algorithm (spec §9, first bullet). This block was run on the tree of `0deb12c5`; see *Self-review notes*:

```python
def file_edges(root, rel):
    """One file's edges: what it executes or loads, plus, for Markdown, what it reads under SOURCE_SKILLS."""
    out = set(exec_edges(root, rel))
    if rel.endswith(".md"):
        here = os.path.dirname(rel)
        for tok in read_tokens((root / rel).read_text(errors="replace")):
            p = os.path.normpath(os.path.join(here, tok) if tok.startswith(("./", "../")) else tok)
            if p.startswith(SOURCE_SKILLS) and (root / p).is_file():
                out.add(p)
    return out


def component_closure(m, start, root):
    """Every component reachable from `start`. Reaching one file of a component brings in the whole component."""
    files = {c["id"]: component_files(m, c, root) for c in m.components}
    owner = {f: cid for cid, fs in files.items() for f in fs}
    seen, todo = set(), [start]
    while todo:
        cid = todo.pop()
        if cid in seen:
            continue
        seen.add(cid)
        for f in sorted(files[cid]):
            for e in file_edges(root, f):
                if e in owner and owner[e] not in seen:
                    todo.append(owner[e])
    return seen
```

**Interfaces — Part B (produces):** `scripts/check-explain-wave1.py`.

- `python3 scripts/check-explain-wave1.py --self-test`
- `python3 scripts/check-explain-wave1.py --run [--require <id,id,…|all>] [--only <id,id,…>]`
- One line per target: `MET: <id> — <what was observed>`, `NOT MET: <id> — <what was observed>` or
  `NOT RUN: <id> — <why>`. Last line: `<m> met, <n> not met, <k> not run`.
- rc **0**: every required target is MET and no unrequired target is MET. rc **1**: a required target is NOT
  MET, or an unrequired target is MET (the line then ends `— add it to --require`). rc **2**: a required target
  is NOT RUN. `--only` narrows what is run and never satisfies `--require`.
- Each target is a pair: a **fetch** (builds a tree, starts a server, runs a command, returns an observation as
  plain data) and a **rule** (a pure function, observation → `(met: bool, text: str)`). The self-test drives
  each rule with a met and a not-met observation in ONE case, and drives each fetch against a fixture source
  tree whose `scripts/explainer-serve.py` is a small stand-in the suite writes (it never needs the real
  implementation, so the suite is green before S2).
- Tree builders, used by the fetches and by Task 11:
  `wave1_tree(src: Path, dst: Path, extra: tuple[str, ...] = (), drop: tuple[str, ...] = ()) -> Path` copies the
  files of subset `explain-wave-1` (read with `load_map` and `component_files`, never a list of its own) plus
  `extra`, minus `drop`, at their repository paths, then `git init` and one commit under `fixture_git.env()`;
  `tracked_tree(src, dst, drop=()) -> Path` does the same for every tracked file of `src`'s working tree;
  `served(tree: Path)` is a context manager that starts the tree's server with `HOME`, `EXPLAINER_SERVE_ROOT`
  and `EXPLAINER_SERVE_PORT` inside the tree and stops it on exit; `request(port, method, path, body=None) ->
  (status: int | None, text: str)` sends `Origin` naming the same host and returns `None` when no HTTP response
  arrives within the bound.
- The stand-in runner the fetches write where a runner is needed (`scripts/fixture-runner.py`): the marker,
  a table `{"goals": "gen-goals-page.py"}` and a body that writes a file `runner-started` — its absence is the
  observation "the runner was not started".

**Enumerated Behaviors — the targets.** *Kind* R = red before, green after (must be shown NOT MET on today's
tree in this task's pull request); G = regression guard (MET today, required from this task on). *Slice* is
where the target joins `--require`.

| # | Target id | Kind | Trigger | Expected (MET) | Today | Slice |
|---|---|---|---|---|---|---|
| 1 | `closure-skill` | R | `--component-closure … skill-explain-topic --subset explain-wave-1` | rc 0, summary `skill-explain-topic: 8 components, 4.25 h next-project, 19.75 h public` | rc 1, 14 `outside:` lines, `22 components, 15.75 h` | S3 |
| 2 | `closure-server` | R | same, `explainer-serve --expect explainer-serve,ask-answerer,fixture-git,page-chrome,page-markup,brief-compose` | rc 0, `6 components, 3.25 h next-project` | rc 1, `20 components, 14.75 h` | S3 |
| 3 | `closure-generator` | R | same, `gen-features-page --expect gen-features-page,brief-compose,check-anchors,check-docs,check-features,fixture-git,gen-backlog-page,page-chrome,page-markup` | rc 0, `9 components, 6.25 h next-project`, no line naming `hook-regen-features-page` | rc 1, `20 components` | S4 |
| 4 | `closure-brief-compose` | G | same, `brief-compose --expect brief-compose,page-chrome,fixture-git` | rc 0, `3 components, 1.5 h next-project` | MET | S1 |
| 17 | `closure-runner` | R | same, `regen-pages --expect` the 19: Task 3 Step 3's literal 20 minus `hook-regen-features-page` (spec §5 table, row `regen-pages`) | rc 0, `19 components, 14.25 h next-project` | rc 1, exactly one line `outside: hook-regen-features-page`, `20 components, 14.75 h` | S4 |
| 5 | `get-root` | R | `wave1_tree`; `GET /` | 200 and the page list | no HTTP response | S2 |
| 6 | `refresh-no-registration` | R | `wave1_tree`; `POST /regenerate` `{"page": "goals"}` | **400**; body contains `no page runner is registered` | 500 | S3 |
| 7 | `refresh-generator-absent` | R | `wave1_tree` + registration + stand-in runner, no generator; same request | **404**; first line exactly `not installed: goals — NOT REBUILT.`; no `runner-started` file | NOT MET: today's server never reads the registration, so the request meets target 6's 500 (expected; Step 5 observes it) | S3 |
| 8 | `refresh-unknown-key` | R | tree of 7; `{"page": "../x"}` | **400** whose named legal set is exactly the stand-in's (`goals` alone) | NOT MET: today's 400 names the server's own four keys, not the registered table (expected; Step 5 observes it) | S3 |
| 18 | `refresh-everything-present` | G | `tracked_tree` (this repository, nothing dropped); `POST /regenerate` `{"page": "../x"}` | **400** whose named legal set is exactly `backlog-table, features, goal-tree, goals` (spec §5, Refresh state 3: the set of rebuildable pages is today's). Every response for a valid key is the server's own suite and Task 3's FAILS IF, not this target: a real rebuild needs a remote the tree lacks | MET | S1 |
| 9 | `bad-registration-refuses-start` | R | `wave1_tree` + a registration naming (a) `brief-compose.py`, (b) a file that is absent; start | each: rc **2**, a line beginning `FAIL:` that contains `scripts/explainer-pages.json` | starts, rc 0 | S3 |
| 10 | `stop-under-bad-registration` | R | tree of 7, server started; the registration is then overwritten, once with 9(a) and once with 9(b) (two runs: a non-runner, an absent runner — spec §5 names both); `--status`, then `--stop` | in EACH run: `--status` rc 0; `--stop` rc 0 and the port stops answering | NOT RUN today (no registration exists) | S3 |
| 11 | `generator-suite-without-hook` | R | `tracked_tree` with `.claude/hooks/regen-features-page.sh` dropped; `gen-features-page.py --self-test` | rc 0 | rc 1 | S4 |
| 12 | `hook-suite-without-hook` | R | same tree; `check-regen-features-hook.py --self-test` | rc 1, four `[FAIL]` lines | the script is absent | S4 |
| 13 | `server-suite-wave1-only` | R | `wave1_tree`; `explainer-serve.py --self-test` | **rc 0 with every case run** (spec §5): no `NOT RUN:` line, no `[FAIL]` line, no traceback | rc 1 | S6 (Task 9) |
| 14 | *the ratchet* | — | `--run --require <list>` when a target outside the list is MET | rc 1; that target's line ends `— add it to --require` | — | S1 |
| 16 | `page-root-per-project` | R | `wave1_tree` + the seed page, `HOME` and `EXPLAINER_SERVE_ROOT=<tree>/docs/explainers` inside the tree; compose a two-line fragment with `--source` the seed; start; `GET` it | the page is under `<tree>/docs/explainers`, `GET` 200 with `id="qbox"`, and `<HOME>/explainers` does not exist | added by Task 10, red there first (the composer ignores the variable today) | S6 (Task 10) |
| 15 | *a required target cannot run* | — | `--run --require get-root` where no free port can be found | rc 2; `NOT RUN: get-root — …` | — | S1 |

Rows 17 and 18 were added by the behaviours-table review (`docs/reviews/codex/explain-w1-task1-behaviours-r1-codex.md`,
findings 2 and 1); their numbers are not their order. Targets `subset-gate-closed` and `subset-gate-fires` (done item 2) join in Task 6, which owns their mode; target 16
(Q4-A's replacement, proven) is written by Task 10, which owns the page-root rule.

**On `--stop` and the refusal** (backlog #762 asks for the order): the refusal belongs to the **start path
only**. `main` keeps today's order — `--self-test`, the port error, `--stop`, `--status`, then `start()` — and
`start()` is the only caller that validates the registration. Target 10 is the case; Task 3 implements it.

- [ ] **Step 1 (Part A, red):** add to `check-shipping-sets.py`'s suite, over fixture maps it builds: the
  closure of a component whose `.py` loads another's file; whose `SKILL.md` runs `python3 scripts/x.py`; whose
  `.md` reads a file under `.agents/skills/` (followed) and one under `docs/` (not followed); a load under
  `if P.is_file():` (still an edge); rc 0 on equality, rc 1 with one `outside:` and one `missing:` line, rc 2
  for an unknown component, an unknown subset and a missing inventory row; each `subsets` refusal. Include the
  **identity case**: an independent literal of the 8 ids in the suite equals the live map's subset. Run
  `python3 scripts/check-shipping-sets.py --self-test`. Expected: the new cases `[FAIL]`.
- [ ] **Step 2 (Part A, green):** implement; add the `subsets` block. Run the suite (rc 0), then
  `--map docs/marketplace/components.json` (rc 0, `0 gaps`).
- [ ] **Step 3 (Part A, the measured figures):** run behaviours 1–4 and 17 by hand and paste the output into the pull
  request. Expected today: 1, 2, 3 and 17 exit 1 with the *Today* column's figures; 4 exits 0. A figure that differs
  from the spec's *Today, measured* column STOPS the task.
- [ ] **Step 4 (Part B, red then green):** write the suite of `check-explain-wave1.py` first (each rule at two
  observations; each fetch against the stand-in server; behaviours 14 and 15), watch it fail on a missing
  implementation, then implement.
- [ ] **Step 5 (Part B, the red evidence):** run `python3 scripts/check-explain-wave1.py --run --require
  closure-brief-compose,refresh-everything-present`. Expected: rc 0; `MET: closure-brief-compose` and
  `MET: refresh-everything-present`; every R target `NOT MET` with the
  *Today* column's observation, except 10 and 12 `NOT RUN` for the reason shown. Targets 7 and 8 ARE run today:
  their trees are built and the request is sent; the observation differs from MET because today's server ignores
  the registration, and that difference is their red. Paste the output into the pull request. An R target that
  is MET today is a target that cannot fail: STOP.
- [ ] **Step 6 (mutations):** `check-shipping-sets.json` — Markdown exec edges dropped from `file_edges`;
  "one file brings the whole component" replaced by "only that file"; equality replaced by subset-of;
  the `subsets` package check removed. `check-explain-wave1.json` — the ratchet dropped; a NOT RUN required
  target read as MET; the 404 rule accepting a 400; the first-line rule reading "contains" instead of
  "first line equals". Each names the case that goes red.
- [ ] **Step 7 (CI and the record):** add two CI steps after `check-shipping-sets self-test`:
  `python3 scripts/check-explain-wave1.py --self-test` and `python3 scripts/check-explain-wave1.py --run
  --require closure-brief-compose,refresh-everything-present`. Rewrite backlog row 762 as done by this pull request; add the roadmap block.
- [ ] **Step 8:** wiring pins; commit with explicit paths; **Footer**.

**FAILS IF:** `--component-closure … skill-explain-topic --subset explain-wave-1` on today's tree does not exit
1 with exactly 14 `outside:` lines and the summary `22 components, 15.75 h next-project`; or the run of Step 5
reports any R target MET; or a target of the table has no case for both a met and a not-met observation; or the
three Refresh states (6, 7, and 18 — "everything present": target 18 holds the rebuildable set, the server's own
suite in this repository holds each response), the
bad-registration refusal (9) and the `--stop` order (10) are not each a named target.

---

## Slice S2 — the serve copy's code moves into the server

### Task 2: Move the serve copy (spec §5 table row 3; §8 Q1-A1)

A move, not a change: the text is unchanged except `ROOT` → `REPO` and the flag rename below. One target turns
green here, `get-root` (target 5): the server stops loading the runner to serve a page. The server still names the
runner in `REGEN_RUNNER` and the tables, so no Refresh target moves.

**Files:**
- Modify: `scripts/explainer-serve.py` (receives the code; `_REGEN_MOD` and `_regen` are deleted; `serve_state`
  calls the functions directly)
- Modify: `scripts/regen-pages.py` (the definitions leave; it binds each name from the server module it
  already loads in `regenerable`)
- Modify: `scripts/mutations/explainer-serve.json`, `scripts/mutations/regen-pages.json`
- Modify: `.github/workflows/ci.yml` (`--require` gains `get-root`)

**Mutation manifests touched:** the 6 entries of `regen-pages.json` that anchor in the moved code (`fetch_master`
never fetches; the fetch's second guard; `fetch_master` into any checkout inside the suite; `move_serve_copy`
to any destination; `_suite_may_write` admits any path; `serve_copy_path` answers a fixed outside directory)
move to `explainer-serve.json`. The server's entry "the suite does not arm regen-pages' refusal" is re-bound.

**Interfaces:**
- Moves, signatures unchanged: `CannotRun`, `_env`, `_git`, `_stop_git`, `_brief`, `lock_hint`, `main_of`,
  `_suite_may_write`, `fetch_master`, `_real_dir`, `tree_lock`, `_is_this_repository`, `serve_copy_path`,
  `move_serve_copy`, `_inside_suite_tmp`, `refresh_serve_copy`, and the module globals they read (spec §9, step 2).
  Enumerated by AST over the 16 definitions at `9bed395c`: the 12 constants `GIT_DRAIN`, `GIT_GRACE`,
  `GIT_TIMEOUT`, `LOCK_FILE`, `LOCK_REL`, `LOCK_WAIT`, `MAIN_CHECKOUT_ENV`, `REPO_VARS`, `SERVE_COPY_ENV`,
  `SERVE_COPY_LOCK_WAIT`, `SHA`, `_HELD_FDS`; plus `ROOT` (becomes the server's `REPO`; the server's own `ROOT` is
  the page root and is NOT it) and the flag `_IN_SUITE` (renamed below). None of these names, nor any moved
  function's, exists in `explainer-serve.py` today. Step 2's move script re-runs the enumeration and STOPS if
  the set differs.
- **Constants the runner still reads stay readable there.** Runner code that stays reads `LOCK_WAIT` (`fresh`),
  `MAIN_CHECKOUT_ENV` and `_HELD_FDS` (`launch`), and its suite reads `GIT_TIMEOUT`, `LOCK_REL`, `SERVE_COPY_ENV`.
  They are bound from the server like the functions. `_HELD_FDS` is a list that `tree_lock` mutates in place:
  the binding shares the one object, and no code may reassign it (a reassignment would split it in two).
- **Two suite guards stay two — named by their actual reads.** Today `_suite_may_write`
  (`regen-pages.py:236`) and `refresh_serve_copy` (`:534`, `:536`) read `_IN_SUITE`; `_inside_suite_tmp`
  (`:516-524`) reads no flag. After the move those three reads become `_COPY_IN_SUITE` (a new server global,
  default `False`); the server's `_suite_owns` path in `serve_state` (`explainer-serve.py:2072`) keeps reading
  the server's `_IN_SUITE`; `fresh` (`regen-pages.py:441`) stays in the runner on the runner's `_IN_SUITE`. So
  a mutant that disarms one flag leaves the other guard standing, which is the property the comment at
  `explainer-serve.py:2041-2044` names.
- **`_inside_suite_tmp` and `_suite_owns` stay two bodies in one file.** The moved docstring is rewritten: it
  is the copy guard's own test, kept apart from the fetcher guard's `_suite_owns` on purpose, one guard per
  flag, so a merge ("one rule, one place") would recreate the single point of failure.
- **Binding is eager, and the runner's suite writes into the server module.** `regen-pages.py` binds each
  moved name at import (`refresh_serve_copy = _server().refresh_serve_copy`, and so on), with `_server()` a
  cached loader. Eager, not a module `__getattr__`: PEP 562's `__getattr__` serves `module.attr` from outside,
  never a bare global read inside the runner, and `except CannotRun` in the runner must name the server's
  class object. A bound function resolves its globals in the SERVER's module, so every runner-suite write of
  a moved global moves too: `globals()["_IN_SUITE"] = True` (`:856`) also sets `_server()._COPY_IN_SUITE = True`;
  the `GIT_GRACE`/`GIT_DRAIN` override and its restore (`:1275-1277`, `:1294`) are written on `_server()`.
  Checked at `9bed395c`: the runner suite's `globals()[...]` writes are exactly `_IN_SUITE`, `GIT_GRACE`,
  `GIT_DRAIN` and `GROUP_GRACE` (read only by `end_group`, which stays); none writes a moved function's name.
- The server's suite sets both its flags (`_IN_SUITE` and `_COPY_IN_SUITE`); it no longer reaches through
  `_regen()`.
- The cases the 6 moved mutations name move to the server's suite under the same names.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Pages are served from the serve copy | this repository, any tracked page `GET` | byte-identical to today's response (the existing serve-copy cases, unchanged) |
| 2 | The server no longer loads the runner to serve a page | a tree with `regen-pages.py` removed, `GET /` | 200 (today: no response) |
| 3 | A suite write outside the suite's directory is refused | each of the 6 moved cases | as today, now in the server's suite |
| 4 | One flag does not disarm both guards, in either direction | ONE case: (a) `_COPY_IN_SUITE = False`, `_IN_SUITE = True`, `serve_state` over a checkout outside the suite's directory; (b) `_IN_SUITE = False`, `_COPY_IN_SUITE = True`, `_suite_may_write` on a path outside | (a) `_suite_owns` refuses, nothing is fetched; (b) `_suite_may_write` raises `CannotRun` |
| 5 | The runner still refreshes the copy | `regen-pages.py`'s own serve-copy cases | unchanged, through the bound names; its refusal cases still refuse (the copy guard is armed through `_server()._COPY_IN_SUITE`) |
| 6 | The runner suite's grace override reaches `_stop_git` | the signal case at `regen-pages.py:1268-1296`, grace 0.5 s set on `_server()` | the measured wait after the signal is under 2 s; fails if it is about 5 s (the override landed in the wrong module) |

- [ ] **Step 1 (red):** add behaviours 2 and 4 to the server's suite and behaviour 6's elapsed-time assertion
  to the runner's signal case. Run both. Expected: behaviours 2 and 4 `[FAIL]` (4 has no `_COPY_IN_SUITE`
  to set); behaviour 6 passes today, and is red-checked by moving the code WITHOUT the `_server()` write first
  (Step 3 records that intermediate run).
- [ ] **Step 2:** record both suites' case counts, then move the code with a script, so the edit is repeatable
  and the moved text can be diffed against its source.
- [ ] **Step 3 (green):** both suites rc 0. The sum of the two declared counts equals the sum before plus the
  2 new cases; the server's count rose by the moved cases plus 2, the runner's fell by the moved cases.
  Behaviour 6's control: with the `_server()` grace write removed, the runner's signal case goes `[FAIL]`.
- [ ] **Step 4:** move the 6 manifest entries; re-bind; all-manifest anchor resolve;
  `check-plan-code.py --mutate . --only scripts/explainer-serve.py` and `--only scripts/regen-pages.py`.
- [ ] **Step 5:** add `get-root` to the CI step's `--require`, then
  `python3 scripts/check-explain-wave1.py --run --require closure-brief-compose,get-root` rc 0. `get-root` NOT
  MET STOPS the task; any other R target turning MET STOPS it too (it would mean the move changed behaviour).
- [ ] **Step 6:** wiring pins; commit; **Footer**.

**FAILS IF:** a tracked page's response in this repository differs from master's; either suite exits non-zero;
the summed case count is not the sum before plus 2; or `git diff` of the moved definitions against their
source shows any change other than `ROOT` → `REPO`, the three reads `regen-pages.py:236`, `:534`, `:536`
renamed `_IN_SUITE` → `_COPY_IN_SUITE`, and `_inside_suite_tmp`'s docstring; or behaviour 6's control does not
go red; or `get-root` is not in CI's `--require` after this pull request.

---

## Slice S3 — registration (cut A)

### Task 3: The tables move to the runner; the server registers what is installed

Spec §5 (*What each cut must keep true*, the trust rule), §8 Q1-A.

**Files:**
- Modify: `scripts/explainer-serve.py` (`REGENERABLE`, `PAGE_SOURCES`, `REGEN_TIMEOUTS` become empty tables
  filled by `register_pages`; `REGEN_RUNNER` is deleted; `_regenerate`; `start`). ⟳ behaviours review r1 F6:
  the suite's readers of `REGEN_RUNNER` are re-pointed in the same edit — `_copy_guard_cases`
  (`_no_runner_get_root` asks whether the runner-less tree holds the runner, by its literal file name) and the
  route and argv cases (`POST /regenerate REACHES the allow-list…`, `the argv is exactly […]`, `backlog #408:
  every allow-listed page is routed…`), which assert the REGISTERED runner's path, `PAGE_RUNNER`
- Modify: `scripts/regen-pages.py` (the three tables as literals; `EXPLAINER_PAGE_RUNNER = True`;
  `regenerable()` returns its own table)
- Create: `scripts/explainer-pages.json`
- Modify: `docs/marketplace/components.json` and `docs/marketplace/shipping-sets.json` (the new file joins the
  `regen-pages` component; `expected_count` 2)
- Modify: `scripts/mutations/explainer-serve.json`, `scripts/mutations/regen-pages.json`,
  `.github/workflows/ci.yml` (`--require` grows)

**Mutation manifests touched:** `explainer-serve.json` — the 5 entries that anchor in the table or the argv
(allow-list resolves the caller's string; argv not rooted in `SCRIPTS`; the 400 stops naming the legal set;
the goal tree's 60 s bound; one fixed page per press) are re-bound; new entries below. `regen-pages.json` — the
existing "the regenerable pages are the four live ones" case gets an entry if it has none.

**Interfaces (produces):**

```json
{"runner": "regen-pages.py"}
```

- `register_pages(scripts: pathlib.Path = SCRIPTS) -> str | None`. Returns the runner's bare name, or `None`
  when `scripts/explainer-pages.json` is absent (then the three tables are empty). Raises `BadRegistration`
  (a `ValueError`), whose text names `scripts/explainer-pages.json` and the reason, when the trust rule fails.
- **The trust rule**, each clause its own case: the file parses as a JSON object with exactly the key `runner`;
  the value is a string matching `[A-Za-z0-9_.-]+\.py` with no path separator; `scripts/<value>` is a regular
  file; that file's source, read with `ast` and **never executed**, has a module-level assignment
  `EXPLAINER_PAGE_RUNNER = True` and module-level literal assignments of `REGENERABLE` (non-empty, key → bare
  script name), `PAGE_SOURCES` and `REGEN_TIMEOUTS`, read with `ast.literal_eval`.
- The server never imports the runner. (The prototype did, and the runner imported the server back; reading
  the source removes the cycle and lets clause 4 refuse a non-runner without running it.)
- `start()` calls `register_pages()` first; on `BadRegistration` it prints `FAIL: <text>` to stderr and returns
  2. `stop()` and `status()` never call it. A running server keeps the tables it started with.
- `_regenerate`: no runner registered → **400**, body `no page runner is registered — nothing is rebuildable
  in this install.`; a key outside the table → the 400 that names the legal set, as today; the key's generator
  file absent from `scripts/` → **404**, first line `not installed: <key> — NOT REBUILT.`, and no process is
  started; otherwise argv exactly `[sys.executable, str(scripts / runner), "--page", key]`.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | No registration | `register_pages(d)` on a directory without the file | `None`; the three tables empty |
| 1a | A successful registration (⟳ behaviours r1 F4) | `register_pages(d)` over a fixture runner with distinctive literals: keys `alpha-page`, `beta-page` → `fixture-gen-alpha.py`, `fixture-gen-beta.py`; sources `{"alpha-page": ["notes/alpha.md"], "beta-page": []}`; timeouts `{"beta-page": 17}` | returns the runner's name; `REGENERABLE`, `PAGE_SOURCES`, `REGEN_TIMEOUTS` each EQUAL the fixture's literals (no key added, none dropped) |
| 2 | Refresh, state 1 | `POST /regenerate` `{"page": "goals"}`, nothing registered | 400; the body is exactly `no page runner is registered — nothing is rebuildable in this install.` (⟳ r1 F8) |
| 3 | Refresh, state 2 | registered, the key's generator absent | 404; first line exactly `not installed: goals — NOT REBUILT.`; the runner is not started |
| 4 | Refresh, state 3 | this repository | the four keys, every response as today (existing cases) |
| 5 | Unknown key (⟳ r1 F2: both setups stated) | `{"page": "../x"}`, `{"page": 3}`, no `page`. **Before the change:** the server's own table as it stands (`REGENERABLE`, four keys), spied `REGEN_EXEC`. **After:** a fixture registration (`register_pages` over the 1a fixture), spied `REGEN_EXEC` | each a 400 whose legal set is EXACTLY the table's keys at that moment (before: the four; after: `alpha-page, beta-page`); `REGEN_EXEC` never called. Red-turning mutation: `script = REGENERABLE.get(want) …` → `script = want` (the request's `page` passed through) |
| 6 | Extra fields (⟳ r1 F1: both setups stated) | `{"page": <key>, "x": "--out=/y"}`. **Before:** `<key>` = `goals`, expected argv `[sys.executable, str(SCRIPTS / REGEN_RUNNER), "--page", "goals"]`. **After:** `<key>` = `alpha-page` over the 1a fixture registration, expected argv `[sys.executable, str(<fixture scripts>/fixture-runner.py), "--page", "alpha-page"]` | exactly one `REGEN_EXEC` call whose argv equals the expected list; `--out=/y` appears nowhere in it. Red-turning mutation: the argv gains `*[f"--{k}={v}" for k, v in payload.items() if k != "page"]` |
| 7 | Malformed registration (Review Focus 1) | not JSON; a list; an extra key; `"a/b.py"`; `"../x.py"`; `"x.sh"`; empty; ⟳ r1 F7: `{"runner": 3}`; a DIRECTORY named `x.py`; ⟳ code review r2 (Codex Low 5): `"./x.py"` with `x.py` a valid runner in `scripts/` — the one trigger ONLY the bare-name clause refuses | `BadRegistration` naming the file; `start()` rc 2, one `FAIL:` line, no traceback |
| 8 | Runner absent | `{"runner": "gone.py"}` | the same refusal |
| 9 | Not a runner | `{"runner": "brief-compose.py"}`; a marker `= 1`; a marker assigned inside a function | the same refusal; the named file was not executed (it writes a sentinel when run) |
| 10 | A bad table (Review Focus 2) | a `REGENERABLE` value `"../x.py"`; a non-literal table; an empty table; ⟳ r1 F3: `PAGE_SOURCES` missing; `PAGE_SOURCES` non-literal; `REGEN_TIMEOUTS` missing; `REGEN_TIMEOUTS` non-literal | the same refusal, each its own trigger |
| 11 | `--stop`, `--status` under a bad registration | a running server; the file is then made bad, in two runs: (a) it names a non-runner, (b) it names an absent file | in EACH run: `--status` rc 0; `--stop` rc 0, the port closes |
| 12 | A registration changed while running (Review Focus 3) | (a) a running server with no registration; a good one is written. (b) ⟳ r1 F5: a server started WITH a valid registration (a fixture runner, its generator present); the file is changed to name another runner, then corrupted (not JSON) | (a) Refresh still answers 400 until a restart. (b) after each change Refresh still answers as at the start (200, the STARTUP runner ran); no 500, no traceback in the server's output |
| 13 | The runner owns the table | `regen-pages.py`'s suite | `sorted(REGENERABLE)` is the four live keys; an AST read of `regen-pages.py`'s own source finds `REGENERABLE` a module-level literal, and `regenerable()`'s body contains no `spec_from_file_location` call (the module still loads the server eagerly, Task 2; this case asserts where the TABLE lives, not what is imported) |
| 13a | No reader of the deleted `REGEN_RUNNER` is left (⟳ r1 F6) | the server's suite after the change | the whole suite runs with no `NameError` anywhere in its output, and `_copy_guard_cases`, the route case and both argv cases pass against `PAGE_RUNNER`. Read off the suite's output at Step 2, not a case of its own (a suite cannot report its own `NameError` at definition time) |
| 14 | A name that resolves out of `scripts/` (⟳ code review r1, Codex High = Claude L2) | (a) the registered runner is a symlink to a valid runner outside `scripts/`; (b) a key's generator is a symlink to a file outside `scripts/`; (c) and (d) the same two symlinks pointing at a file INSIDE `scripts/` | (a) the behaviour 8 refusal; (b) the behaviour 3 404 `not installed: alpha-page — NOT REBUILT.`, the runner not started; (c) registers with that runner's tables; (d) the runner is started. The spec's "must resolve to a file in the server's own `scripts/` directory" decides (c) and (d): a symlink resolving inside is that file |
| 15 | Nesting past the decoder or the parser (⟳ code review r1, Codex Medium = Claude M1) | a registration of 200,000 `[` then 200,000 `]`; a runner whose `REGENERABLE` is 200,000 unary minus signs before `1` | the behaviour 7 / 9 refusal in process and through `start` (rc 2, one `FAIL:` line, no traceback) — never a `RecursionError` / `MemoryError` traceback |
| 16 | A bound the lock cannot hold (⟳ code review r1, Codex Medium = Claude L1) | `REGEN_TIMEOUTS` values `1e999` (infinity), `1e12`, a 400-digit int; and exactly `REGEN_TIMEOUT_MAX` | the first three refused (behaviour 10); the last registers. `REGEN_TIMEOUT_MAX` = 3600 s, at least the server's default `REGEN_TIMEOUT` (300) and within `threading.TIMEOUT_MAX` |
| 17 | `PAGE_SOURCES` outside the table or the repository (⟳ code review r1, Claude L3) | a key `REGENERABLE` lacks; an absolute path; a path with `..` | the behaviour 10 refusal, each its own trigger |
| 18 | A table written outside its literal (⟳ code review r1, Claude L4) | after the literals: a subscript assignment to `REGENERABLE`; `+=` on a `PAGE_SOURCES` value; `REGEN_TIMEOUTS` assigned a second time; `REGENERABLE.update(...)`; `REGENERABLE` rebound inside a function under `global`; ⟳ code review r2 (Codex Low 4): `setattr(sys.modules[__name__], 'REGENERABLE', …)`; `globals().update(REGENERABLE=…)` | the behaviour 10 refusal, each its own trigger: any string constant or keyword equal to a table name counts as a write. ⚠ Bound: a write through an alias, or a name built at run time, is not seen |
| 19 | A runner swapped after `start` (⟳ code review r2, Codex High 2) | (a) registered, then the runner replaced by a symlink to a valid runner outside `scripts/`; Refresh. (b) the registered name a symlink to a runner inside `scripts/`; Refresh | (a) 500, first line exactly `the registered runner fixture-runner.py no longer resolves to a file in scripts/ — NOT REBUILT.`, nothing run; (b) the argv names the RESOLVED runner, never the link. Containment is re-checked under the page's lock immediately before the exec, and the generator's check moves there too. ⚠ Accepted residual: a swap between that check and the exec (or, at `start`, between check and read) — whoever can write `scripts/` can already rewrite the server |

- [ ] **Step 1 (red):** write behaviours 1–3 and 5–13 as cases of the server's suite, over directories the
  suite builds (a fixture registration, a fixture runner that writes a sentinel when run, fixture generators).
  Run it. Expected: each `[FAIL]`, EXCEPT behaviours 5 and 6 — regression guards the spec names as true today
  (`_regenerate`: unknown keys are refused, the argv has four elements). They must PASS now in their BEFORE setup;
  record the mutation that turns each red (round 4, Codex BLOCKER). At Step 2 only their setup lines change (to
  the AFTER setup); the assertion is the same expression.
- [ ] **Step 2 (green):** move the tables; write the registration file; implement `register_pages` and the
  `_regenerate` branches. In this task the suite's remaining table-reading cases call `register_pages()` on the
  real `scripts/` at the top of the suite (Task 4 replaces that).
- [ ] **Step 3:** the closure: `--component-closure … explainer-serve --expect …` (behaviour 2 of Task 1) rc 0;
  and `… regen-pages --expect <the 20>` rc 0 with the summary `regen-pages: 20 components, 14.75 h next-project`,
  where the 20 are today's, literally: `agent-watchdog,ask-answerer,brief-compose,check-anchors,check-dashboard-entry,check-docs,check-features,check-goal-status,explainer-serve,fixture-git,gen-backlog-page,gen-features-page,gen-goals-page,gen-work-lines,goal-tree,hook-regen-features-page,page-chrome,page-markup,regen-pages,session-state`. Registration does not shrink the runner's closure: the runner
  still loads the server and the generators itself. Its drop to 19 is cut D's (Task 5, Step 5), measured on a
  `git archive` copy of `9bed395c` with only the hook's path removed from `gen-features-page.py`.
- [ ] **Step 4:** `python3 scripts/check-explain-wave1.py --run` and add every target now MET to the CI step's
  `--require`. Expected newly MET: `closure-skill`, `closure-server`, `get-root`, `refresh-no-registration`,
  `refresh-generator-absent`, `refresh-unknown-key`, `bad-registration-refuses-start`,
  `stop-under-bad-registration` (`get-root` is already required, Task 2). One that is still NOT MET STOPS the
  task.
- [ ] **Step 5 (mutations):** the request's `page` passed through unchecked; a body field appended to the argv;
  the marker check dropped; the bare-name check dropped; the "exactly one key" check dropped; the 404 branch
  dropped (the runner starts); `start()` not calling `register_pages`; `stop()` calling it. Re-bind the 5 moved.
- [ ] **Step 6:** `--map` (0 gaps) and `--closure docs/marketplace/shipping-sets.json`; wiring pins; commit;
  **Footer**.

**FAILS IF:** any target of Step 4 is NOT MET; in this repository a `/regenerate` response for any of the four
keys differs from master's; the text of `explainer-serve.py` still contains `regen-pages.py` or any generator's
file name outside a fixture string the measure does not read as an edge (the closure command decides, not a
grep); or a mutation of Step 5 survives.

### Task 4: The server's suite writes its own registration

Spec §5 (*Server self-test*). After Task 3 the suite passes only where the real runner is installed.

**Files:**
- Modify: `scripts/explainer-serve.py` (the suite only), `scripts/mutations/explainer-serve.json`
- Modify, only if Task 3 left the case's name saying "the server's": `scripts/regen-pages.py` (that one case's
  name), `scripts/mutations/regen-pages.json` (an `expect` naming it). Its count does not change.

**Mutation manifests touched:** `explainer-serve.json` — entries whose `expect` names a re-homed case.

**Interfaces:**
- Consumes: `register_pages(scripts)` from Task 3.
- Produces: `_fixture_registration(d: pathlib.Path) -> pathlib.Path`, suite-only: writes a `scripts/` directory
  holding a registration, a fixture runner (marker, a table of four fixture keys, bounds) and fixture
  generators, and returns it. Every case that read `REGENERABLE`, `PAGE_SOURCES` or `REGEN_TIMEOUTS` reads the
  tables registered from that directory.
- The two assertions about the REAL table — "the regenerable pages are the four live ones" and the retired
  dashboard key's absence (the `"dashboard" not in REGENERABLE` / `PAGE_SOURCES` clauses of case 15.15) — leave
  the server's suite. The runner's suite already makes BOTH, in one case: `regen-pages.py:1045-1046`, "the real
  page table is the server's REGENERABLE: the four live pages, the retired dashboard absent". So this task edits
  no runner code; that case's name is reworded only if Task 3 left it saying "the server's" (its table is the
  runner's own after Task 3). 15.15's url clause (`retired_target` → `/dashboard-archive`) decides by NAME
  (`explainer-serve.py:340`, `RETIRED_FILES`) and stays.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The suite needs no generator | the suite run in a `wave1_tree` | no traceback; no case fails for an absent generator or runner |
| 2 | No case reads the real registration | the suite run in this repository with `scripts/explainer-pages.json` renamed away | the same cases pass |
| 3 | The real table is still asserted | `regen-pages.py --self-test` | the four live keys; `dashboard` absent |

- [ ] **Step 1 (red):** run the server's suite in a `wave1_tree` (Task 1's builder). Expected: the crash the
  spec records, an `IndexError` where the first case reads the table.
- [ ] **Step 2 (green):** write `_fixture_registration`; re-home the table-reading cases; move the two
  real-table assertions. Run the suite here (rc 0) and in the `wave1_tree`: the only failures left are the
  two archive-file cases Task 9 re-homes, by name.
- [ ] **Step 3:** behaviour 2 by hand; paste the two summaries into the pull request.
- [ ] **Step 4:** re-bind manifest entries; wiring pins; commit; **Footer**.

**FAILS IF:** the suite run in a `wave1_tree` prints a traceback, or fails a case other than the two Task 9
names; or the suite's count in this repository fell by more than the two moved assertions.

---

## Slice S4 — the hook's cases ship with the hook (cut D)

### Task 5: `check-regen-features-hook.py`

Spec §5 table row 4, and the two regression guards about the hook.

**Files:**
- Create: `scripts/check-regen-features-hook.py`, `scripts/mutations/check-regen-features-hook.json`
- Modify: `scripts/gen-features-page.py` (the four hook cases and `_HOOK`, `_run_hook` leave; the comment
  block above them goes with them, so the hook's path is no longer in the file's text)
- Modify: `scripts/mutations/gen-features-page.json` (any entry whose `expect` names a moved case)
- Modify: `docs/marketplace/components.json`, `docs/marketplace/shipping-sets.json` (the new script joins
  `hook-regen-features-page`; `expected_count` 2), `.github/workflows/ci.yml` (a self-test step; `--require`)

**Mutation manifests touched:** `check-regen-features-hook.json` (new), `gen-features-page.json`.

**Interfaces (produces):** `python3 scripts/check-regen-features-hook.py --self-test`, four cases under their
present names: the hook is present; an unreadable payload is warned and exits 0; an unwatched file is silent;
empty stdin is silent. rc 0 only when all four pass. The script's docstring declares `--self-test` its whole
interface; CI's step is its caller (`check-ratchet-contract.py`).

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Hook installed | this repository | 4/4, rc 0 |
| 2 | Hook absent | a tree without the hook | 0/4, rc 1; each line `[FAIL]` and names the hook's path |
| 3 | Hook present and broken | a hook that exits 0 without running anything | at least the "unreadable payload is warned" case fails |
| 4 | The generator's suite does not mention the hook | a tree without the hook, `gen-features-page.py --self-test` | rc 0; its count is today's minus 4 |
| 5 | No case dropped | the two counts | generator's + 4 = today's generator count |

- [ ] **Step 1 (red):** run targets `closure-generator`, `closure-runner`, `generator-suite-without-hook` and
  `hook-suite-without-hook`. Expected: NOT MET, NOT MET, NOT MET, NOT RUN.
- [ ] **Step 2:** move the four cases verbatim into the new script; delete them and every mention of the hook's
  path from the generator.
- [ ] **Step 3 (green):** both suites rc 0 here; the four targets MET; add them to `--require`.
- [ ] **Step 4 (mutations, `check-regen-features-hook.json`):** the presence case passes when the file is
  absent; the "warned" case accepts a silent exit 0 (the broken hook of behaviour 3).
- [ ] **Step 5:** `--map`, `--closure`, `check-ratchet-contract.py`; and the runner's closure
  `--component-closure … regen-pages --expect <the 19>` rc 0 with `regen-pages: 19 components, 14.25 h
  next-project`, where the 19 are Task 3 Step 3's 20 minus `hook-regen-features-page`; wiring pins; commit;
  **Footer**.

**FAILS IF:** `closure-generator` is NOT MET or its output names `hook-regen-features-page`; with the hook
removed the generator's suite exits non-zero, or the hook's script does not exit 1 with four `[FAIL]` lines;
or the generator's count did not fall by exactly 4.

---

## Slice S5 — the gate

### Task 6: `--closure … --subset` (done item 2; spec §6, §8 Q3-A)

**Files:**
- Modify: `scripts/check-shipping-sets.py` (`closure_main`, `main`), `scripts/mutations/check-shipping-sets.json`
- Modify: `scripts/check-explain-wave1.py` (two targets), `scripts/mutations/check-explain-wave1.json`
- Modify: `.github/workflows/ci.yml` (one step; `--require`)

**Mutation manifests touched:** `check-shipping-sets.json`, `check-explain-wave1.json`.

**Interfaces:**
- Consumes: `ComponentMap.subsets` (Task 1); `materialize`, `closure`, `closure_gaps` (existing).
- Produces: `python3 scripts/check-shipping-sets.py --closure <sets> [<map>] --subset <name>`. It materialises
  only the installed files of the subset's components, taken from the package's declaration in `<sets>`, then
  runs `closure` and `closure_gaps` over that tree with the subset's files as the declaration. Each gap prints
  as `<name>: gap: <path> — the package's own text reaches it, and its declaration omits it`; the last line is
  `<n> gaps`. rc 0 with `0 gaps`; rc 1 with gaps; rc 2 `CANNOT RUN` for an unknown subset or a subset component
  the package's declaration lacks.
- The subset run does NOT run the whole-package checks that need `node_modules` (the decision-5 quote checks);
  those stay with the whole-package run on the CI line above. So the gate cannot be CANNOT RUN for their sake.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The set is closed | `--closure docs/marketplace/shipping-sets.json --subset explain-wave-1` | rc 0; `0 gaps` |
| 2 | A wave-1 file gains a load outside the set | a tree copy whose `explainer-serve.py` ends with a load of `scripts/goal-tree.py` | rc 1; the line `explain-wave-1: gap: scripts/goal-tree.py — the package's own text reaches it, and its declaration omits it`; `1 gaps` |
| 3 | A load inside the set | the same, loading `scripts/page_markup.py` | rc 0; `0 gaps` |
| 4 | Whole-package mode is unchanged | `--closure` without `--subset` | today's output, byte for byte |
| 5 | Unknown subset | `--subset nope` | rc 2; `CANNOT RUN` |
| 6 | An rc 1 with no `gap:` line | a fixture that makes the run refuse | reported as a refusal; target `subset-gate-fires` reads it as NOT MET, never MET |

- [ ] **Step 1 (red):** cases 1–6 over fixture trees in `check-shipping-sets.py`'s suite; targets
  `subset-gate-closed` (behaviour 1, on the live tree) and `subset-gate-fires` (behaviour 2, on a
  `tracked_tree` copy it edits) in `check-explain-wave1.py`. Run both suites. Expected: `[FAIL]`.
- [ ] **Step 2 (green):** implement; both suites rc 0; both targets MET; add them to `--require`, which is now
  every target except `server-suite-wave1-only` (Task 9) and `page-root-per-project` (Task 10).
- [ ] **Step 3 (mutations):** the subset's declaration replaced by the whole package's (behaviour 2 then
  passes silently); the set-name prefix dropped; rc 1 returned for 0 gaps. In `check-explain-wave1.json`:
  `subset-gate-fires` accepting any rc 1. **The mutation of behaviour 2 is not exempted anywhere** (spec §6).
- [ ] **Step 4:** add the CI step `shipping subset explain-wave-1 is closed`; wiring pins; commit; **Footer**.

**FAILS IF:** behaviour 1 does not exit 0 with `0 gaps`; behaviour 2 does not exit 1 with exactly that line and
`1 gaps`; or rc 2 is read as either.

### Task 7: The cuts' row (spec §7, first bullet)

**Files:** Modify `docs/marketplace/spend-log.md`, `docs/roadmap-to-launch.md`.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The cuts' row re-derives | the re-derivation script over `spend-log.md` | the row's minutes equal the sum of its listed runs |
| 2 | No cut run is missing | the same script, given the commits of Tasks 2–5 | every build, fold and review run of those tasks has a line; it exits 1 naming a missing one |
| 3 | Times are clock times | each line's Start and End | `mm-dd hh:mm`, End after Start |

- [ ] **Step 0 (red):** write the re-derivation script (scratch; its text is pasted into the pull request) and
  run it before the row exists. Expected: exit 1, "row Cuts A and D absent".
- [ ] **Step 1:** under a new heading `## Wave 1 (explain plugin)` add the run table — columns `Run | Task |
  Kind (build / fold / review) | Start | End | Minutes` — holding every run line the slices recorded.
- [ ] **Step 2:** add the row **Cuts A and D**: the runs of Tasks 2, 3, 4 (cut A) and 5 (cut D); summed minutes;
  number of runs; review rounds; elapsed time, labelled and not used. State that no argued figure exists to
  compare with, and that cut C moved to wave 4 (spec §8 Q2).
- [ ] **Step 3:** re-derive the sum from the listed runs with a one-line script and paste its output in the
  pull request; `python3 scripts/check-docs.py`; commit; **Footer**.

**FAILS IF:** a time is not a clock time taken from `date`; the row's sum is not the sum of its listed runs; or
a run of Tasks 2–5 has no line.

⟳ 2026-12-01 (S7 review round 1): the `date` clause above is **NOT MET for wave 1**. No run log was kept live; every
Start and End in `docs/marketplace/spend-log.md` was reconstructed afterwards from the runs' transcript timestamps
(the same system clock, read back after the fact). The clause is unchanged; backlog #788 has wave 2 log its times
live, or the owner rules that transcript timestamps satisfy spec §7.

---

## Slice S6 — a fresh repository

**Argued prices for the work §8's answers added**, as spec §3 and §7 require before the work starts. Nothing was
run to price them; the unit is the inventory's (agent-implemented work including review to convergence):
Task 8 (Q8-A) **1.0 h**; Task 9 (Q7-A) **1.5 h**, 0.5 h per suite; Task 10 (Q4-A) **1.5 h**, of which the seed
tray 0.5 h. Together 4.0 h. No component is added, so the set stays 8 and done item 1's target stays 8 / 4.25 h.

### Task 8: rc 4 — "every case that ran passed; N cases NOT RUN, named" (spec §8 Q8-A)

**Files:**
- Modify: `scripts/fixture_git.py`, `scripts/mutations/fixture_git.json`
- Modify: `scripts/check-plan-code.py` (`control_is_green` and the message beside it),
  `scripts/check-selftest-counts.py`, and their manifests
- Modify: `scripts/explainer-serve.py`, `scripts/ask_answerer.py`, `scripts/brief-compose.py` (the suite's last
  lines only), and their manifests

**Mutation manifests touched:** `fixture_git.json`, `check-plan-code.json`, and `check-selftest-counts`'s
manifest if one exists (the implementer checks `scripts/mutations/` and adds one if the script has none).

**Interfaces (produces), in `fixture_git.py`:**
- `NOT_RUN_RC = 4`
- `not_run(name: str, why: str) -> None` prints `NOT RUN: <name> — <why>` and records the name.
- `suite_rc(passed: int, ran: int, not_run: int) -> int`: 1 when `passed < ran`; 2 when `ran == 0`; 4 when
  `not_run > 0`; else 0. A failure outranks a NOT RUN.
- A suite with NOT RUN cases prints, before its summary line, `<k> cases NOT RUN`; its summary stays
  `<passed>/<ran> … passed`, last.
- `ask_answerer.py` gains a load of `fixture_git.py` (inside the set; `closure-skill` is unaffected).
- Callers: `check-plan-code.py` ALREADY treats a control that exits 4 as not green: `control_is_green`
  (`check-plan-code.py:1125-1140`) is `rc == 0 and summary_total(out) is not None`, and the caller at `:2504`
  appends `CANNOT RUN — control run of <name> did not prove the suite works (exit <rc>) …` and skips that
  file's mutations. **What is NEW is only the message:** when the control's rc is 4, the line says WHY —
  `CANNOT RUN — <name> --self-test left <k> cases NOT RUN; a control must run every case. NOT CHECKED.`,
  `<k>` read from the `<k> cases NOT RUN` line. The process rc is the existing path's: behaviour 5 asserts it
  by RUNNING the harness over the fixture (the rc is observed, not cited), so Step 1's case is red today on the
  message clause alone. `check-selftest-counts.py` reports rc 4 as CANNOT RUN (its exit 2) naming the count.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | All ran, all passed | `suite_rc(5, 5, 0)` | 0 |
| 2 | A NOT RUN | `suite_rc(5, 5, 2)` | 4 |
| 3 | A failure and a NOT RUN | `suite_rc(4, 5, 2)` | 1 |
| 4 | Nothing ran (Review Focus 6) | `suite_rc(0, 0, 3)` | 2 |
| 5 | The harness meets rc 4 | a fixture suite exiting 4 as a mutation control | the report holds the NEW sentence (red today: today's line is the generic "did not prove the suite works"); the process rc observed by the run is non-zero and the tally is not printed as a verdict; never "caught", never "survived" |
| 6 | The count check meets rc 4 | the same suite | exit 2, the line names `NOT RUN` |
| 7 | This repository | every suite in CI | rc 0; no `NOT RUN:` line |

- [ ] **Step 1 (red):** cases 1–4 in `fixture_git.py`'s suite (1–3 in ONE case, so the rule is driven at
  distinct inputs); 5 in `check-plan-code.py`'s; 6 in `check-selftest-counts.py`'s. Expected: `[FAIL]`.
- [ ] **Step 2 (green):** implement; the three wave-1 suites end with `return fixture_git.suite_rc(...)`.
- [ ] **Step 3 (mutations):** `suite_rc` returning 0 for a NOT RUN; returning 4 when a case failed; the harness
  reading rc 4 as green.
- [ ] **Step 4:** wiring pins for all six scripts; commit; **Footer**.

**FAILS IF:** any suite in this repository exits other than 0; a suite with a failed case exits 4; or the
mutation harness reports a mutation as caught or survived under a control that exited 4.

### Task 9: The suites build their own pages (spec §8 Q7-A)

**Files:**
- Modify: `scripts/explainer-serve.py`, `scripts/ask_answerer.py`, `scripts/brief-compose.py` (suites only)
- Modify: `scripts/regen-pages.py` (suite only: it receives the two archive-file reads), and the count pins
  `check-selftest-counts.py` holds for it
- Modify: their four manifests; `.github/workflows/ci.yml` (`--require` gains `server-suite-wave1-only`)

**Mutation manifests touched:** `explainer-serve.json`, `ask_answerer.json`, `brief-compose.json`,
`regen-pages.json`.

**The server's suite has NO real half** (spec §5: "runs every case in a tree that holds only the wave-1 set";
FAILS IF "exit 0 with every case run"). Its two archive cases are fixture cases outright: the suite writes a page
root holding `dashboard-archive.html` and `work-lines-archive.html` with an `ARCHIVED` marker, and in ONE case
drives `GET /dashboard` and `GET /work-lines` through `do_GET` to the 302 and then `GET`s the archive url, which
must serve that body. **⟳ r2 fold — the negative is an inner predicate, never a failed case.** The suite defines
`archive_round_trip(root: Path) -> bool`: True when, at page root `root`, both retired urls answer 302 to their
archive url and that url serves a body holding `ARCHIVED`. The ONE case is
`(archive_round_trip(<good root>), archive_round_trip(<root whose records lack ARCHIVED>)) == (True, False)`, so the
second root's False is the case PASSING, and the suite stays at 0 failed cases. A predicate that ignores the body
returns `(True, True)` and the case goes red (Step 4). The two real-file reads (`explainer-serve.py:3644-3645`, `:3648-3649` today) move under their present
names to `regen-pages.py`'s suite — this repository's own, outside the set, beside its real-table case — so
nothing that checked the tracked files is lost. Nothing in those two cases needs a file the suite cannot write:
`retired_target`/`retired_name` decide by name (`:340`, `:1068`, `:1094`), so no erratum is needed. §6 step 2's
"its real-page cases if §8 Q7 answers A" therefore names an empty list for the server, which is what §5 asks.

**Interfaces:** each case below is split in two. The **fixture half** writes the page it needs into the suite's
temporary tree and always runs. The **real half** keeps its present name and assertion, runs when this
repository's page is present, and otherwise calls `fixture_git.not_run(<name>, "docs/explainers/<file> is not
in this tree")`. The expected NOT RUN lists, which Task 11 asserts exactly:

| Script | Real half — the case's name | Reads |
|---|---|---|
| `explainer-serve.py` | **none** — see above; the two archive-file reads moved to `regen-pages.py`, which does not ship | — |
| `ask_answerer.py` | `fixture: the repository holds a tracked page with a fragment, a tray and a plain h2` | any `docs/explainers/*.fragment.html` with its page |
| `brief-compose.py` | `every real fragment in docs/explainers/ composes — 0 refused, and there are some (26 on 2026-10-27)` | `docs/explainers/*.fragment.html` |

The cases that today run only `if real:` under the `ask_answerer.py` case (the real composer and the detached
watcher) run against the fixture half's page instead, so they always run. `page_chrome.py`, `page_markup.py`
and `fixture_git.py` have no such case: their list is empty.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | This repository | each of the three suites, and `regen-pages.py`'s | rc 0; no `NOT RUN:` line; the server's count fell by exactly 1 (two archive-file cases became one fixture case), the runner's rose by exactly 2, the others by their fixture halves |
| 2 | A fresh repository | each suite in a `wave1_tree` | `explainer-serve.py` **rc 0**, no `NOT RUN:` line; `ask_answerer.py` and `brief-compose.py` rc 4, `NOT RUN:` lines exactly the table's names; no `[FAIL]` in any |
| 3 | The fixture half can fail | an archive record without `ARCHIVED` / a page without a tray / a fragment that must be refused | the archive case: `archive_round_trip` returns False at that root inside the passing two-root case; the ask and compose fixture halves: their inner check returns the refusing value at the bad input, in the same case as the good one |
| 4 | The real reads still bite here | this repository with `work-lines-archive.html` emptied | `regen-pages.py`'s moved case `[FAIL]`s |
| 5 | An empty real set here | this repository's `docs/explainers/` present with no fragment | `brief-compose.py`'s real half fails, as today ("an empty set is a failure") |

- [ ] **Step 1 (red):** run each suite in a `wave1_tree`. Expected: rc 1; the server's two archive cases and
  the ask/compose real cases `[FAIL]`.
- [ ] **Step 2 (green):** re-home the server's two cases as above; split the ask/compose cases. Behaviours 1
  and 2 by run; paste the seven summaries.
- [ ] **Step 3:** target `server-suite-wave1-only` (rc 0, every case run) is MET; it is ADDED BY NAME to the CI
  step's `--require` list. The list does not become `all` here (⟳ r2 fold): target 16 is written red by Task 10,
  and `all` would require it while it is NOT MET. The switch to `all` is Task 10 Step 3's.
- [ ] **Step 4 (mutations):** "absent" widened to "absent or unreadable" (behaviour 4 turns NOT RUN); a real
  half that calls `not_run` when the directory exists and is empty (behaviour 5); a fixture half that reads the
  repository's page; the server's archive case reading `REPO / "docs/explainers"` instead of its own root (it
  then fails in a `wave1_tree`); `archive_round_trip` not reading the body (the case then sees `(True, True)`). Re-bind entries that named the moved cases.
- [ ] **Step 5:** wiring pins; commit; **Footer**.

**FAILS IF:** in a `wave1_tree` the server's suite exits other than 0 or prints any `NOT RUN:` line; the other two
exit other than 4, print a `NOT RUN:` line outside their list, or lack one inside it; or in this repository any
suite prints a `NOT RUN:` line, or `regen-pages.py`'s suite lacks the two moved archive cases.

### Task 10: `~/explainers` is per project, and the first page gets a tray (spec §8 Q4-A)

**Files:**
- Modify: `scripts/brief-compose.py` (`ROOT`; the two refusals that name the explainers directory and the
  missing tray), `scripts/mutations/brief-compose.json`
- Modify: `scripts/check-explain-wave1.py` (target 16), `scripts/mutations/check-explain-wave1.json`,
  `.github/workflows/ci.yml` (`--require` becomes `all`, Step 3)
- Create: `.agents/skills/explain-topic/seed-page.html`
- Modify: `.agents/skills/shared/explainer-delivery.md`, `.agents/skills/explain-topic/SKILL.md`
- Modify: `docs/marketplace/shipping-sets.json` (the seed page joins `skill-explain-topic`'s installed files;
  `expected_count` 2) — `components.json` needs no edit: the component's file is the directory

**Mutation manifests touched:** `brief-compose.json`.

**Interfaces:**
- **One rule for the page root, in three scripts:** `EXPLAINER_SERVE_ROOT` when set, else `~/explainers`. The
  server and `ask_answerer.served_root` already follow it; `brief-compose.py` gains
  `served_root(env=os.environ) -> pathlib.Path` with the same body and reads `ROOT` from it. A set variable
  naming a missing directory or a file refuses, naming the path and the variable (Review Focus 4).
- **The contract says, once:** a project's pages live in that project's `docs/explainers/`; every command the
  contract runs is run with `EXPLAINER_SERVE_ROOT="$PWD/docs/explainers"`, and a second project on the same
  machine also sets `EXPLAINER_SERVE_PORT`. The sentence that `~/explainers/` IS this repository's
  `docs/explainers/` becomes a note about this repository's own machine. `scripts/bootstrap-explainers.sh` is
  no longer named as a step; it stays in this repository, outside the set.
- **The replacement, named (spec §8 Q4-A: "`bootstrap-explainers.sh` (or its replacement) joins the set").** The
  replacement is the PAGE-ROOT RULE above — `EXPLAINER_SERVE_ROOT` else `~/explainers` — as code in
  `explainer-serve` (`explainer-serve.py:144`, today), `ask-answerer` (`ask_answerer.py:104`, today) and
  `brief-compose` (`served_root`, this task), plus the one contract sentence in `contract-explainer-delivery`.
  All four are members of §3's set already, so the replacement JOINS the set by construction and the set stays
  eight: no new component, no new file outside them. Nothing in the code requires a bootstrap: every reader of
  the page root reads the variable at start, and none follows or creates a symlink. **No bootstrap ships**
  (see *Choices the spec left open*, 1).
- **The case that proves it:** target 16, `page-root-per-project` (Task 1's table), written red here: in a
  `wave1_tree` with `HOME` and `EXPLAINER_SERVE_ROOT=<tree>/docs/explainers` both inside the tree, compose a
  fragment with `--source` the seed page, start the server, `GET` the page: it is under `<tree>/docs/explainers`,
  `GET` returns 200 with `id="qbox"`, and `<HOME>/explainers` does not exist. Today it is NOT MET: the composer
  writes to `<HOME>/explainers` (`brief-compose.py:76`). With it: the contract's executable edges (`exec_edges`
  over `explainer-delivery.md`) do not include `scripts/bootstrap-explainers.sh`, and `closure-skill` is still
  8 components.
- **The seed page:** a minimal page with invented text and a working tray (`id="tray"`, `id="qbox"`, the
  `/questions` form), written by composing a two-line fragment with today's `brief-compose.py` from a current
  tray page — never typed by hand. `brief-compose.py`'s "no page … contains an Ask tray" refusal ends with the
  exact remedy: `--source .agents/skills/explain-topic/seed-page.html`. The skill's first-run step passes it.
  The suite asserts the seed page's tray is the tray `brief-compose.py` lifts from a page it composed itself,
  so a tray change that forgets the seed goes red.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The variable roots the composer | `EXPLAINER_SERVE_ROOT=<tmp>`, compose | the page is written under `<tmp>`; nothing under `~/explainers` is read |
| 2 | Unset | no variable | `~/explainers`, as today |
| 3 | A bad root (Review Focus 4) | the variable names a missing directory; a file | refused; the sentence names the path and `EXPLAINER_SERVE_ROOT` |
| 4 | An empty root (Review Focus 5) | an existing, empty root, no `--source` | refused; the last line gives the `--source` argument |
| 5 | Following the remedy | the same, with `--source` the seed page | rc 0; the page holds `id="qbox"` |
| 6 | The seed is current | the suite | the seed's tray equals the tray lifted from a freshly composed page |
| 7 | The closure did not grow | `closure-skill`, `closure-brief-compose` | still MET |
| 8 | The replacement is delivered | target 16 `page-root-per-project`; `exec_edges(root, ".agents/skills/shared/explainer-delivery.md")` | MET; the edge set lacks `scripts/bootstrap-explainers.sh` |

- [ ] **Step 1 (red):** behaviours 1 and 3–6 as cases of `brief-compose.py`'s suite, and target 16 in
  `check-explain-wave1.py` (its manifest gains "target 16 accepts a page under `<HOME>/explainers`"). Expected:
  `[FAIL]`, and target 16 NOT MET.
- [ ] **Step 2 (green):** implement; build the seed page with the composer; edit the two Markdown files.
- [ ] **Step 3:** `python3 scripts/check-explainer-delivery.py`, `--map`, `--closure`, `--closure … --subset
  explain-wave-1` (the contract's commands still resolve; 0 gaps). Then, and only now that target 16 is MET, the
  CI step's `--require` list becomes `all`; run `check-explain-wave1.py --run --require all`: rc 0.
  **Why this order is safe (⟳ r2 fold).** Before Step 1, the CI list is every target by name (Task 9) and target
  16 does not exist. At Step 1 target 16 exists, NOT MET and unrequired: the ratchet's rc 0 rule ("every required
  target is MET and no unrequired target is MET") still holds, so the red step leaves CI green. At Step 2 it turns
  MET; an unrequired MET target is rc 1 until it is required, so the same pull request (behaviour 14) makes the
  list `all` in this step. After Task 10 no task adds a target (Task 11 adds a mode, `--acceptance`), so `all`
  never meets a target written red.
- [ ] **Step 4 (mutations):** `served_root` ignoring the variable; the refusal dropping the remedy; the seed
  comparison weakened to "has a tray".
- [ ] **Step 5:** wiring pins; commit; **Footer**.

**FAILS IF:** with `EXPLAINER_SERVE_ROOT` set, a compose reads or writes under `~/explainers`; an empty root
with the seed as `--source` does not yield a page with `id="qbox"`; `closure-skill` is no longer MET; target 16
is NOT MET; or the contract still names `bootstrap-explainers.sh` as a step.

---

## Slice S7 — the acceptance run and the record

### Task 11: The acceptance run (done item 3; spec §6)

**Files:**
- Modify: `scripts/check-explain-wave1.py` (`--acceptance`), `scripts/mutations/check-explain-wave1.json`
- Create: `docs/marketplace/wave-1-acceptance.md` (the record: generated by the command, pasted, never typed)

**Mutation manifests touched:** `check-explain-wave1.json`.

**Interfaces (produces):** `python3 scripts/check-explain-wave1.py --acceptance --world <dir> [--port <n>]`.
- It uses `mkt_isolate` as a LIBRARY, the way `scripts/mkt_stage.py:85` does (`from mkt_isolate import
  CannotRun, World, build_world, preflight, run_isolated`), never its CLI per step: the CLI's `main` calls
  `build_world` on every invocation (`mkt_isolate.py:483-512`), and `build_world` refuses a root that is not
  empty (`:181`), so a second CLI call into one world — or a first call after the repository was written into
  it — cannot run. The order, once each: `build_world(<dir>/world, ALLOW)` on an empty directory; `preflight(world,
  port)` with the chosen port, any reason → CANNOT RUN; then the `wave1_tree` plus the seed page is written into
  `<world.root>/repo` and `git init`-ed; then the steps below run as `run_isolated(world, argv,
  cwd=<world.root>/repo, timeout)` calls (`:431`; it re-checks `boundary` and `measured` itself, and requires `cwd`
  inside the world root). The port is one the command found free and is never 7391.
- **`ALLOW`, the world's programs, is a named constant** (r3 fold): `python3`, `git`, `node`, `sh`, `lsof`, `ps`,
  `sleep`, `mktemp`. Measured on a copy of `2bd869b9`: with these eight, all six suites exit 0 inside a world
  (`page_chrome.py` 241/241, `page_markup.py` 207/207, `fixture_git.py` 60/60, `explainer-serve.py` 343/343,
  `ask_answerer.py` 127/127, `brief-compose.py` 265/265). With only `python3` and `git`, three of them fail on a
  program the world lacks. The executor re-measures on the wave-1 tree. A suite that fails for a missing program
  names it, and the list grows by that one name, never by a directory.
- **⟳ r3 fold (Phase 6) — what the record is used for, and what it is not.** The design keeps `mkt_isolate`
  unchanged and uses exactly two things from it to judge the run: `RunRecord.opened` and `foreign_paths`. It
  judges NO `unobservable` entry. The reasons are measured, and the block below re-runs them
  (`docs/reviews/coordinator/architecture-review-2026-11-29-w1plan-acceptance-run.md`):
  - **The env cannot carry the page root or the port.** `run_isolated` passes `world.env` plus the run token and
    nothing else, and `boundary` refuses a `World` whose env holds a key outside `ENV_KEYS`. So
    `EXPLAINER_SERVE_ROOT` and `EXPLAINER_SERVE_PORT` are never put into `world.env`. A process INSIDE the world
    sets them for its own children.
  - **The forked server's reads are in the driver's record.** `start()` forks, the child keeps the audit hook
    and the run token, and the page it serves appears in the driver's `opened`.
  - **The record never names a server that outlives it.** `read_audit` asks `alive()` only of pids that wrote a
    `start` event, and a forked child writes none. So no `outlived the record` entry exists for the server, and
    the plan makes no claim about one. The acceptance command looks from OUTSIDE instead (the design, below).
  - **A suite's record holds the suite's top process only.** The suites start their child Pythons with an env
    that drops the run token. Measured: each of the six suites' records carried ONE pid, and three of the six
    (`fixture_git.py`, `explainer-serve.py`, `ask_answerer.py`) carried an `earlier:` entry for their own
    children. So an `earlier:` or `python:` entry is ordinary for a suite and is never NOT MET. It is printed.
  - **The design.** Steps 3 and 4 are ONE `run_isolated(world, ["python3", "<world.root>/tmp/drive.py", "<port>"],
    cwd=<world.root>/repo, timeout)` call. `drive.py` is written by the command from a constant of
    `check-explain-wave1.py` into the world's `tmp/` (it is not a copied file, and it holds no path: it reads the
    port from `argv` and the repository from its cwd). It builds `env = {**os.environ, "EXPLAINER_SERVE_ROOT":
    "<cwd>/docs/explainers", "EXPLAINER_SERVE_PORT": "<port>"}`, creates the empty page root, then with that env:
    composes the fragment with `--source` the seed page; starts the server; `GET`s the page with `urllib`; reads
    the server's pid from `--status`; runs `--stop`; and waits (bounded, 10 s) until that pid no longer exists.
    It prints one JSON line per sub-step, the pid among them, and exits only after the wait.
  - **The survivor check is the command's, from outside the world.** After that `run_isolated` call returns, the
    command takes the pid from `drive.py`'s JSON line and checks two things itself: `os.kill(pid, 0)` raises
    `ProcessLookupError`, and a connection to `127.0.0.1:<port>` is refused. Either one failing is step 4 NOT MET
    (`server outlived the driver: pid <n>, port <p>`), whatever `drive.py` printed about its own wait. The command
    then kills that pid, so a failed run leaves no server behind.
  - Steps 1 and 2 are one `run_isolated` call per suite: each suite builds its own temporary page roots and ports
    (Task 9), so it needs no variable from the world.
  - Steps 5 and 6 read the copied files from outside the world (`exec_edges` over the copy); they run no
    command in it.
- **The step-7 rule is the library's, imported, with one named exemption.**
  `leaks = foreign_paths(record.opened, base_prefix, world.root)` for every record, minus `EXEMPT = {os.devnull}`.
  - `base_prefix` is read once, by `run_isolated(world, ["python3", "-c", "import sys;print(sys.base_prefix)"],
    …)`: the world's own Python says where its stdlib is. `sys.prefix` is the world root there and is not used.
  - `foreign_paths` allows a path inside the world root, and a path inside `base_prefix` with no
    `site-packages` or `dist-packages` component (the stdlib and its `.pyc` files). Everything else is returned.
  - `os.devnull` is the one exemption. `detach_streams` opens it for the forked server, and the suites open it
    too. Measured: after `foreign_paths`, `/dev/null` is the ONLY path left, in the server's record and in all
    six suites' records. The real server does not open `mime.types` (it never calls `mimetypes`).
  - Any other path is step 7 NOT MET, naming the path. A system file a later change makes the server read is a
    failure to look at, not a bound: the exemption grows by one named path in a reviewed change, never by a
    directory.
- **`acceptance(tree, world_dir, port, iso=mkt_isolate)` is the one function**, so the suite can run it two ways:
  - **the stub world**: `iso` is a stand-in whose `build_world`, `preflight` and `run_isolated` count their
    calls, record `set(world.env)` and `cwd` at each call, and return canned `RunRecord`s. `foreign_paths` stays
    the real one. No process runs.
  - **the small world**: the real `mkt_isolate`, a real world under the suite's temp directory, and `tree` a
    fixture set of a few tiny scripts: suites that exit at once with a chosen rc, a composer, and a server that
    forks the way `start()` does. Its port is one the suite found free.
  The live run is `acceptance(wave1_tree, …)` with the real library.

**The premises, as code (r3 fold).** This block runs today, on a copy, through the real `run_isolated` and the
real server. Every fold of Task 11 re-runs it before it writes a sentence about what the record holds, and
Step 1 turns each numbered assertion into a suite case in the small world.

```python
# Task 11's premises about `mkt_isolate` and the forked server. Run from a repository root (a copy is enough):
#   python3 <this block> <an empty directory outside the repository>
import json, os, shutil, socket, sys
from pathlib import Path
sys.path.insert(0, "scripts")
import mkt_isolate as M

DRIVE = '''
import json, os, subprocess, sys, urllib.request
port = sys.argv[1]; root = os.path.join(os.getcwd(), "docs", "explainers"); os.makedirs(root)
open(os.path.join(root, "p.html"), "w").write("<html></html>")
env = {**os.environ, "EXPLAINER_SERVE_ROOT": root, "EXPLAINER_SERVE_PORT": port}
def serve(*a):
    return subprocess.run([sys.executable, "scripts/explainer-serve.py", *a], env=env, capture_output=True, text=True)
serve()
got = urllib.request.urlopen(f"http://127.0.0.1:{port}/p.html", timeout=5).status
pid = [int(l.split(":", 1)[1].split()[0]) for l in serve("--status").stdout.splitlines() if l.startswith("pidfile")][0]
print(json.dumps({"get": got, "pid": pid}))          # no --stop: the server is left running on purpose
'''
with socket.socket() as s:
    s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
world = M.build_world(Path(sys.argv[1]) / "world", ["python3", "git"])
assert M.preflight(world, port) == [] and port != 7391
repo = world.root / "repo"; repo.mkdir()
shutil.copytree("scripts", repo / "scripts"); shutil.copytree(".agents", repo / ".agents")
(world.tmpdir / "drive.py").write_text(DRIVE)
base = M.run_isolated(world, ["python3", "-c", "import sys;print(sys.base_prefix)"], repo, 60).stdout.strip()
rec = M.run_isolated(world, ["python3", str(world.tmpdir / "drive.py"), str(port)], repo, 120)
out = json.loads(rec.stdout.strip().splitlines()[-1]); pid = out["pid"]
try:
    assert set(world.env) == set(M.ENV_KEYS)                                    # the env carried neither variable
    assert out["get"] == 200 and (repo / "docs/explainers/p.html").exists()     # ...and the server still used them
    assert not (world.home / "explainers").exists()
    # 1. the forked server's reads ARE in the driver's record
    assert any(p.endswith("docs/explainers/p.html") for p in rec.opened)
    assert any("http" in Path(p).parts and "server" in Path(p).name for p in rec.opened)
    # 2. the record does NOT name the survivor; only a look from outside does
    assert M._alive(pid) and not any(u.startswith("outlived the record") for u in rec.unobservable)
    with socket.socket() as s:
        assert s.connect_ex(("127.0.0.1", port)) == 0
    # 3. the rule step 7 uses, and all it leaves of a real server's record
    assert M.foreign_paths(rec.opened, base, world.root) == [os.devnull]
    assert M.foreign_paths([base + "/lib/python3/site-packages/x.py", "/usr/lib/python3/dist-packages/x.py"], base, world.root)
    assert M.foreign_paths([str(Path("scripts/mkt_isolate.py").resolve())], base, world.root)   # the source repository
finally:
    os.kill(pid, 15)
print("task 11 premises: ok — base_prefix", base)
```

- Steps, each printed as `STEP <n> <name>: rc <observed> (expected <e>) — MET|NOT MET`:
  1. `page_chrome.py`, `page_markup.py`, `fixture_git.py`, **`explainer-serve.py`** `--self-test`: rc 0, no
     `NOT RUN:` line (the server's by spec §5, "exit 0 with every case run").
  2. `ask_answerer.py`, `brief-compose.py` `--self-test`: rc 4, `NOT RUN:` lines exactly Task 9's table.
  3. (in `drive.py`) `brief-compose.py` composes a two-line fragment with `--source` the seed page: rc 0; the page
     is under `<repo>/docs/explainers`.
  4. (in `drive.py`) The server starts; `GET` of the composed page returns 200; the body holds `id="qbox"`;
     `--stop` rc 0; the server's pid is gone before `drive.py` exits.
  5. Every command the delivery contract runs resolves from the repository root (read from the contract with
     `exec_edges`, not from a list).
  6. The files the contract NAMES and the set lacks, each with its count (reported, not judged).
  7. Over EVERY record of the run: `foreign_paths(record.opened, base_prefix, world.root)` minus `EXEMPT` is
     empty (a path left is NOT MET, naming the path and the step whose record held it); no environment variable
     in the world names this repository's path; no copied file holds an absolute path into this repository.
- **Bounds, printed with the result and never judged.** Each record's `unobservable` entries are printed under
  its step, whole. Two are stated in words as well: (a) the reads of a suite's child Pythons are not in the
  suite's `opened`, so step 7 judges each suite's top process and the whole of `drive.py`'s record; (b) a process
  a step left running that opens nothing more is seen by nothing here except step 4's check of the server's pid.
- It always prints `mkt_isolate.py`'s four `ALWAYS` lines with the result (spec §6, *What the run can observe*).
- rc 0: every step MET. rc 1: a step NOT MET. rc 2 `CANNOT RUN`: no world, no free port, `mkt_isolate.py` absent.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The run passes | the live tree after S6 | rc 0; seven steps MET; the `ALWAYS` lines and each record's `unobservable` entries printed |
| 2 | A wrong rc | the small world; a fixture set whose `page_chrome.py` suite prints a `NOT RUN:` line and exits 4 | step 1 NOT MET; rc 1 |
| 3 | A missing tray | the small world; a fixture composer whose page lacks `id="qbox"` | step 4 NOT MET |
| 4 | A read outside the world | the small world; a fixture suite that opens a file of the source repository | step 7 NOT MET, naming the path and the step |
| 5 | It cannot start | `--port` naming a port in use; a world path that is not writable | rc 2; `CANNOT RUN`; never rc 0 |
| 6 | Port 7391 | `--port 7391` | refused, rc 2 |
| 7 | One world, many steps | the stub world, over the fixture set | `build_world` is called exactly once per run, before the repository is written (the stub's count); every recorded `cwd` is inside `world.root` |
| 8 | The page root and port reach the server | the small world | `set(world.env) == set(ENV_KEYS)` before each `run_isolated` call; the composed page is under `<repo>/docs/explainers`; `<world.home>/explainers` does not exist |
| 9 | A server that outlives the driver | the small world; a fixture `drive.py` that skips `--stop` and still prints that its wait succeeded | step 4 NOT MET (`server outlived the driver`, naming the pid and the port), from the command's outside check alone; the pid is gone when `acceptance` returns |
| 10 | A read during the `GET` is captured | the small world; a fixture server whose `GET` handler opens a file of the source repository | step 7 NOT MET, naming the path — the forked server's read is in the driver's record |
| 11 | The stdlib rule, at both of its edges | the stub world; four canned records, each with one path in `opened`: a `.pyc` under `base_prefix`; `os.devnull`; a file under `<base_prefix>/…/site-packages/`; `/etc/hosts` | step 7 MET, MET, NOT MET, NOT MET — the last two naming the path |
| 12 | Unobservable entries are reported, not judged | the stub world; a canned suite record whose `unobservable` holds an `earlier:` and a `python:` entry | rc 0; both entries printed under that step |

- [ ] **Step 1 (red):** behaviours 2–12 as suite cases, each in the world its row names (the stub world or the
  small world), plus the premise block's three numbered assertions as small-world cases. Expected: `[FAIL]`.
- [ ] **Step 2 (green):** implement.
- [ ] **Step 3 (the run):** `python3 scripts/check-explain-wave1.py --acceptance --world "$(mktemp -d)"`.
  Expected: rc 0. Write its whole output, the commit it ran against and the clock time into
  `docs/marketplace/wave-1-acceptance.md`.
- [ ] **Step 4 (mutations):** step 2 accepting rc 0; step 4 not reading the body; step 7's path check dropped
  (behaviours 4 and 10); CANNOT RUN returning 0; `build_world` called per step (behaviour 7); the command's
  outside survivor check dropped (behaviour 9 — `drive.py`'s own word is then believed); step 7 exempting
  everything under `base_prefix` instead of calling `foreign_paths` (behaviour 11, the site-packages record);
  `EXEMPT` widened to `/etc` (behaviour 11, the `/etc/hosts` record); the `unobservable` entries not printed
  (behaviour 12); `EXPLAINER_SERVE_ROOT` put into `world.env` (behaviour 8 — the real `boundary` then refuses
  the world and the run goes CANNOT RUN).
- [ ] **Step 5:** wiring pins; commit; **Footer**.

**FAILS IF:** any step's rc is not the stated one; the page is served without `id="qbox"`; any record's `opened`
holds a path that `foreign_paths` returns and `EXEMPT` does not name; the server's pid is alive or its port
answers after `drive.py`'s record ends; the server's start and `--stop` are not inside one record; either
narrowing check finds this repository's path; or a run that could not start is recorded as anything but
CANNOT RUN.

### Task 12: The component row, and the ticks (done item 4; spec §7)

**Files:** Modify `docs/marketplace/spend-log.md`, `docs/roadmap-to-launch.md`, `docs/backlog.md`,
`docs/explainers/2026-11-23-brief-publishable-components.fragment.html` (edited) and
`docs/explainers/2026-11-23-brief-publishable-components.html` (recomposed, never hand-edited) — the
steering page (spec §7: "the steering page's table gains a `measured` grade for wave 1's own cost only"). The
steering page is `docs/explainers/2026-11-23-brief-publishable-components.html`; no generator owns it — it is
composed by `scripts/brief-compose.py` from `docs/explainers/2026-11-23-brief-publishable-components.fragment.html`.
So the fragment is edited and the page is recomposed with `brief-compose.py`; the `.html` is never hand-edited.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Both rows exist and re-derive | the re-derivation script over `spend-log.md` | each row's minutes equal the sum of its listed runs; it exits 1 naming a row that is absent or off |
| 2 | The steering page grades wave 1 measured | the composed page | the waves table's wave-1 row, and the "What was measured and what was inferred" table, carry `<span class="tag tm">measured</span>` for wave 1's own cost and cite the spend-log row; every other wave's grade is byte-identical to before |
| 3 | The page was composed, not typed | `brief-compose.py` over the fragment | the output equals the committed `.html` |

- [ ] **Step 0 (red):** write the re-derivation script (scratch, its text pasted into the pull request) and run
  it before the rows exist: it must exit 1 naming both rows absent. Grep the composed page for a wave-1
  `measured` tag: none today.
- [ ] **Step 1:** add the row **Wave 1 component work**: every run of Tasks 1 and 6–11 (the cut runs of Tasks
  2–5 are the other row), summed minutes, runs, review rounds, elapsed time labelled.
- [ ] **Step 2:** beside it, the argued price it is divided by, and what that price covers: **4.75 h** for the
  8 components (spec §3) and, separately, **4.0 h** for the work §8's answers added (Tasks 8–10, priced above).
  Record both ratios — measured / 4.75 h and measured / 8.75 h — and name the second as the one that covers the
  work the row measured (*Choices the spec left open*, 5).
- [ ] **Step 3:** re-derive both sums from the listed runs; tick the roadmap's wave-1 block; close the backlog
  rows this wave closed; state that waves 3–7 are re-priced only after wave 2 (H4).
- [ ] **Step 3b:** edit the steering fragment (behaviour 2) and recompose the page with `brief-compose.py`;
  check behaviour 3.
- [ ] **Step 4:** every document guard CI runs; commit; **Footer**.

**FAILS IF:** either row is absent when wave 2's plan is started; the component row does not state the price it
was divided by and the components that price covers; a time is not a clock time; a sum cannot be re-derived
from its listed runs; or the steering page's wave-1 cost is not graded `measured`, or another wave's grade changed.

⟳ 2026-12-02 (S7 review round 3): the clause "the steering page's wave-1 cost is not graded `measured`" is
**NOT MET for wave 1**, for the same reason as Task 7's `date` clause: the times were reconstructed from transcripts,
so the steering page grades the cost `reconstructed`, not `measured`. The clause is unchanged; backlog #788 covers both.

---

## Human steps

| # | Step | When | Why it is the owner's |
|---|---|---|---|
| W1-H1 | Read *Choices the spec left open* and overturn any | before Task 1 is dispatched, or at the review's convergence notice | Choices 1, 2 and 5 are decisions the spec handed to the plan; 6 and 7 may move the goal |
| W1-H2 | Say whether wave 1 runs a tier-A re-run of the skill (a headless model call on the stranger account) | before S7 | It spends on an outside account; this plan runs none |

No slice deploys, deletes or spends. Merges follow `check-merge-ready.py --pr <N>`; a HOLD goes to the owner.

## Before every push

1. Every `python3 scripts/check-*` step of `.github/workflows/ci.yml`, taken from the file.
2. `python3 scripts/check-selftest-counts.py --changed`, `python3 scripts/check-fixture-variation.py`,
   `python3 scripts/check-ratchet-contract.py`.
3. The all-manifest anchor resolve, then `python3 scripts/check-plan-code.py --mutate . --only <script>` for
   each script the slice edits.
4. `python3 scripts/check-explain-wave1.py --run --require <the CI step's list>`; read its rc.
5. Push with an explicit refspec from the worktree; open the DRAFT pull request at the slice's start.

## Post-Plan Gate

Dual adversarial review of this document to convergence or the round cap (`docs/process-checklists.md`,
*Post-Plan Gate*): both halves in round 1, alternating after. ⟳ r2 fold — the checklist's own steps, each a
`TaskCreate` item made when the plan was saved and marked `completed` with `TaskUpdate` only when done:
1. Run the dual adversarial review of the plan (Codex + Claude, independent).
2. Save each round under `docs/reviews/{codex,claude,coordinator}/explain-wave1-plan-r<N>-*.md`; iterate to
   convergence or the round cap (`docs/review-method.md` §0 Q4c — from round 4 findings are FILED unless a
   BLOCKER).
3. Address all Blocking/High; record Medium/Low dispositions in the round's coordinator document.
4. Convergence — a full re-review round with no new Blocking/High? YES → **notify the human (`PushNotification`,
   one line, leading with W1-H1)** and proceed. NO at round 3 → file the rest per §0 Q4c, notify, and proceed. A
   goal-affecting ambiguity → notify and WAIT.
5. Clear `.claude/plan-gate-pending` (if the write hook made it) — only then is any task dispatched.
The reviewers are asked to refute, in particular: that S1's required list can only grow; that Task 3's trust
rule cannot execute a file it refuses; and each line of *Choices the spec left open*.

During execution, every task ends with *The standard per-task footer* (Global Constraints): task tracking,
red first, both review halves per task with their saved artifacts and coordinator dispositions, and the
spend-log line. A task is not done until its footer is.

## Choices the spec left open

Each is this plan's choice, stated so it can be overturned. None was taken silently.

1. **Q4-A's mechanism.** The spec allows "`EXPLAINER_SERVE_ROOT` or a shipped, project-relative bootstrap".
   This plan takes the variable and ships no bootstrap. Reason: one `~/explainers` symlink cannot be per project
   for two projects on one machine, and a shipped bootstrap would be a ninth component. Found on the way:
   `brief-compose.py` reads `~/explainers` with no override today, while the server and `ask_answerer.py`
   honour the variable; Task 10 makes them one rule. **The variable is Q4-A's "replacement", and it joins the
   set** as code in three members (`explainer-serve`, `ask-answerer`, `brief-compose`) and one contract sentence
   (`contract-explainer-delivery`), all already in §3's set; target 16 `page-root-per-project` is the case
   that proves it (Task 10). Nothing in the code needs a bootstrap: no reader of the page root follows or
   creates a symlink.
2. **How the first page gets its tray** (the spec: "the plan must say"). A seed page inside the
   `skill-explain-topic` directory, passed with `--source`. It is not S2's 8 h public-bar fix (compose without
   a source page). Priced 0.5 h, argued.
3. **The form of the set's declaration and of both commands** (Q3-A): a `subsets` object in `components.json`,
   read by `--component-closure --subset` and by `--closure --subset`; the set's name is `explain-wave-1`.
4. **The subset gate does not run the whole-package checks that need `node_modules`.** The spec records that
   `--closure` was CANNOT RUN for that reason; it does not say whether the subset mode inherits them.
5. **What the component row is divided by.** The spec says each *component* an answer adds brings its argued
   figure; the answers added work and no component. This plan prices that work (4.0 h) and records both ratios.
   Which ratio re-prices waves 3–7 is the owner's (W1-H1).
6. **`explainer-serve.py --self-test` in a wave-1-only tree: rc 0, as spec §5 says** ("exit 0 with every case
   run"). Not a choice any more (r1 fold, owner's Q7-A: the self-tests build their own fixtures). The server's
   two archive cases read real pages today (`explainer-serve.py:3644-3645`, `:3648-3649`); Task 9 makes them
   ONE fixture case driven at two page roots, and moves the real-file reads to `regen-pages.py`'s suite, which
   owns the archive. Every server case can get a fixture — `retired_target` decides by name (`:340`, `:1068`,
   `:1094`) — so no spec erratum is written. rc 4 remains for `ask_answerer.py` and `brief-compose.py` only
   (Task 9's table).
7. **The skill's 1 h.** H4 makes `skill-explain-topic` pay its public bar, whose basis in the inventory is one
   tier-A re-run, a model call. The spec's acceptance run composes from a fragment and calls no model. This
   plan runs no model call and asks (W1-H2).
8. **Which runs are "the cuts".** Tasks 2–5 are the cuts' row; Tasks 1 and 6–11 the component row. Task 1's
   instruments serve both, and are counted with the components.
9. **The server reads the runner's source instead of importing it.** The spec describes the prototype's mutual
   import as a property, not a requirement; the trust rule's "declares itself a runner" is then checked without
   executing the file.
10. **Two suite-guard flags in one file.** The spec names the loss of the two-file separation as a cost of
    A1; Task 2 keeps two flags so one mutant does not disarm both guards: the moved copy-write readers
    (`regen-pages.py:236`, `:534`, `:536` today) read `_COPY_IN_SUITE`; the server's `_suite_owns` keeps
    `_IN_SUITE`; the runner's `fresh` (`:441`) keeps the runner's own `_IN_SUITE`. Behaviour 4 drives each flag
    off with the other on.
11. **The 9 components of `gen-features-page`'s target.** The spec gives the count and the hours; the names in
    target 3 were derived on 2026-11-29 by removing the generator's edge to the hook from today's graph
    (9 components, 6.25 h — the spec's figures). Task 5 Step 3 measures them on the real edit.
12. **The `--stop` order.** The spec requires that `--stop` and `--status` work under a bad registration and
    does not say how; the refusal is on the start path only (Task 1, Task 3 behaviour 11).

## Self-review notes

- **Spec coverage.** §2 done item 1 → Task 1 (instrument), Task 3 (met); item 2 → Task 6; item 3 → Task 11;
  item 4 → Tasks 7 and 12. §5's nine red-before lines → targets 1, 3, 5–13 (the server's suite: target 13, rc 0,
  Task 9); its six regression guards → Task 5 (two), Task 3 behaviours 5, 6 and 13, target 4. §6's two
  FAILS IF → Task 6 behaviours 1 and 2. §8 Q1 → Tasks 2–5; Q2 → nothing built (recorded in Task 7); Q3 → Tasks
  1 and 6; Q4 → Task 10; Q7 → Task 9; Q8 → Task 8.
- **Code that was run (r3 fold, Phase 6).** All five fenced blocks were re-extracted from this file and run on a
  `git archive` copy of `2bd869b9` (`git init` + `git add -A` on the copy) on 2026-11-29, Python 3.14.4, macOS:
  both JSON blocks parse; the closure algorithm gives `skill-explain-topic` 22, `explainer-serve` 20,
  `gen-features-page` 20, `regen-pages` 20, `brief-compose` 3 components; the footer-ids block prints
  `footer ids: ok`; the Task 11 premise block prints `task 11 premises: ok`. Also run, and not in a block: the six
  suites through `run_isolated` with `ALLOW` (rc 0 each, residue after `foreign_paths` only `/dev/null`); a later
  record while a survivor served a `GET` (the library adds an `earlier:` entry and the page is not in that
  record's `opened`); `check-review-rounds.py` on a copy with a Codex-only behaviours half, without and with the
  coordinator file. **Not run:** the acceptance command itself (it does not exist yet); anything on Linux.
- **Code that was run (r2 fold).** The three fenced blocks were re-extracted and run on a `git archive` copy of
  `3c62863b` (`git init` + `git add -A` on the copy) on 2026-11-29: both JSON blocks parse; the algorithm gives
  `skill-explain-topic` 22, `explainer-serve` 20, `gen-features-page` 20, `regen-pages` 20, `brief-compose` 3
  components — the spec's *Today* column (hours not re-summed this round). The r2 fold's one empirical premise
  was also run: a CPython audit hook installed before `os.fork()` fires in the child (the child's `open` was
  logged under the child's pid), which is what puts the forked server's reads into `drive.py`'s record (Task 11).
- **Code that was run (r1 fold, re-run).** All three fenced blocks were re-extracted from this file and run on a
  `git archive` copy of `9bed395c` (a `git init` + `git add -A` on the copy, because `component_files` calls
  `git ls-files`) on 2026-11-29: the two JSON blocks parse; the algorithm gives `skill-explain-topic` 22
  components / 15.75 h (14 outside the set); `explainer-serve` and `regen-pages` 20 / 14.75 h; `brief-compose`
  3 / 1.5 h. On a second copy with only `gen-features-page.py`'s edge to `regen-features-page` removed (cut D):
  `regen-pages` 19 / 14.25 h and `gen-features-page` 9 / 6.25 h — so the runner's drop to 19 is cut D's (Task 5),
  not cut A's (Task 3). First run (pre-fold), against the tree of
  `0deb12c5` on 2026-11-29: `skill-explain-topic` 22 components / 15.75 h; `explainer-serve`,
  `gen-features-page` and `regen-pages` 20 / 14.75 h; `brief-compose` 3 / 1.5 h — the spec's *Today* column.
  The two JSON blocks parse. No other block is runnable before its task: every command line names a mode that
  does not exist yet.
- **Not measured by this plan:** the case counts of the suites (the spec's 343, 123, 62 and 4 are the
  prototype's at `20e8de5b`; tasks pin differences, not totals); how long `tracked_tree` takes; whether
  `check-selftest-counts.py` has a manifest.
