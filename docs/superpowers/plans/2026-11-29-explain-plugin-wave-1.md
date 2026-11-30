# Explain plugin, wave 1 — implementation plan (slices S1–S7)

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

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
| 5 | `get-root` | R | `wave1_tree`; `GET /` | 200 and the page list | no HTTP response | S3 |
| 6 | `refresh-no-registration` | R | `wave1_tree`; `POST /regenerate` `{"page": "goals"}` | **400**; body contains `no page runner is registered` | 500 | S3 |
| 7 | `refresh-generator-absent` | R | `wave1_tree` + registration + stand-in runner, no generator; same request | **404**; first line exactly `not installed: goals — NOT REBUILT.`; no `runner-started` file | not reachable | S3 |
| 8 | `refresh-unknown-key` | R | tree of 7; `{"page": "../x"}` | **400** naming the legal set (`goals`) | not reachable | S3 |
| 9 | `bad-registration-refuses-start` | R | `wave1_tree` + a registration naming (a) `brief-compose.py`, (b) a file that is absent; start | each: rc **2**, a line beginning `FAIL:` that contains `scripts/explainer-pages.json` | starts, rc 0 | S3 |
| 10 | `stop-under-bad-registration` | R | tree of 7, server started; the registration is then overwritten with 9(a); `--status`, then `--stop` | `--status` rc 0; `--stop` rc 0 and the port stops answering | NOT RUN today (no registration exists) | S3 |
| 11 | `generator-suite-without-hook` | R | `tracked_tree` with `.claude/hooks/regen-features-page.sh` dropped; `gen-features-page.py --self-test` | rc 0 | rc 1 | S4 |
| 12 | `hook-suite-without-hook` | R | same tree; `check-regen-features-hook.py --self-test` | rc 1, four `[FAIL]` lines | the script is absent | S4 |
| 13 | `server-suite-wave1-only` | R | `wave1_tree`; `explainer-serve.py --self-test` | rc 4; its `NOT RUN:` lines are exactly Task 9's two names; no traceback | rc 1 | S6 |
| 14 | *the ratchet* | — | `--run --require <list>` when a target outside the list is MET | rc 1; that target's line ends `— add it to --require` | — | S1 |
| 15 | *a required target cannot run* | — | `--run --require get-root` where no free port can be found | rc 2; `NOT RUN: get-root — …` | — | S1 |

Targets `subset-gate-closed` and `subset-gate-fires` (done item 2) join in Task 6, which owns their mode.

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
- [ ] **Step 3 (Part A, the measured figures):** run behaviours 1–4 by hand and paste the output into the pull
  request. Expected today: 1, 2 and 3 exit 1 with the *Today* column's figures; 4 exits 0. A figure that differs
  from the spec's *Today, measured* column STOPS the task.
- [ ] **Step 4 (Part B, red then green):** write the suite of `check-explain-wave1.py` first (each rule at two
  observations; each fetch against the stand-in server; behaviours 14 and 15), watch it fail on a missing
  implementation, then implement.
- [ ] **Step 5 (Part B, the red evidence):** run `python3 scripts/check-explain-wave1.py --run --require
  closure-brief-compose`. Expected: rc 0; `MET: closure-brief-compose`; every R target `NOT MET` with the
  *Today* column's observation, except 10 and 12 `NOT RUN` for the reason shown. Paste the output into the pull
  request. An R target that is MET today is a target that cannot fail: STOP.
- [ ] **Step 6 (mutations):** `check-shipping-sets.json` — Markdown exec edges dropped from `file_edges`;
  "one file brings the whole component" replaced by "only that file"; equality replaced by subset-of;
  the `subsets` package check removed. `check-explain-wave1.json` — the ratchet dropped; a NOT RUN required
  target read as MET; the 404 rule accepting a 400; the first-line rule reading "contains" instead of
  "first line equals". Each names the case that goes red.
- [ ] **Step 7 (CI and the record):** add two CI steps after `check-shipping-sets self-test`:
  `python3 scripts/check-explain-wave1.py --self-test` and `python3 scripts/check-explain-wave1.py --run
  --require closure-brief-compose`. Rewrite backlog row 762 as done by this pull request; add the roadmap block.
- [ ] **Step 8:** wiring pins; commit with explicit paths.

**FAILS IF:** `--component-closure … skill-explain-topic --subset explain-wave-1` on today's tree does not exit
1 with exactly 14 `outside:` lines and the summary `22 components, 15.75 h next-project`; or the run of Step 5
reports any R target MET; or a target of the table has no case for both a met and a not-met observation; or the
three Refresh states (6, 7, and "everything present", which is the server's own suite in this repository), the
bad-registration refusal (9) and the `--stop` order (10) are not each a named target.

---

## Slice S2 — the serve copy's code moves into the server

### Task 2: Move the serve copy (spec §5 table row 3; §8 Q1-A1)

A move, not a change: the text is unchanged except `ROOT` → `REPO`. No target turns green here; the server
still names the runner in `REGEN_RUNNER` and the tables.

**Files:**
- Modify: `scripts/explainer-serve.py` (receives the code; `_REGEN_MOD` and `_regen` are deleted; `serve_state`
  calls the functions directly)
- Modify: `scripts/regen-pages.py` (the definitions leave; it binds each name from the server module it
  already loads in `regenerable`)
- Modify: `scripts/mutations/explainer-serve.json`, `scripts/mutations/regen-pages.json`

**Mutation manifests touched:** the 6 entries of `regen-pages.json` that anchor in the moved code (`fetch_master`
never fetches; the fetch's second guard; `fetch_master` into any checkout inside the suite; `move_serve_copy`
to any destination; `_suite_may_write` admits any path; `serve_copy_path` answers a fixed outside directory)
move to `explainer-serve.json`. The server's entry "the suite does not arm regen-pages' refusal" is re-bound.

**Interfaces:**
- Moves, signatures unchanged: `CannotRun`, `_env`, `_git`, `_stop_git`, `_brief`, `lock_hint`, `main_of`,
  `_suite_may_write`, `fetch_master`, `_real_dir`, `tree_lock`, `_is_this_repository`, `serve_copy_path`,
  `move_serve_copy`, `_inside_suite_tmp`, `refresh_serve_copy`, and the 13 constants they read (spec §9, step 2).
- **Two suite guards stay two.** The server's `_suite_owns` keeps reading `_IN_SUITE`. The moved
  `_inside_suite_tmp` reads its own flag, renamed `_COPY_IN_SUITE`, so a mutant of one flag leaves the other
  guard standing. Both suites set both flags.
- `regen-pages.py` keeps each moved name as a module attribute bound from the server
  (`refresh_serve_copy = _server().refresh_serve_copy`, and so on), so its callers and its suite are unchanged.
- The cases the 6 moved mutations name move to the server's suite under the same names.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Pages are served from the serve copy | this repository, any tracked page `GET` | byte-identical to today's response (the existing serve-copy cases, unchanged) |
| 2 | The server no longer loads the runner to serve a page | a tree with `regen-pages.py` removed, `GET /` | 200 (today: no response) |
| 3 | A suite write outside the suite's directory is refused | each of the 6 moved cases | as today, now in the server's suite |
| 4 | One flag does not disarm both guards | `_COPY_IN_SUITE = False` with `_IN_SUITE = True`, a write outside | `_suite_owns` still refuses |
| 5 | The runner still refreshes the copy | `regen-pages.py`'s own serve-copy cases | unchanged, through the bound names |

- [ ] **Step 1 (red):** add behaviours 2 and 4 to the server's suite. Run it. Expected: both `[FAIL]`.
- [ ] **Step 2:** record both suites' case counts, then move the code with a script, so the edit is repeatable
  and the moved text can be diffed against its source.
- [ ] **Step 3 (green):** both suites rc 0. The sum of the two declared counts equals the sum before plus the
  2 new cases; the server's count rose by the moved cases plus 2, the runner's fell by the moved cases.
- [ ] **Step 4:** move the 6 manifest entries; re-bind; all-manifest anchor resolve;
  `check-plan-code.py --mutate . --only scripts/explainer-serve.py` and `--only scripts/regen-pages.py`.
- [ ] **Step 5:** `python3 scripts/check-explain-wave1.py --run --require closure-brief-compose` still rc 0
  (no R target may turn MET here except `get-root`; if it does, add it to `--require` in this pull request).
- [ ] **Step 6:** wiring pins; commit.

**FAILS IF:** a tracked page's response in this repository differs from master's; either suite exits non-zero;
the summed case count is not the sum before plus 2; or `git diff` of the moved definitions against their
source shows any change other than `ROOT` → `REPO` and the flag's name.

---

## Slice S3 — registration (cut A)

### Task 3: The tables move to the runner; the server registers what is installed

Spec §5 (*What each cut must keep true*, the trust rule), §8 Q1-A.

**Files:**
- Modify: `scripts/explainer-serve.py` (`REGENERABLE`, `PAGE_SOURCES`, `REGEN_TIMEOUTS` become empty tables
  filled by `register_pages`; `REGEN_RUNNER` is deleted; `_regenerate`; `start`)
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
| 2 | Refresh, state 1 | `POST /regenerate` `{"page": "goals"}`, nothing registered | 400; body contains `no page runner is registered` |
| 3 | Refresh, state 2 | registered, the key's generator absent | 404; first line exactly `not installed: goals — NOT REBUILT.`; the runner is not started |
| 4 | Refresh, state 3 | this repository | the four keys, every response as today (existing cases) |
| 5 | Unknown key | `{"page": "../x"}`, `{"page": 3}`, no `page` | the 400 naming the legal set; the runner is not started |
| 6 | Extra fields | `{"page": "goals", "x": "--out=/y"}` | argv is exactly the four elements; the field reaches nothing |
| 7 | Malformed registration (Review Focus 1) | not JSON; a list; an extra key; `"a/b.py"`; `"../x.py"`; `"x.sh"`; empty | `BadRegistration` naming the file; `start()` rc 2, one `FAIL:` line, no traceback |
| 8 | Runner absent | `{"runner": "gone.py"}` | the same refusal |
| 9 | Not a runner | `{"runner": "brief-compose.py"}`; a marker `= 1`; a marker assigned inside a function | the same refusal; the named file was not executed (it writes a sentinel when run) |
| 10 | A bad table (Review Focus 2) | a `REGENERABLE` value `"../x.py"`; a non-literal table; an empty table | the same refusal |
| 11 | `--stop`, `--status` under a bad registration | a running server; the file is then made bad | `--status` rc 0; `--stop` rc 0, the port closes |
| 12 | A registration changed while running (Review Focus 3) | a running server with no registration; a good one is written | Refresh still answers 400 until a restart |
| 13 | The runner owns the table | `regen-pages.py`'s suite | `sorted(REGENERABLE)` is the four live keys; `regenerable()` returns it without loading the server |

- [ ] **Step 1 (red):** write behaviours 1–3 and 5–12 as cases of the server's suite, over directories the
  suite builds (a fixture registration, a fixture runner that writes a sentinel when run, fixture generators).
  Run it. Expected: each `[FAIL]`.
- [ ] **Step 2 (green):** move the tables; write the registration file; implement `register_pages` and the
  `_regenerate` branches. In this task the suite's remaining table-reading cases call `register_pages()` on the
  real `scripts/` at the top of the suite (Task 4 replaces that).
- [ ] **Step 3:** the closure: `--component-closure … explainer-serve --expect …` (behaviour 2 of Task 1) rc 0;
  `… regen-pages --expect <its 19>` — derive the 19 by running the command once without `--expect` equality in
  mind and STOP if the summary is not `19 components, 14.25 h next-project`.
- [ ] **Step 4:** `python3 scripts/check-explain-wave1.py --run` and add every target now MET to the CI step's
  `--require`. Expected newly MET: `closure-skill`, `closure-server`, `get-root`, `refresh-no-registration`,
  `refresh-generator-absent`, `refresh-unknown-key`, `bad-registration-refuses-start`,
  `stop-under-bad-registration`. One that is still NOT MET STOPS the task.
- [ ] **Step 5 (mutations):** the request's `page` passed through unchecked; a body field appended to the argv;
  the marker check dropped; the bare-name check dropped; the "exactly one key" check dropped; the 404 branch
  dropped (the runner starts); `start()` not calling `register_pages`; `stop()` calling it. Re-bind the 5 moved.
- [ ] **Step 6:** `--map` (0 gaps) and `--closure docs/marketplace/shipping-sets.json`; wiring pins; commit.

**FAILS IF:** any target of Step 4 is NOT MET; in this repository a `/regenerate` response for any of the four
keys differs from master's; the text of `explainer-serve.py` still contains `regen-pages.py` or any generator's
file name outside a fixture string the measure does not read as an edge (the closure command decides, not a
grep); or a mutation of Step 5 survives.

### Task 4: The server's suite writes its own registration

Spec §5 (*Server self-test*). After Task 3 the suite passes only where the real runner is installed.

**Files:**
- Modify: `scripts/explainer-serve.py` (the suite only), `scripts/mutations/explainer-serve.json`

**Mutation manifests touched:** `explainer-serve.json` — entries whose `expect` names a re-homed case.

**Interfaces:**
- Consumes: `register_pages(scripts)` from Task 3.
- Produces: `_fixture_registration(d: pathlib.Path) -> pathlib.Path`, suite-only: writes a `scripts/` directory
  holding a registration, a fixture runner (marker, a table of four fixture keys, bounds) and fixture
  generators, and returns it. Every case that read `REGENERABLE`, `PAGE_SOURCES` or `REGEN_TIMEOUTS` reads the
  tables registered from that directory.
- The two assertions about the REAL table — "the regenerable pages are the four live ones" and the retired
  dashboard key's absence — leave the server's suite; the runner's suite already owns the first and gains the
  second.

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
  two real-page cases Task 9 owns, by name.
- [ ] **Step 3:** behaviour 2 by hand; paste the two summaries into the pull request.
- [ ] **Step 4:** re-bind manifest entries; wiring pins; commit.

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

- [ ] **Step 1 (red):** run targets `closure-generator`, `generator-suite-without-hook` and
  `hook-suite-without-hook`. Expected: NOT MET, NOT MET, NOT RUN.
- [ ] **Step 2:** move the four cases verbatim into the new script; delete them and every mention of the hook's
  path from the generator.
- [ ] **Step 3 (green):** both suites rc 0 here; the three targets MET; add them to `--require`.
- [ ] **Step 4 (mutations, `check-regen-features-hook.json`):** the presence case passes when the file is
  absent; the "warned" case accepts a silent exit 0 (the broken hook of behaviour 3).
- [ ] **Step 5:** `--map`, `--closure`, `check-ratchet-contract.py`; wiring pins; commit.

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
  every target except `server-suite-wave1-only`.
- [ ] **Step 3 (mutations):** the subset's declaration replaced by the whole package's (behaviour 2 then
  passes silently); the set-name prefix dropped; rc 1 returned for 0 gaps. In `check-explain-wave1.json`:
  `subset-gate-fires` accepting any rc 1. **The mutation of behaviour 2 is not exempted anywhere** (spec §6).
- [ ] **Step 4:** add the CI step `shipping subset explain-wave-1 is closed`; wiring pins; commit.

**FAILS IF:** behaviour 1 does not exit 0 with `0 gaps`; behaviour 2 does not exit 1 with exactly that line and
`1 gaps`; or rc 2 is read as either.

### Task 7: The cuts' row (spec §7, first bullet)

**Files:** Modify `docs/marketplace/spend-log.md`, `docs/roadmap-to-launch.md`.

- [ ] **Step 1:** under a new heading `## Wave 1 (explain plugin)` add the run table — columns `Run | Task |
  Kind (build / fold / review) | Start | End | Minutes` — holding every run line the slices recorded.
- [ ] **Step 2:** add the row **Cuts A and D**: the runs of Tasks 2, 3, 4 (cut A) and 5 (cut D); summed minutes;
  number of runs; review rounds; elapsed time, labelled and not used. State that no argued figure exists to
  compare with, and that cut C moved to wave 4 (spec §8 Q2).
- [ ] **Step 3:** re-derive the sum from the listed runs with a one-line script and paste its output in the
  pull request; `python3 scripts/check-docs.py`; commit.

**FAILS IF:** a time is not a clock time taken from `date`; the row's sum is not the sum of its listed runs; or
a run of Tasks 2–5 has no line.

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
- Callers: `check-plan-code.py` treats a control suite's rc 4 as NOT green and says so in its own words
  (`CANNOT RUN — <name> --self-test left <k> cases NOT RUN; a control must run every case. NOT CHECKED.`), its
  rc 2; `check-selftest-counts.py` reports rc 4 as CANNOT RUN (its exit 2) naming the count.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | All ran, all passed | `suite_rc(5, 5, 0)` | 0 |
| 2 | A NOT RUN | `suite_rc(5, 5, 2)` | 4 |
| 3 | A failure and a NOT RUN | `suite_rc(4, 5, 2)` | 1 |
| 4 | Nothing ran (Review Focus 6) | `suite_rc(0, 0, 3)` | 2 |
| 5 | The harness meets rc 4 | a fixture suite exiting 4 as a mutation control | the harness exits 2 with the sentence above; never "caught", never "survived" |
| 6 | The count check meets rc 4 | the same suite | exit 2, the line names `NOT RUN` |
| 7 | This repository | every suite in CI | rc 0; no `NOT RUN:` line |

- [ ] **Step 1 (red):** cases 1–4 in `fixture_git.py`'s suite (1–3 in ONE case, so the rule is driven at
  distinct inputs); 5 in `check-plan-code.py`'s; 6 in `check-selftest-counts.py`'s. Expected: `[FAIL]`.
- [ ] **Step 2 (green):** implement; the three wave-1 suites end with `return fixture_git.suite_rc(...)`.
- [ ] **Step 3 (mutations):** `suite_rc` returning 0 for a NOT RUN; returning 4 when a case failed; the harness
  reading rc 4 as green.
- [ ] **Step 4:** wiring pins for all six scripts; commit.

**FAILS IF:** any suite in this repository exits other than 0; a suite with a failed case exits 4; or the
mutation harness reports a mutation as caught or survived under a control that exited 4.

### Task 9: The suites build their own pages (spec §8 Q7-A)

**Files:**
- Modify: `scripts/explainer-serve.py`, `scripts/ask_answerer.py`, `scripts/brief-compose.py` (suites only)
- Modify: their three manifests; `.github/workflows/ci.yml` (`--require all`)

**Mutation manifests touched:** `explainer-serve.json`, `ask_answerer.json`, `brief-compose.json`.

**Interfaces:** each case below is split in two. The **fixture half** writes the page it needs into the suite's
temporary tree and always runs. The **real half** keeps its present name and assertion, runs when this
repository's page is present, and otherwise calls `fixture_git.not_run(<name>, "docs/explainers/<file> is not
in this tree")`. The expected NOT RUN lists, which Task 11 asserts exactly:

| Script | Real half — the case's name | Reads |
|---|---|---|
| `explainer-serve.py` | `...and its archive record is a real, tracked file that says it is ARCHIVED` | `docs/explainers/dashboard-archive.html` |
| `explainer-serve.py` | `...and the archive it redirects to is a real, tracked file that says it is ARCHIVED` | `docs/explainers/work-lines-archive.html` |
| `ask_answerer.py` | `fixture: the repository holds a tracked page with a fragment, a tray and a plain h2` | any `docs/explainers/*.fragment.html` with its page |
| `brief-compose.py` | `every real fragment in docs/explainers/ composes — 0 refused, and there are some (26 on 2026-10-27)` | `docs/explainers/*.fragment.html` |

The cases that today run only `if real:` under the `ask_answerer.py` case (the real composer and the detached
watcher) run against the fixture half's page instead, so they always run. `page_chrome.py`, `page_markup.py`
and `fixture_git.py` have no such case: their list is empty.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | This repository | each of the three suites | rc 0; no `NOT RUN:` line; counts rose by the fixture halves |
| 2 | A fresh repository | each suite in a `wave1_tree` | rc 4; `NOT RUN:` lines exactly the table's names for that script; no `[FAIL]` |
| 3 | The fixture half can fail | a fixture page without `ARCHIVED` / without a tray / a fragment that must be refused | the case fails |
| 4 | The real half still bites here | this repository with `work-lines-archive.html` emptied | the real half `[FAIL]`s (it does not turn NOT RUN: the file is present) |
| 5 | An empty real set here | this repository's `docs/explainers/` present with no fragment | `brief-compose.py`'s real half fails, as today ("an empty set is a failure") |

- [ ] **Step 1 (red):** run each suite in a `wave1_tree`. Expected: rc 1, the four cases `[FAIL]`.
- [ ] **Step 2 (green):** split the cases. Behaviours 1 and 2 by run; paste the six summaries.
- [ ] **Step 3:** target `server-suite-wave1-only` is MET; the CI step becomes `--run --require all`.
- [ ] **Step 4 (mutations):** "absent" widened to "absent or unreadable" (behaviour 4 turns NOT RUN); a real
  half that calls `not_run` when the directory exists and is empty (behaviour 5); a fixture half that reads the
  repository's page. Re-bind entries that named the four cases.
- [ ] **Step 5:** wiring pins; commit.

**FAILS IF:** in a `wave1_tree` a suite exits other than 4, prints a `NOT RUN:` line outside its list, or lacks
one inside it; or in this repository any of the three prints a `NOT RUN:` line.

### Task 10: `~/explainers` is per project, and the first page gets a tray (spec §8 Q4-A)

**Files:**
- Modify: `scripts/brief-compose.py` (`ROOT`; the two refusals that name the explainers directory and the
  missing tray), `scripts/mutations/brief-compose.json`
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
  no longer named as a step; it stays in this repository, outside the set. **No bootstrap ships** (see
  *Choices the spec left open*, 1).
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

- [ ] **Step 1 (red):** behaviours 1 and 3–6 as cases of `brief-compose.py`'s suite. Expected: `[FAIL]`.
- [ ] **Step 2 (green):** implement; build the seed page with the composer; edit the two Markdown files.
- [ ] **Step 3:** `python3 scripts/check-explainer-delivery.py`, `--map`, `--closure`, `--closure … --subset
  explain-wave-1` (the contract's commands still resolve; 0 gaps), and `check-explain-wave1.py --run --require all`.
- [ ] **Step 4 (mutations):** `served_root` ignoring the variable; the refusal dropping the remedy; the seed
  comparison weakened to "has a tray".
- [ ] **Step 5:** wiring pins; commit.

**FAILS IF:** with `EXPLAINER_SERVE_ROOT` set, a compose reads or writes under `~/explainers`; an empty root
with the seed as `--source` does not yield a page with `id="qbox"`; or `closure-skill` is no longer MET.

---

## Slice S7 — the acceptance run and the record

### Task 11: The acceptance run (done item 3; spec §6)

**Files:**
- Modify: `scripts/check-explain-wave1.py` (`--acceptance`), `scripts/mutations/check-explain-wave1.json`
- Create: `docs/marketplace/wave-1-acceptance.md` (the record: generated by the command, pasted, never typed)

**Mutation manifests touched:** `check-explain-wave1.json`.

**Interfaces (produces):** `python3 scripts/check-explain-wave1.py --acceptance --world <dir> [--port <n>]`.
- It builds an isolated world under `<dir>` and runs every step through `scripts/mkt_isolate.py --root <world>
  --allow <commands> --cwd <repo> --port <n> -- …`. `<repo>` is a `wave1_tree` plus the seed page, in a fresh
  `git init` repository inside the world. The world's page root is `<repo>/docs/explainers`, created empty,
  reached by `EXPLAINER_SERVE_ROOT`. The port is one the command found free and is never 7391.
- Steps, each printed as `STEP <n> <name>: rc <observed> (expected <e>) — MET|NOT MET`:
  1. `page_chrome.py`, `page_markup.py`, `fixture_git.py` `--self-test`: rc 0, no `NOT RUN:` line.
  2. `explainer-serve.py`, `ask_answerer.py`, `brief-compose.py` `--self-test`: rc 4, `NOT RUN:` lines exactly
     Task 9's table.
  3. `brief-compose.py` composes a two-line fragment with `--source` the seed page: rc 0.
  4. The server starts; `GET` of the composed page returns 200; the body holds `id="qbox"`; `--stop` rc 0.
  5. Every command the delivery contract runs resolves from the repository root (read from the contract with
     `exec_edges`, not from a list).
  6. The files the contract NAMES and the set lacks, each with its count (reported, not judged).
  7. The capture holds no Python read outside the copied set and the world; no environment variable in the
     world names this repository's path; no copied file holds an absolute path into this repository.
- It always prints `mkt_isolate.py`'s four `ALWAYS` lines with the result (spec §6, *What the run can observe*).
- rc 0: every step MET. rc 1: a step NOT MET. rc 2 `CANNOT RUN`: no world, no free port, `mkt_isolate.py` absent.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The run passes | the live tree after S6 | rc 0; seven steps MET; the `ALWAYS` lines printed |
| 2 | A wrong rc | a fixture set whose `page_chrome.py` suite prints a `NOT RUN:` line and exits 4 | step 1 NOT MET; rc 1 |
| 3 | A missing tray | a fixture composer whose page lacks `id="qbox"` | step 4 NOT MET |
| 4 | A read outside the world | a fixture script that opens a file of the source repository | step 7 NOT MET, naming the path |
| 5 | It cannot start | `--port` naming a port in use; a world path that is not writable | rc 2; `CANNOT RUN`; never rc 0 |
| 6 | Port 7391 | `--port 7391` | refused, rc 2 |

- [ ] **Step 1 (red):** behaviours 2–6 as suite cases over fixture sets. Expected: `[FAIL]`.
- [ ] **Step 2 (green):** implement.
- [ ] **Step 3 (the run):** `python3 scripts/check-explain-wave1.py --acceptance --world "$(mktemp -d)"`.
  Expected: rc 0. Write its whole output, the commit it ran against and the clock time into
  `docs/marketplace/wave-1-acceptance.md`.
- [ ] **Step 4 (mutations):** step 2 accepting rc 0; step 4 not reading the body; step 7's path check dropped;
  CANNOT RUN returning 0.
- [ ] **Step 5:** wiring pins; commit.

**FAILS IF:** any step's rc is not the stated one; the page is served without `id="qbox"`; the capture records a
Python read outside the copied set and the world; either narrowing check finds this repository's path; or a run
that could not start is recorded as anything but CANNOT RUN.

### Task 12: The component row, and the ticks (done item 4; spec §7)

**Files:** Modify `docs/marketplace/spend-log.md`, `docs/roadmap-to-launch.md`, `docs/backlog.md`,
`docs/explainers/` steering page only if `gen` owns it (otherwise a backlog row asks for the `measured` grade).

- [ ] **Step 1:** add the row **Wave 1 component work**: every run of Tasks 1 and 6–11 (the cut runs of Tasks
  2–5 are the other row), summed minutes, runs, review rounds, elapsed time labelled.
- [ ] **Step 2:** beside it, the argued price it is divided by, and what that price covers: **4.75 h** for the
  8 components (spec §3) and, separately, **4.0 h** for the work §8's answers added (Tasks 8–10, priced above).
  Record both ratios — measured / 4.75 h and measured / 8.75 h — and name the second as the one that covers the
  work the row measured (*Choices the spec left open*, 5).
- [ ] **Step 3:** re-derive both sums from the listed runs; tick the roadmap's wave-1 block; close the backlog
  rows this wave closed; state that waves 3–7 are re-priced only after wave 2 (H4).
- [ ] **Step 4:** every document guard CI runs; commit.

**FAILS IF:** either row is absent when wave 2's plan is started; the component row does not state the price it
was divided by and the components that price covers; a time is not a clock time; or a sum cannot be re-derived
from its listed runs.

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
*Post-Plan Gate*): both halves in round 1, alternating after. Clear `.claude/plan-gate-pending` only then.
The reviewers are asked to refute, in particular: that S1's required list can only grow; that Task 3's trust
rule cannot execute a file it refuses; and each line of *Choices the spec left open*.

## Choices the spec left open

Each is this plan's choice, stated so it can be overturned. None was taken silently.

1. **Q4-A's mechanism.** The spec allows "`EXPLAINER_SERVE_ROOT` or a shipped, project-relative bootstrap".
   This plan takes the variable and ships no bootstrap. Reason: one `~/explainers` symlink cannot be per project
   for two projects on one machine, and a shipped bootstrap would be a ninth component. Found on the way:
   `brief-compose.py` reads `~/explainers` with no override today, while the server and `ask_answerer.py`
   honour the variable; Task 10 makes them one rule.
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
6. **`explainer-serve.py --self-test` in a wave-1-only tree: rc 0 or rc 4?** Spec §5 says it must "exit 0 with
   every case run"; §6 step 2 and §8 Q7-A/Q8-A give the server two real-page cases that are NOT RUN in a fresh
   repository, hence rc 4. This plan reads §5's line as "no case is NOT RUN **for an absent generator**" and
   targets rc 4 with exactly the two named lines (target 13).
7. **The skill's 1 h.** H4 makes `skill-explain-topic` pay its public bar, whose basis in the inventory is one
   tier-A re-run, a model call. The spec's acceptance run composes from a fragment and calls no model. This
   plan runs no model call and asks (W1-H2).
8. **Which runs are "the cuts".** Tasks 2–5 are the cuts' row; Tasks 1 and 6–11 the component row. Task 1's
   instruments serve both, and are counted with the components.
9. **The server reads the runner's source instead of importing it.** The spec describes the prototype's mutual
   import as a property, not a requirement; the trust rule's "declares itself a runner" is then checked without
   executing the file.
10. **Two suite-guard flags in one file.** The spec names the loss of the two-file separation as a cost of
    A1; Task 2 keeps two flags so one mutant does not disarm both guards.
11. **The 9 components of `gen-features-page`'s target.** The spec gives the count and the hours; the names in
    target 3 were derived on 2026-11-29 by removing the generator's edge to the hook from today's graph
    (9 components, 6.25 h — the spec's figures). Task 5 Step 3 measures them on the real edit.
12. **The `--stop` order.** The spec requires that `--stop` and `--status` work under a bad registration and
    does not say how; the refusal is on the start path only (Task 1, Task 3 behaviour 11).

## Self-review notes

- **Spec coverage.** §2 done item 1 → Task 1 (instrument), Task 3 (met); item 2 → Task 6; item 3 → Task 11;
  item 4 → Tasks 7 and 12. §5's nine red-before lines → targets 1, 3, 5–13 (the line about the server's suite
  under choice 6); its six regression guards → Task 5 (two), Task 3 behaviours 5, 6 and 13, target 4. §6's two
  FAILS IF → Task 6 behaviours 1 and 2. §8 Q1 → Tasks 2–5; Q2 → nothing built (recorded in Task 7); Q3 → Tasks
  1 and 6; Q4 → Task 10; Q7 → Task 9; Q8 → Task 8.
- **Code that was run.** The algorithm block of Task 1 was extracted from this file and run against the tree of
  `0deb12c5` on 2026-11-29: `skill-explain-topic` 22 components / 15.75 h; `explainer-serve`,
  `gen-features-page` and `regen-pages` 20 / 14.75 h; `brief-compose` 3 / 1.5 h — the spec's *Today* column.
  The two JSON blocks parse. No other block is runnable before its task: every command line names a mode that
  does not exist yet.
- **Not measured by this plan:** the case counts of the suites (the spec's 343, 123, 62 and 4 are the
  prototype's at `20e8de5b`; tasks pin differences, not totals); how long `tracked_tree` takes; whether
  `check-selftest-counts.py` has a manifest.
