# Explain plugin, wave 4 — implementation plan (the goal tree in a new project; cuts 1 to 8)

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

<!-- lands-as: explain wave 4 -->

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development, a new subagent per task,
> fold and review round. Steps use checkbox (`- [ ]`) syntax.

**Status:** 🟠 current — DRAFT plan, written 2026-12-29 from the approved spec
`docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md` (owner approved 2026-12-29 with every recommended
answer: Q1 B, Q2 A, Q3 A). Phase 2: dual adversarial review to convergence or the round cap
(`docs/review-method.md` §0 Q4c) before any task is dispatched. No review round has run. Nothing is built.
**Four points are reported, not chosen** (*Points that would change the spec, and points reported*).

**Goal of the build:** in a project that holds only the `explain-wave-4` subset, `python3 scripts/goal-tree.py`
builds the goal tree page into the project's page root, the page is right for that project, it is served beside the
features page, and every missing input is refused in words that say what to do. Here, nothing changes but where our
own page is written.

**Architecture:** no new script. Eight cuts in five existing scripts and one command file, two new shipped text
files (a threads template and a conventions page), one new subset in the map, and a fourth wave in the instrument
`scripts/check-explain-waves.py`. Two rules are reused, not written again: the page root is
`brief-compose.py`'s `served_root`, and "a runner is registered" is `explainer-serve.py`'s `register_pages`.
One rule is new and has one home: the remote's default branch, in `scripts/session-state.py`, which
`scripts/goal-tree.py` already imports.

**Tech stack:** Python 3 standard library; `git`; `scripts/fixture_git.py` (`isolated`, `not_run`, `suite_rc`,
`is_source_repository`); the mutation harness (`scripts/check-plan-code.py`); job `verify-2` of
`.github/workflows/ci.yml`.

**Spec:** the file named above. Done items P1 to P10 are in its §1; the thirteen rows R1 to R13 are the table of its
§2; the eight cuts are its first table; the facts `[F1]` to `[F32]` are its §3. The last plan of this kind is
`docs/superpowers/plans/2026-12-26-explain-plugin-wave-3-checkers.md` ("the wave 3 plan" below); this plan has its
shape.

### Measured for this plan

Every row was run on 2026-12-29 in a scratch copy of `2c9ceca9c` (`git archive HEAD`), with a scratch home folder
and a stand-in `gh`. "World" is the world of spec §1, built by a scratch builder from wave 3's 14 components and
the ten of [F1]. Nothing in the repository was changed. What was NOT run is in *What was run for this plan, and what
was not*.

| What | Number or words | How |
|---|---|---|
| Wave 3 plus the ten components closes | `0 gaps`, exit 0, 24 components | `check-shipping-sets.py --closure … --subset explain-wave-4` over a scratch map |
| The same command today | exit 2, `CANNOT RUN: 'explain-wave-4' is no subset` | run on the copy |
| Plain `goal-tree.py` in the world | exit 2; names `regen-pages.py` and a path under the home folder; with no threads file the same refusal comes first | run, twice |
| `--print-out` | exit 2, `unrecognized arguments` | run |
| The world's page (`--out` into the page root) | `id="qbox"` 0; `regen-pages` 1; `work-lines-archive` 1; `backlog #389` 1; `7391` 0; `href="/goals` 4; `href="/work-lines-archive` 1; `id="goal-` 4 | `grep -c` over the page |
| The same page built again after the features page | `(Ask tray lifted)`, `id="qbox"` 1 | run |
| `--page --out` with no snapshot | exit 2, `holds no complete snapshot`; `--out` alone reads live | run |
| The `needs-you` row of the template backlog | not listed: `NEEDS YOU — nothing waits on you` | `--snapshot --print` |
| A world on `main` | exit 2, `couldn't find remote ref refs/heads/master` | `--snapshot --print` |
| The default branch, asked of git 2.49.0 | `git symbolic-ref -q refs/remotes/origin/HEAD` answers after `remote add` and a fetch; after `git remote set-head origin -d` it exits 1, and `git ls-remote --symref origin HEAD` answers `ref: refs/heads/main` | run in the `main` world |
| `session-state.py` in the world | prints `SWEEP-RED ISSUES: …` and `FULL SWEEP: …`; asks `gh` for issues labelled `sweep-red` and for the artifact `full-sweep-green` | run; the stand-in's log |
| Workflow files that hold `full-sweep-green` or `sweep-red` here | 18 lines, in `ci.yml` and `nightly-sweep.yml` | `grep` |
| The goal tree built first, then the features page | 4 links `/goal-tree#goal-<slug>`, 4 ids, each link names one | run |
| A correct answers file | exit 0; the page holds the question and the answer in one `<details class="qa` (0 before) | run, with `{"answers": [{"key": "goal:welcome-screen", "asked": …, "q": …, "a": …}]}` |
| `check-ask-store.py` plain in the world | exit 1, `REFUSED — L1: docs/dashboard-entries.md is missing at HEAD` | run |
| Cut 3 at its root: `_initial_pending` returns an empty map when the record file is absent | the world lists `backlog #3`; here 3 cases change in 2 suites (`backlog_vocab.py` 6 of 7, `backlog_status.py` 104 of 106) and 7 suites are unchanged (`goal-tree.py` 1127, `gen-backlog-page.py` 354, `check-features.py` 157, `check-docs.py` 22, `gen-features-page.py` 132, `session-state.py` 197, `check-explain-waves.py` 435) | the edit applied in the copy, nine suites run; baseline of five run first, all green |
| The same cut in its caller only (`needs_owner` of `goal-tree.py`) | the world lists `backlog #3`, with the word `needs-you` left in its text; no case of `goal-tree.py` changes | a prototype in a world |
| The nightly sweep's fit | 11,339 mutations in 132 shards; worst shard 1,955 s; 4,075 s of 4,080 s used, 5 s to spare | `python3 scripts/sweep-costs.py --fit` |
| What moves the worst shard | the worst shards hold `ci-capacity.py`'s entries, not the goal tree's; goal-tree +15, +27, +60, +150 entries leave it at 1,955 s; +400 moves it to 1,981 s and no longer fits; this plan's whole mix leaves it at 1,955 s | the partition of `check-plan-code.py` run in memory over edited counts (a scratch script; INFERRED from it, CI has not run it) |

## Global Constraints

- **The spec decides.** A task that needs a different behaviour stops and reports; it does not edit the spec.
- **Out of scope** (spec §2): the goals page; the runner and the hooks; the suites of the ten new components in a
  new project; making `gh`, the remote or the ledger optional; the `/agenda` command; the ask-writing skill; the
  Refresh button.
- **Here, one thing changes:** our goal tree page is written under the page root that `served_root` names, as the
  backlog and features pages are. Every other output of every edited script is the same here, and each cut has a
  case that holds it (the column "Here" of each task's table).
- **Suites isolated.** Every suite a task runs is run inside `fixture_git.isolated()` as today; a case that needs a
  repository builds one. No case reads the real home folder, port 7391 or the real explainers folder.
- **Never run locally:** `check-plan-code.py --mutate` over the whole tree, `--allow-long-local`, and
  `check-explain-waves.py --wave N --run`. CI's shards and the step of pin W4-2 on a DRAFT pull request are the
  evidence. A draft pull request is opened only when `python3 scripts/ci-capacity.py --status` shows no heavy run.
- **Mutations run locally only where they are short.** `--only scripts/backlog_vocab.py` is short (8 entries at
  1.0 s). For every other script of this plan the builder shows each new or re-bound entry by hand: its edit applied
  in a scratch copy, that one suite run, and the `[FAIL] <name>` line of the case its `expect` names.
- **Case names.** A case a cut adds begins `explain wave 4 cut <n>:`; a case of the instrument that a new entry
  names begins `explain wave 4 P<n>:`. `w4-mutations-grew` (Task 13) reads these prefixes in each entry's `expect`.
- **One rule, one place.** No task writes a second rule for the page root, for "a runner is registered", for "this
  page exists" or for the default branch. A task that finds it needs one stops and reports.
- **A run that was not made is never MET.** Every observation of the instrument carries the exit code and the text
  it judged; a rule given an observation without them answers NOT MET and names what is absent (coordinator round 4
  of the spec, points CX-3 and CX-4).
- **Whole values** (backlog #1083). A printed value is compared as a whole token; a case name is compared whole.
- **Counts move with cases** (backlog #1077): the suite's count in its own docstring
  (`scripts/check-selftest-counts.py`) and the file's list in `scripts/check-fixture-variation.py`.
- **References.** `backlog #N` and `PR #N`, never a bare number, in every file a task writes, the shipped text
  files included.
- **Spend log.** Each task appends its measured agent minutes to a new section `Wave 4 (goal tree)` of
  `docs/marketplace/spend-log.md`, in the form of the section `Wave 3 (feature-tree checkers)`.

### What every new mutation entry updates

| When | What moves, in the same pull request |
|---|---|
| any new entry in `scripts/mutations/<script>.json` | that script's exact count in `scripts/mutations/expected_mutations.py`. Today: `goal-tree` 1156 (1171 once branch `agenda-lows-1229` merges), `session-state` 187, `explainer-serve` 328, `regen-pages` 93, `check-explain-waves` 386, `backlog_vocab` 8, `backlog_status` 119 |
| any task that adds entries | one line in `scripts/sweep-growth.jsonl` (467 lines today): the date, the branch as `subject`, the seconds `python3 scripts/check-sweep-growth.py` names, a reason |
| the price behind those seconds | the script's row of `scripts/sweep-costs.json` (key `targets`), read, not edited: 12.9 s (`goal-tree.py`), 15.261 s (`session-state.py`), 83.0 s (`explainer-serve.py`), 11.7 s (`regen-pages.py`), 27.0 s (`check-explain-waves.py`), 1.0 s (`backlog_vocab.py`) |
| any task that adds entries | `python3 scripts/sweep-costs.py --fit` is run after `master` is merged in, and its last line is quoted in the pull request. It has 5 s to spare today. If it says the sweep no longer fits, the task stops and reports: raising the nightly limit or retiring entries is not this plan's to choose |
| a mutation whose anchor line a task moved or re-indented | the entry is re-bound, then `python3 scripts/check-plan-code.py --anchors .` |
| a new mutation TARGET, a script with no list today | a new list file, a new row in `sweep-costs.json` and the script's name in the pinned script list of `scripts/check-plan-code.py`. **Every script this plan edits has a list today** (`ls scripts/mutations/`: `goal-tree.json`, `session-state.json`, `explainer-serve.json`, `backlog_vocab.json`, `backlog_status.json`, `regen-pages.json`, `check-explain-waves.json`), **so no task does this.** A task that finds it needs one stops and reports |
| a cut adds its first entry to a script | the task's **Register** step puts the script in `WAVE4_CUTS` once Task 13 has built `w4-mutations-grew`; before that, Task 13 reads the lists against `WAVE4_BASE` and names every cut that has none |

**What new entries in `goal-tree.json` need.** A count line (shared with `agenda-lows-1229`, which moves it by 15),
a growth line of the entries × 12.9 s, and the fit read again. This plan estimates 19 entries there (245 s) and 44
entries in all, about 740 s (INFERRED from the estimates in *Prices*); the exact numbers are the ones each task
writes.

### Wiring pins

Each is a step of job `verify-2` in `.github/workflows/ci.yml`. The task that adds one adds a suite case of the
instrument that fails when the whole command string is absent (`pin_red`).

| Pin | Step | Added by |
|---|---|---|
| W4-1 | `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-4`, named `shipping subset explain-wave-4 is closed (W4-1)` | Task 1 |
| W4-2 | `python3 scripts/check-explain-waves.py --wave 4 --run --require <list>` | Task 3 adds it; every later task but 14 grows the list |

`pin_red` compares the whole command, so a task that grows W4-2's list in `ci.yml` grows `WAVE4_REQUIRED` in the same
pull request. The cap rule of the wave 3 plan holds: a task that grows the list reads the step's duration `T` from
its own pull request's CI run and sets `timeout-minutes` to 1.25 × `T` + 240 s, rounded up to a minute. `T` for
wave 4 is NOT MEASURED; Task 3 sets the first cap from its first CI run.

### The per-task footer

Every task ends with: the suite of each script it edited, run and quoted; the checks of *Before every push*; the
**Register** step; a dual review (round 1 both halves, later rounds alternating, the round cap of
`docs/review-method.md` §0 Q4c). Review ids: `explain-w4-task<N>-r<k>-claude`, `-codex`, `-coordinator`. A behaviours
review (`explain-w4-task<N>-behaviours-r1-codex`) runs for Tasks 2, 3, 4 and 8, whose tables have more than 8 rows.

## Review Focus

Reviewers are asked to REFUTE, with a command and its output:

1. A cell of spec §2's table is false today, or a part of P4 cannot fail as Task 4 builds it (the coordinator's
   own falsifier, round 4).
2. Task 2's rule "no runner is registered" is not the server's own rule, or it builds the page in this repository.
3. Cut 3 at its root changes a row of OUR backlog page.
4. Two tasks named as buildable side by side edit one script.
5. A done item has no row in *Every done item, and what shows it*, or its target can pass on a run that was not made.
6. A new mutation entry of this plan lacks one of the places the table above names.

## Slice map

| Task | What | Spec part | Merged first | Scripts it edits |
|---|---|---|---|---|
| 1 | the subset, pin W4-1 | A | none | the instrument, `ci.yml`, the map |
| 2 | cut 1: the plain command builds the page | B | `agenda-lows-1229` | `goal-tree.py`, `explainer-serve.py`, `regen-pages.py` |
| 3 | the world, pin W4-2, targets for P2, P3, P5, P6, P10 | J | Tasks 1 and 2 | the instrument, `ci.yml` |
| 4 | targets for P4, P7, P9 | J | Task 3 | the instrument, `ci.yml` |
| 5 | cut 2: the question box on a first page | C | Task 3 | `goal-tree.py` |
| 6 | cut 3: the `needs-you` row is listed | D | Task 3 | `backlog_vocab.py`, `backlog_status.py` (cases only) |
| 7 | cut 4: the page names only what exists | E | Task 3 | `goal-tree.py` |
| 8 | cut 5: the branch is read from the remote | F | Task 4 | `session-state.py`, `goal-tree.py` |
| 9 | cut 6: the threads template | G | Task 4 | `goal-tree.py`, the map |
| 10 | cut 7: the command file | H | Task 4 | none (a text file, the map) |
| 11 | cut 8: no line about a run the project lacks | I | Task 3 | `session-state.py` |
| 12 | part K: the conventions page | K | Tasks 4, 8, 9 and 11 | none (a text file, the map) |
| 13 | the clone, P8, the required list complete | J | Tasks 5 to 12 | the instrument, `ci.yml` |
| 14 | the acceptance run and its record | J | Task 13 | the instrument |

**Against branch `agenda-lows-1229`** (backlog #1044 and backlog #1109; in review, not merged, so its lines are not
quoted here as settled). Its diff against `origin/master` edits, in `scripts/goal-tree.py`: the module docstring,
`landed_report`, three new functions after `snap_agenda`, `agenda_note`, `agenda_heading`, `_agenda_body_lines`,
`_agenda_current_html`, the `--record-agenda` line of `main`'s argument parser, the block of `main` that resolves
the log, and about 100 lines of the suite. It also moves `goal-tree`'s count line (1156 to 1171), `goal-tree.json`
and `sweep-growth.jsonl`.

| Task | The same function or line as that branch |
|---|---|
| 2 | `main`: the `--out` argument is the line above `--record-agenda`, and the refusal of backlog #610 sits in the block the branch edits |
| 7 | none by name: cut 4 edits `render_page`, the branch edits the agenda functions `render_page` calls; the builder reads both before editing |
| 2, 5, 7, 8, 9 | the count line of `goal-tree` in `expected_mutations.py`, `goal-tree.json`, the growth log, and the suite's own count |

So no task that edits `goal-tree.py` starts before that branch has merged. Task 1 can.

**What can be built at the same time.** No two tasks share NO file: every task that adds entries writes the pin file and
the growth log, and every task from 3 to 13 writes the instrument's required list. What the table states is which share
no SCRIPT; the shared places below have a merge rule.

- Task 1 beside Task 2: they share only the pin file (different lines) and the append-only growth log.
- Tasks 3 and 4 follow one another: both write the instrument's targets.
- After Task 3: one of the goal-tree cuts (Task 5 or 7), Task 6 and Task 11 share no script with each other.
- After Task 4: one of the goal-tree cuts (Task 5, 7 or 9) beside Task 6, Task 10 and Task 11. Tasks 9 and 10
  each add a file to component `goal-tree` in the map, as Task 12 does later: 9 and 10 can be built side by side,
  and merge one after another.
- Task 8 edits `goal-tree.py` and `session-state.py`, so it is built beside neither a goal-tree cut nor Task 11.
- The four cuts in `goal-tree.py` after cut 1 (Tasks 5, 7, 8, 9) are built one at a time, in any order.
- The spec's *Staging* says cuts 2 to 8 are built one at a time. Side by side is a saving this plan offers on file
  grounds; merging is always one at a time.

A task that merges after another: (1) merges `master` in; (2) in each shared place but the append-only ones takes
`master`'s value whole and drops its own side; (3) does its own **Register** step again on that value, and corrects
the seconds of its growth line if its entries moved, without writing a second line; (4) runs the instrument's suite
and the checks of *Before every push*, and reads `T` from a CI run of the merged tree.

| Shared place | What is red when the merge got it wrong |
|---|---|
| `WAVE4_REQUIRED`, and W4-2's line in `ci.yml` | the case of pin W4-2, which compares the whole command; Task 3's case that counts the targets |
| `W4_NOT_YET_REQUIRED` | Task 3's case: the set must equal the ids not required |
| `WAVE4_CUTS` (from Task 13) | a script with no new entry: `w4-mutations-grew` |
| the instrument's docstring count | `scripts/check-selftest-counts.py` |
| the exact counts in `scripts/mutations/expected_mutations.py` | `scripts/check-plan-code.py`; the number is the merged list's length |
| the files of component `goal-tree` in `components.json` and `shipping-sets.json` | pin W4-1, and `w4-subset-holds` |
| W4-2's `timeout-minutes` | nothing; it is set from `T` of the merged tree's run |
| `scripts/sweep-growth.jsonl`, the spend log | append-only: both lines are kept |

## File map

| File | Tasks |
|---|---|
| `docs/marketplace/components.json`, `docs/marketplace/shipping-sets.json` | 1, 9, 10, 12 |
| `.github/workflows/ci.yml` | 1, 3, and every task that grows W4-2's list |
| `scripts/check-explain-waves.py`, `scripts/mutations/check-explain-waves.json` | 1, 3, 4, 13, 14; a Register step in 5 to 12 |
| `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json` | 2, 5, 7, 8, 9 |
| `scripts/explainer-serve.py`, `scripts/regen-pages.py` and their lists | 2 |
| `scripts/backlog_vocab.py`, `scripts/backlog_status.py` and their lists | 6 |
| `scripts/session-state.py`, `scripts/mutations/session-state.json` | 8, 11 |
| `scripts/goal-threads-template.md` (new) | 9 |
| `.claude/commands/goal-tree.md` | 10 |
| `scripts/goal-tree-conventions.md` (new) | 12 |
| `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`, `docs/marketplace/spend-log.md` | every task that adds entries; the spend log, every task |
| `docs/reviews/…`, the acceptance record | 14 |

## Prices, stated before any work

**Two numbers.** The spec argues **15.0 hours** and prices them at **25 to 32 hours** (× 1.67 to × 2.11, the
measured ratios of `docs/marketplace/spend-log.md` that spec §2 cites). This plan keeps both. Each task's argued
hours are the spec's hours for its part, plus its share of part L's 1.5 hours, which the spec prices as one line and
this plan spends inside each task that adds entries.

| Task | Spec part, argued h | Share of part L, h | Argued h | Priced h (× 1.67 to × 2.11) | New entries (estimate) | Sweep seconds |
|---|---|---|---|---|---|---|
| 1 | A 0.75 | 0.10 | 0.85 | 1.4 to 1.8 | instrument 1 | 27 |
| 2 | cut 1, 2.0 | 0.40 | 2.40 | 4.0 to 5.1 | goal-tree 4, explainer-serve 1, regen-pages 1 | 146 |
| 3 | J 1.25 | 0.10 | 1.35 | 2.3 to 2.8 | instrument 5 | 135 |
| 4 | J 1.0 | 0.10 | 1.10 | 1.8 to 2.3 | instrument 4 | 108 |
| 5 | cut 2, 0.5 | 0.10 | 0.60 | 1.0 to 1.3 | goal-tree 2 | 26 |
| 6 | cut 3, 1.0 | 0.15 | 1.15 | 1.9 to 2.4 | backlog_vocab 2 | 2 |
| 7 | cut 4, 1.0 | 0.10 | 1.10 | 1.8 to 2.3 | goal-tree 5 | 65 |
| 8 | cut 5, 2.0 | 0.20 | 2.20 | 3.7 to 4.6 | goal-tree 6, session-state 3 | 123 |
| 9 | cut 6, 1.0 | 0.10 | 1.10 | 1.8 to 2.3 | goal-tree 2 | 26 |
| 10 | cut 7, 0.5 | 0 | 0.50 | 0.8 to 1.1 | none | 0 |
| 11 | cut 8, 0.5 | 0.10 | 0.60 | 1.0 to 1.3 | session-state 2 | 31 |
| 12 | K 0.5 | 0 | 0.50 | 0.8 to 1.1 | none | 0 |
| 13 | J 1.0 | 0.05 | 1.05 | 1.8 to 2.2 | instrument 2 | 54 |
| 14 | J 0.5 | 0 | 0.50 | 0.8 to 1.1 | none | 0 |
| | **A 0.75, cuts 8.5, J 3.75, K 0.5** | **1.5** | **15.0** | **25 to 32** | **44** | **743** |

Where the numbers come from: the argued hours are spec §2's, split by this plan where a part became more than one
task (part J into 1.25, 1.0, 1.0 and 0.5; INFERRED, the spec gives one figure). The entries are estimates of this
plan, one for each rule a task adds. The seconds are entries × the price of `scripts/sweep-costs.json`.

**Where the price is weakest.** Spec §2 says part J's 3.75 hours were argued when P4 named two refusals and were
not argued again when P4 grew to a table run twice. Task 4 carries that: 26 runs of the plain command, each with
its page read before and after. It is the task most likely to pass its price, and it says so here before any work.
Cut 5 (Task 8) is the widest edit: `master` is on 89 lines of `goal-tree.py` above its suite and 37 of them hold
`origin/master` [F19].

## The tasks

Every task's price is its row of *Prices*. "World" is the world of spec §1. A case table states the input and what
is expected; each row fails for the one reason its last column names.

### Task 1: The subset `explain-wave-4`, and its closure step in CI (part A)

**Files:** `docs/marketplace/components.json`; `.github/workflows/ci.yml`; `scripts/check-explain-waves.py`;
`scripts/mutations/check-explain-waves.json`; `scripts/mutations/expected_mutations.py`;
`scripts/sweep-growth.jsonl`.

**Interfaces:**
- Consumes: `subsets["explain-wave-3"]` of `components.json` (14 component ids); the ten ids of [F1]
  (`agent-watchdog`, `backlog-status`, `check-dashboard-entry`, `check-goal-status`, `check-reference-namespace`,
  `gen-status-ask-page`, `gen-work-lines`, `goal-tree`, `session-state`, `suite-stop`); `pin_red` of the instrument.
- Produces: `subsets["explain-wave-4"] = {"package": "comprehensibility", "components": [the 24 ids]}`; the CI step
  of pin W4-1; the constant `WAVE4_SUBSET = "explain-wave-4"` in the instrument.

The three files spec part A names (the command file, the threads template, the conventions page) join the map in
the task that makes each one shippable (Tasks 10, 9 and 12), because two of them do not exist yet and the third
names scripts outside the subset until cut 7. P1 (a) is complete when the last of the three has merged; Task 3's
target `w4-subset-holds` is required from Task 12 on.

| Case (in the instrument's suite) | Input | Expected | Fails for one reason |
|---|---|---|---|
| `explain wave 4 P1: the closure step is pinned` | `ci.yml` as written; then with the step's `run:` line removed | `pin_red` is empty; then names the command of W4-1 | the step is absent or its command differs by one token |
| `explain wave 4 P1: the subset holds wave 3 and the ten` | the map; then a copy with `goal-tree` dropped from the subset | 24 ids, a superset of wave 3's; then the case names `goal-tree` | a component of [F1] or of wave 3 is not in the subset |

- [ ] Write both cases; run the instrument's suite; both fail (no subset, no step).
- [ ] Add the subset to `components.json`: wave 3's 14 ids in their order, then the ten in alphabetical order.
- [ ] Run `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-4`; expected `0 gaps`, exit 0 (measured on a scratch map for this plan).
- [ ] Add the step to job `verify-2` of `ci.yml`, after the step named `shipping subset explain-wave-3 is closed (W3-1)`.
- [ ] Add one mutation entry (the pin case's comparison) and the places of *What every new mutation entry updates*.
- [ ] Footer. **Register:** nothing yet; wave 4 has no required list until Task 3.
- [ ] Commit: `Explain wave 4: the subset of 24 components is closed, and CI checks it (backlog #1115)`.

**FAILS IF** the closure command exits other than 0 or prints other than `0 gaps`; or `ci.yml` lacks the step; or
the subset lacks one of the 24.

### Task 2: Cut 1, the plain command builds the page into the page root

**Files:** `scripts/goal-tree.py`; `scripts/explainer-serve.py`; `scripts/regen-pages.py`; their three lists under
`scripts/mutations/`; `scripts/mutations/expected_mutations.py`; `scripts/sweep-growth.jsonl`.

**Interfaces:**
- Consumes: `served_root(env)` of `scripts/brief-compose.py`, as `default_out()` of `scripts/gen-features-page.py`
  uses it; `register_pages(scripts) -> str | None` of `scripts/explainer-serve.py` (None when
  `scripts/explainer-pages.json` is absent; that file belongs to component `regen-pages`, which is outside the
  subset); `SERVED_ROOT_PAGES` of `explainer-serve.py`; the refusal of backlog #610 in `main` of `goal-tree.py`.
- Produces: `default_out() -> pathlib.Path` in `goal-tree.py` (the page root's `goal-tree.html`), replacing the
  module constant `DEFAULT_OUT`; the flag `--print-out`; `runner_registered() -> bool` in `goal-tree.py`, which
  asks `register_pages` and holds no rule of its own; `goal-tree` in `SERVED_ROOT_PAGES`.

Behaviour after the cut. With no flag: where no runner is registered, read live and write the page to
`default_out()`; where one is registered, exit 2 with today's refusal, word for word. `--print-out` prints
`default_out()` and writes nothing. `--out`, `--page`, `--print`, `--snapshot` are unchanged. The served-root
block of `regen-pages.py` already iterates `SERVED_ROOT_PAGES`; its suite's list of expected homes (`_home_lit`)
gains `goal-tree` among the pages asked with `--print-out`.

| Case | Input | Expected | Here | Fails for one reason |
|---|---|---|---|---|
| `explain wave 4 cut 1: no runner, the plain command builds` | a fixture project with no `explainer-pages.json`, page root set | exit 0; `goal-tree.html` in the page root; nothing under the fixture home | n/a | the refusal is not conditional |
| `explain wave 4 cut 1: a runner, the plain command refuses` | the same fixture with `explainer-pages.json` naming a runner | exit 2; the message holds `` `python3 scripts/regen-pages.py --page goal-tree` `` | holds today | the condition is inverted or dropped |
| `explain wave 4 cut 1: --print-out prints the home and writes nothing` | two page roots, one after the other | each run prints that root's `goal-tree.html`; no file is created | the path differs from today's home | the path is a literal, or the flag writes |
| `explain wave 4 cut 1: the home is the features page's rule` | `EXPLAINER_SERVE_ROOT` unset, then set | equal to `gen-features-page.py --print-out` with the file name replaced, in both | same | a second rule for the page root |
| `explain wave 4 cut 1: the plain build names no absent script` | the first case's output | no `scripts/<name>` that the fixture lacks | n/a | a message names the runner |
| `regen-pages.py`: `goal-tree` is written where the server reads it | the suite's served-root case, with `goal-tree` in the list | the runner asks `--print-out` and writes there | our page moves under the page root | `goal-tree` is absent from `SERVED_ROOT_PAGES` |

- [ ] Merge `master` in after `agenda-lows-1229` has merged; read its change to `main` first.
- [ ] Write the cases; run `python3 scripts/goal-tree.py --self-test`; the new cases fail, the 1127 (plus that branch's) pass.
- [ ] Make the edit in `goal-tree.py`; every reader of `DEFAULT_OUT` (search the symbol; do not trust a count) calls `default_out()`.
- [ ] Add `goal-tree` to `SERVED_ROOT_PAGES`; update `_home_lit` and the case that pins the set in both suites.
- [ ] Run the three suites; quote the counts. Run `python3 scripts/check-vocabulary-collisions.py` and `python3 scripts/check-docs.py`.
- [ ] Search `docs/`, `.claude/commands/` and `scripts/` for the old home (`explainers/goal-tree.html` under the home folder) and correct each sentence that states it.
- [ ] Entries: one per rule above (estimate 4, 1, 1); the places of the mutation table; `sweep-costs.py --fit`.
- [ ] Footer. **Register:** nothing; Task 3 follows.
- [ ] Commit: `Goal tree: the plain command builds the page where no runner is registered (backlog #1115, cut 1)`.

**FAILS IF** in a project with no runner the plain command exits other than 0 or writes under the home folder; or
here the plain command stops refusing; or `--print-out` writes a file; or the suite of `regen-pages.py` fails.

### Task 3: The world, pin W4-2, and the targets for P1, P2, P3, P5, P6 and P10 (part J, first)

**Files:** `scripts/check-explain-waves.py` and its list; `.github/workflows/ci.yml`; the pin file; the growth log.

**Interfaces:**
- Consumes: `Target(id, fetch, rule)`, `Wave`, `WAVES`, `wave3_world`, `w3_child`, `served`, `follow_links`,
  `pin_red`, and the fetch of `w3-home-page-unchanged`, all of `scripts/check-explain-waves.py`; `WAVE4_SUBSET`
  (Task 1); the plain command and `--print-out` (Task 2).
- Produces: `wave4_world(ctx, name, *, branch="master", files=None)`: the world of spec §1, every file of the
  subset, the two templates copied in, a threads file (the template once Task 9 ships it; until then the four
  lines this plan's probe used, written by the builder), `docs/asks/.gitkeep`, one commit, a bare origin made by
  `git clone --bare`, a stand-in `gh`, a scratch home, `EXPLAINER_SERVE_ROOT`; `w4_child(world, argv, …)` returning
  the exit code, the output and the start time; `WAVE4_TARGETS`, `WAVE4_REQUIRED`, `W4_NOT_YET_REQUIRED`,
  `WAVES[4]`; the CI step of pin W4-2.

Each target is added with its rule and a suite case over a hand-built observation, in two forms: one that is MET
and one that is NOT MET for the reason in the table. A target that is red today is in `W4_NOT_YET_REQUIRED` with
the task that turns it.

| Target | Done item | Observes, in the world | NOT MET when | Required from |
|---|---|---|---|---|
| `w4-closure` | P1 (b) | the closure command's exit code and last line | not 0, or no `0 gaps` | Task 3 |
| `w4-subset-holds` | P1 (a) | the subset; the owners of the command file, the template and the conventions page | one of the three files is in no component of the subset | Task 12 |
| `w4-plain-builds` | P2 (a), (b), (c) | the plain command's exit code; modification times under the page root and the scratch home; script names in the output | exit not 0; the page not newer; a file under home newer; an absent script named | Task 3 |
| `w4-print-out` | P2 (e) | `--print-out`'s exit code, its line, the newest modification time | exit not 0; another path; a file newer than the start | Task 3 |
| `w4-here-refuses` | P2 (d) | in this repository's tree with a scratch home: the plain command | exit not 2, or no runner command between backticks | Task 3 |
| `w4-page-nodes-threads` | P3 (a), (b) | the page built after the backlog and features pages | a node id absent; the thread under another goal or under none | Task 3 |
| `w4-page-waiting` | P3 (c) | three builds: template row and one ask; neither; each alone | either is not listed; or "nothing waits" is absent with neither | Task 6 |
| `w4-page-words` | P3 (d) | the page text | one of the four words is present | Task 7 |
| `w4-page-links` | P3 (e) | every link of the page, asked of a trial server on the page root | no link to `/features` or `/backlog-table`; an answer that is not 200 | Task 7 |
| `w4-served` | P5 (a), (c) | `/goal-tree` on the trial server; the page's own "since" request with its header | not 200; the id absent; `ok` not true | Task 3 |
| `w4-qbox-first-page` | P5 (b) | the plain command in a world whose page root holds no other page | no `id="qbox"` | Task 5 |
| `w4-features-links` | P6 | the goal tree built first, then the features page | not four links, or one names an id the goal tree page lacks | Task 3 |
| `w4-no-sweep-lines` | P10 (a), (b) | `session-state.py` in the world and in this tree | a line begins `SWEEP-RED ISSUES` or `FULL SWEEP` in the world; either is absent here | Task 11 |
| `w4-backlog-page-unchanged` | risk "cut 3" of spec §4 | the backlog page built over one fixed input by `WAVE4_BASE`'s tree and by this tree | the two differ | Task 3 |

Further suite cases: `explain wave 4 P1: the run step is pinned` (pin W4-2, by `pin_red`); the set
`W4_NOT_YET_REQUIRED` equals the target ids not in `WAVE4_REQUIRED`; a rule given an observation with no exit code
answers NOT MET and names it; `wave4_world` writes nothing outside its own folder (the scratch home's listing
before and after).

- [ ] Read `wave3_world`, `w3_child`, `served`, `follow_links` and the fetch of `w3-home-page-unchanged` whole before writing; reuse them, do not copy them.
- [ ] Write the suite cases; they fail. Build the world builder, then the targets, one commit each group.
- [ ] `WAVE4_BASE` is the commit `master` is at when this task branches; write it as a literal.
- [ ] Add the step of pin W4-2 to job `verify-2` with the required ids; open a DRAFT pull request when `ci-capacity.py --status` allows; read `T`; set the cap.
- [ ] Entries (estimate 5): one per rule whose inversion a case catches; the places of the mutation table.
- [ ] Footer. **Register:** this task creates the lists.
- [ ] Commit: `Explain wave 4: the instrument builds the new project and checks the page, the server and the links (backlog #1115)`.

**FAILS IF** a target of this table is absent; or a target named "Required from Task 3" is NOT MET in CI; or a
target that is red today is reported MET before its cut; or the builder writes outside its folder.

### Task 4: The targets for P4, P7 and P9 (part J, second)

**Files:** as Task 3.

**Interfaces:**
- Consumes: `wave4_world`, `w4_child`, `WAVE4_REQUIRED`, `W4_NOT_YET_REQUIRED` (Task 3); the table of spec §2.
- Produces: `W4_ROWS`, a tuple of thirteen records `(row, make, exit_code, words, page_after_snapshot,
  page_with_none)` that is the table of spec §2 and the only copy of it in code; `follow_command_file(world,
  path)`, which runs each command of the file's fenced block and, on exit 2 with a command between backticks,
  runs that command and goes on (spec §1's definition); the targets below.

| Target | Done item | Observes | NOT MET when | Required from |
|---|---|---|---|---|
| `w4-missing-input-R<n>`, thirteen | P4 (a) to (d) | the row's world made by removing or damaging one input; the plain command run with no snapshot, and again after a build and a second thread | the exit code or a word differs; a traceback; an absent script named; "new" without the second thread or with "could NOT run"; "none" with changed bytes; "earlier" without the first thread, without "could NOT run", or with the second | Task 4, but R1 from Task 9 and R7 from Task 8 |
| `w4-main-page` | P4 (e), the page | a world whose only branch is `main` | the page text holds the word `master` | Task 8 |
| `w4-main-state-report` | P4 (e), the report | `session-state.py --add` twice, then `--done` for each: a thread that is in the committed threads file and one that is not | exit not 0; `NOT CHECKED` or `master` printed; no "on NO tracked goal" and `main` for the second; a line beginning `⚠` for the first | Task 8 |
| `w4-command-shipped` | P7 (a) | the map and `shipping-sets.json` | the file is in no component of the subset, or not in its package's files | Task 10 |
| `w4-command-text` | P7 (b), (d) | the file's text | a script outside the subset, a port number or a backlog row number; or one of the four kept things is absent | Task 10 |
| `w4-command-followed` | P7 (c) | `follow_command_file` in the world | the end is not exit 0; the thread's line is not printed; the page is not newer | Task 10 |
| `w4-conventions` | P9 (a) to (d) | the page's owner, its text, its two fenced examples run in the world, then `--snapshot --print` | not in the subset; an input of the table or `.gitkeep` unnamed; an example absent; the first exits other than 0; the entry or the thread is not shown | Task 12 |

How each part of P4 is made able to fail (coordinator round 4, points CX-3 and CX-4): every run's observation
carries the page's bytes and modification time before and after, the exit code and the output; "none" compares
bytes, and is NOT MET if the before-read was not made; "earlier" requires a first build whose exit code 0 is in
the observation. The earlier snapshot of P4 (d) is made by a successful plain build, then the second thread
appended, then the row's input removed (spec §5, point 6).

Suite cases: for each of (a) to (d), one hand-built observation that is MET and one NOT MET for that letter's
reason; `W4_ROWS` has thirteen rows whose ids are R1 to R13; the follower run over a stand-in file with a block of
two commands, the first exiting 2 with a command in backticks, runs three commands in order; the follower given an
exit of 1 ends as a failure.

- [ ] Write `W4_ROWS` from the spec's table, cell by cell; a reviewer compares it with the spec, row by row.
- [ ] Write the suite cases; they fail. Build the row runner, then the follower, then the targets.
- [ ] Run each row once by hand in a scratch world, and quote the exit code and the message's first line beside the spec's cell. A cell that differs from the spec today, other than R1's template and R7, is reported, not adjusted.
- [ ] Grow W4-2's list with the rows that hold today (eleven); read `T`; set the cap.
- [ ] Entries (estimate 4); the places of the mutation table.
- [ ] Footer. **Register:** the eleven rows.
- [ ] Commit: `Explain wave 4: every missing input is run twice and compared with the spec's table (backlog #1115)`.

**FAILS IF** a row of the spec's table has no target; or a target passes on an observation that lacks its
before-read; or `W4_ROWS` differs from the spec's table in a cell; or the follower goes on after an exit that is
neither 0 nor a 2 that names a command.

### Task 5: Cut 2, the question box on a first page

**Files:** `scripts/goal-tree.py` and its list; the pin file; the growth log; the instrument's lists (Register).

**Interfaces:**
- Consumes: `write_page` and `page_report` of `goal-tree.py`, which today lift the Ask tray from another page of
  the page root and write `id="tray-missing"` with the words `WITHOUT the Ask tray` when there is none; the shipped
  seed page `.agents/skills/explain-topic/seed-page.html` (in `installed_files` of package `comprehensibility`,
  and the file `page_report` already suggests).
- Produces: the tray lifted from the shipped seed page when the page root holds no page to lift from; the warning
  kept for the case where the seed page is absent too.

| Case | Input | Expected | Here | Fails for one reason |
|---|---|---|---|---|
| `explain wave 4 cut 2: a first page has the question box` | an empty page root; the seed page present | `id="qbox"` once; no `id="tray-missing"`; the report says where the tray came from | n/a | the seed page is not tried |
| `explain wave 4 cut 2: no page and no seed page still warns` | an empty page root; the seed page removed | `id="tray-missing"`; the report holds `WITHOUT the Ask tray` | same as today | the warning is dropped |
| `explain wave 4 cut 2: a page in the root is still preferred` | a page root with one composed page whose tray differs from the seed's | the lifted tray is that page's | our page is byte for byte as before | the order is reversed |

- [ ] Write the cases; they fail. Make the edit. Run the suite; quote the count.
- [ ] Entries (estimate 2); the places of the mutation table.
- [ ] Footer. **Register:** `w4-qbox-first-page` moves to `WAVE4_REQUIRED` and W4-2's list.
- [ ] Commit: `Goal tree: a project's first page has the question box (backlog #1115, cut 2)`.

**FAILS IF** the plain command in a world with an empty page root writes a page without `id="qbox"`; or a page
root that holds a page gets another tray than before.

### Task 6: Cut 3, the `needs-you` row of a new project's backlog is listed

**Files:** `scripts/backlog_vocab.py` and its list; `scripts/backlog_status.py` (two cases; its list only if an
anchor moves); the pin file; the growth log; the instrument's lists (Register).

**Interfaces:**
- Consumes: `_initial_pending()`, `RECORD_PATH`, `EVERY_ROW`, `PENDING` and `bound_pending` of
  `scripts/backlog_vocab.py`; `fixture_git.not_run` and `is_source_repository`.
- Produces: `_initial_pending()` returns an empty map when `RECORD_PATH` (`scripts/backlog-status-migration.json`,
  a file of no component) is absent, and what it returns today when the file is present.

Why here and not in the caller: read for this plan, `_initial_pending` has one caller (the module's own
`PENDING = _initial_pending()`), and the readers of `PENDING` are `gen-backlog-page.py` (`parse`),
`check-docs.py`, `backlog_status.py` and, through each row's `pending`, `needs_owner` of `goal-tree.py`. Fixed
here, the backlog page and the goal tree of a new project agree about the row. Fixed in `needs_owner` only, the
goal tree lists the row while the backlog page shows it as undecided. Measured: three cases change (below), seven
suites do not. **This also changes a new project's backlog page** (each row shows its own status, no longer the
`undecided` chip): it is reported under *Points*, and the fallback is the caller-only edit, which was prototyped.

| Case | Input | Expected | Here | Fails for one reason |
|---|---|---|---|---|
| `explain wave 4 cut 3: no record file, no row is pending` | the module loaded beside no record file | `PENDING` is empty | n/a | the absent file still means every row |
| `explain wave 4 cut 3: a record file decides as before` | a record file naming two rows, then one naming three | exactly those rows, both times | same | the present-file path changed |
| `explain wave 4 cut 3: our own record file is present` | this repository | the file exists and names at least one row; NOT RUN outside the source repository | holds | our file was moved or emptied, which would silently change our page |
| re-pinned: `the record is found from the script, not the current directory` (both suites) | as today | the absent-file half expects the empty map | — | — |
| re-pinned: `the vocabulary's own suite passes beside only fixture_git.py` | as today | passes | — | — |

- [ ] Run the five baseline suites first and quote them (`backlog_vocab.py` 7, `backlog_status.py` 106, `check-features.py` 157, `goal-tree.py`, `gen-backlog-page.py` 354).
- [ ] Read wave 2's after-side cases in the instrument, which bind `backlog_vocab.bound_pending(backlog_vocab.EVERY_ROW)` themselves; run the instrument's suite after the edit. If a wave 2 or wave 3 case changes, stop and report.
- [ ] Write the cases; make the edit; run the nine suites named in *Measured for this plan*; quote each.
- [ ] `python3 scripts/check-plan-code.py --mutate . --only scripts/backlog_vocab.py` (short); quote its last line.
- [ ] Entries (estimate 2); the places of the mutation table.
- [ ] Footer. **Register:** `w4-page-waiting` moves to `WAVE4_REQUIRED`; `w4-backlog-page-unchanged` stays MET.
- [ ] Commit: `Backlog words: a project with no migration record reads each row's own status (backlog #1115, cut 3)`.

**FAILS IF** in the world the template's `needs-you` row is not listed as waiting on the owner; or our own backlog
page differs from the page `WAVE4_BASE` builds; or a suite other than the two named changes.

### Task 7: Cut 4, the page names and links only what the project has

**Files:** `scripts/goal-tree.py` and its list; the pin file; the growth log; the instrument's lists (Register).

**Interfaces:**
- Consumes: `render_page` of `goal-tree.py`, which emits the refresh line naming `regen-pages.py --page goal-tree`,
  the link `WORK_LINES_ARCHIVE` with the words `backlog #389`, and four links to `/goals`; `runner_registered()`
  (Task 2); the page root (`default_out().parent`); the features page's rule for a link to a page that may be
  absent (`gen-features-page.py` prints `not linked, no such page in <page root>`).
- Produces: `page_exists(root, name) -> bool`, used for the archive link and the `/goals` links; the refresh line
  written only where `runner_registered()`; one report line per dropped link, in the features page's words.

The four words of P3 (d) leave the page by two rules only: a line about the runner needs a runner, and a link
needs its page. `7391` is not on the page today and the case holds it there.

| Case | Input | Expected | Here | Fails for one reason |
|---|---|---|---|---|
| `explain wave 4 cut 4: no runner, no refresh line` | a render with no runner; then with one | absent; then present, word for word as today | present | the line is unconditional |
| `explain wave 4 cut 4: the archive link needs its page` | a page root without, then with, `work-lines-archive.html` | no link and no `backlog #389`; then both | present | the link is unconditional |
| `explain wave 4 cut 4: a goals link needs the goals page` | a page root without, then with, `goals.html` | no `href="/goals`; then four | present | the links are unconditional |
| `explain wave 4 cut 4: a dropped link is reported` | the "without" renders | the report names each page not linked and the page root | n/a | a link vanishes silently |
| `explain wave 4 cut 4: our page is the same` | a fixture with a runner and both pages, rendered by the code before and after | equal bytes | equal | an edit reached a line it should not |

- [ ] Locate every emitter by symbol (`WORK_LINES_ARCHIVE`, the refresh line, `/goals`) and list them in the pull request; the four `/goals` links were counted on the page, and their emitters were NOT READ for this plan.
- [ ] Write the cases; make the edit; run the suite; quote the count.
- [ ] Entries (estimate 5); the places of the mutation table.
- [ ] Footer. **Register:** `w4-page-words` and `w4-page-links`.
- [ ] Commit: `Goal tree: the page names the runner and links a page only where the project has them (backlog #1115, cut 4)`.

**FAILS IF** the world's page holds one of `regen-pages`, `work-lines-archive`, `backlog #389`, `7391`; or a link
on it answers other than 200; or our own page loses a line.

### Task 8: Cut 5, the branch is read from the remote

**Files:** `scripts/session-state.py`, `scripts/goal-tree.py` and their lists; the pin file; the growth log; the
instrument's lists (Register).

**Interfaces:**
- Consumes: `MASTER_FETCH_REFSPEC` and `collect` of `goal-tree.py` (`git fetch --quiet origin` with that refspec);
  `thread_handoff(entry, main, run, gt)` of `session-state.py`, which reads `origin/master:<threads file>` and
  prints `thread NOT CHECKED` and `on NO tracked goal on origin/master`; the injected `run` both scripts already
  take for git.
- Produces: `default_branch(run, cwd) -> str` in `session-state.py`, the one rule: the local record
  (`git symbolic-ref -q refs/remotes/origin/HEAD`), else the remote's own answer (`git ls-remote --symref origin
  HEAD`, under the time bound the callers' fetch already has), else a refusal whose message names
  `git remote set-head origin -a`; `fetch_refspec(branch) -> str` in `goal-tree.py`, replacing the constant; every
  word shown to a person that says `master` takes the branch's name.

| Case | Input | Expected | Here | Fails for one reason |
|---|---|---|---|---|
| `explain wave 4 cut 5: the local record answers` | `run` answering `refs/remotes/origin/main`, then `…/trunk` | `main`, then `trunk`; the remote is not asked | `master` | a literal |
| `explain wave 4 cut 5: no local record, the remote answers` | the first call exits 1; `ls-remote` prints `ref: refs/heads/main` and a tab and `HEAD` | `main` | n/a | the fallback is absent or parses another line |
| `explain wave 4 cut 5: neither answers, a refusal names the repair` | both fail | exit 2; the message holds `git remote set-head origin -a`; no traceback | n/a | a guess is returned |
| `explain wave 4 cut 5: the fetch asks for that branch` | branch `main`, then `master` | the refspec names it on both sides | today's refspec, whole | the constant is still read |
| `explain wave 4 cut 5: the state report names the branch` | `thread_handoff` over a `main` project: thread committed; thread not committed | no line beginning `⚠`; then `on NO tracked goal` and `main`, no `master`, no `NOT CHECKED` | today's words with `master` | a message keeps the literal |
| `explain wave 4 cut 5: on master every message is byte for byte` | the suite's existing fixtures | unchanged | unchanged | the edit changed our words |

- [ ] Enumerate first: every line above each suite that holds `master` (spec [F19] counts 89 and 18, of which 37 and 6 hold `origin/master`), each marked git argument, word shown, or comment, in a table in the pull request. A line left as `master` carries a reason.
- [ ] Write the cases; make the edit in `session-state.py` first, then `goal-tree.py`; run both suites.
- [ ] Run the world on `main` by hand in a scratch folder; quote the exit code and `grep -c master` of the page.
- [ ] Entries (estimate 6 and 3); the places of the mutation table.
- [ ] Footer. **Register:** `w4-missing-input-R7`, `w4-main-page`, `w4-main-state-report`.
- [ ] Commit: `Goal tree and state report: the project's branch is read from the remote, not assumed to be master (backlog #1115, cut 5)`.

**FAILS IF** a world on `main` gets no page, or a page or state report that says `master`; or a project whose
branch cannot be read gets a guess; or one of our own messages changes.

### Task 9: Cut 6, the threads template, and a refusal that names it

**Files:** `scripts/goal-threads-template.md` (new); `scripts/goal-tree.py` and its list;
`docs/marketplace/components.json`; `docs/marketplace/shipping-sets.json`; the pin file; the growth log; the
instrument (the world builder copies the template; Register).

**Interfaces:**
- Consumes: the refusal of `goal-tree.py` for an absent threads file (`docs/goal-threads.md does not exist`); the
  precedent of `scripts/backlog-template.md` (a file of component `gen-backlog-page`) and
  `scripts/features-template.md`; the nodes of `scripts/features-template.md` (`welcome-screen`, `setup-notes`,
  `site-pages`, `reader-site`).
- Produces: the template, a file of component `goal-tree` in the map and in `shipping-sets.json` (its `files`,
  its expected count, and the package's list of installed files if the templates of the other two components are listed there:
  the builder reads how `scripts/backlog-template.md` is entered and does the same); the refusal also holds the
  template's path and the copy command.

The template holds one goal heading for a node of the features template and one thread line under it, in the form
the probe for this plan used (`## GOAL welcome-screen`, a quoted request line, one `- fix · backlog #1 · …` line),
so a project that copies all three templates has a tree at once.

| Case | Input | Expected | Here | Fails for one reason |
|---|---|---|---|---|
| `explain wave 4 cut 6: the refusal names the template` | a project with no threads file | exit 2; `docs/goal-threads.md does not exist`; the path `scripts/goal-threads-template.md` | same words, one more sentence | the path is absent |
| `explain wave 4 cut 6: the template is a tree` | the template parsed by the script's own reader beside the features template | no refusal; one thread under `welcome-screen` | n/a | the template is malformed or names no node |
| `explain wave 4 cut 6: the template's row is in the backlog template` | both templates | the thread's backlog number is a row of `scripts/backlog-template.md` | n/a | the two templates drift |

- [ ] Read how `check-docs.py` and `check-reference-namespace.py` treat a new `.md` under `scripts/` (NOT READ for this plan); follow what `scripts/backlog-template.md` does.
- [ ] Write the cases; write the template; make the edit; run the suite and the closure command of W4-1.
- [ ] `wave4_world` copies the shipped template in place of its own four lines; delete those lines.
- [ ] Entries (estimate 2); the places of the mutation table.
- [ ] Footer. **Register:** `w4-missing-input-R1`.
- [ ] Commit: `Goal tree: a threads template ships, and the refusal for a missing threads file names it (backlog #1115, cut 6)`.

**FAILS IF** the template is in no component of the subset; or the refusal does not name it; or the template
copied as written does not give a tree.

### Task 10: Cut 7, the command file is shipped and names only what ships

**Files:** `.claude/commands/goal-tree.md`; `docs/marketplace/components.json`;
`docs/marketplace/shipping-sets.json`; the instrument's lists (Register).

**Interfaces:**
- Consumes: the file's fenced block today (`python3 scripts/regen-pages.py --page goal-tree; python3
  scripts/goal-tree.py --print`); the plain command's refusal here, which names the runner between backticks
  (Task 2 keeps it); `follow_command_file` (Task 4).
- Produces: one text for both places. Its fenced block is `python3 scripts/goal-tree.py` and then
  `python3 scripts/goal-tree.py --print`. In a project with no runner the first builds the page. Here the first
  exits 2 and names the runner, and the reader runs that and goes on: spec §1's rule, written into the file in one
  sentence. The text names no port, no backlog row number and no script outside the subset; it keeps the six
  things cut 7 keeps (P7 (d) observes four: `goal-tree.py --print`, `CANNOT RUN`, `session-state.py --add`, four
  numbered rules).

| Check | Input | Expected | Fails for one reason |
|---|---|---|---|
| `w4-command-text` | the new file | MET | a port, a row number or an outside script is in the text |
| `w4-command-shipped` | the map | MET | the file is in no component |
| `w4-command-followed` (CI) | the world | MET | the block does not end with exit 0 there |
| by hand, in a scratch clone with a scratch home and a stand-in `gh` | the same file | the first command exits 2 and names the runner; the follower's end is exit 0 | the text works only in a new project |

- [ ] Write the text; show the owner's quoted words and the two unobserved things (the note on the first line of `--print`, the reply's format) are still in it, by `diff` against today's file in the pull request.
- [ ] Add the file to component `goal-tree` in both maps; run the closure command. Whether closure reads a command file for script names was NOT PROBED: if it reports a gap, the gap is the finding, and it is reported.
- [ ] Footer. **Register:** the three `w4-command-*` targets.
- [ ] Commit: `Goal tree command: one text that works here and in a new project, and it ships (backlog #1115, cut 7)`.

**FAILS IF** the file names the runner, a port or a backlog row; or following it in the world does not end with
exit 0 and a page; or following it in a clone of this repository does not.

### Task 11: Cut 8, the state report says nothing about a run the project lacks

**Files:** `scripts/session-state.py` and its list; the pin file; the growth log; the instrument's lists.

**Interfaces:**
- Consumes: `render`, `collect`, `fetch_sweep_red`, `fetch_green_markers`, `green_sweep_status`, `MARKER_NAME`
  (`full-sweep-green`) and `main_checkout` of `session-state.py`.
- Produces: `has_nightly_sweep(main) -> bool`: true when a file under `.github/workflows/` of the main checkout
  holds `MARKER_NAME`. Where it is false, `collect` makes neither call and `render` prints neither line.

| Case | Input | Expected | Here | Fails for one reason |
|---|---|---|---|---|
| `explain wave 4 cut 8: no workflow holds the marker, no line and no call` | a fixture with no workflows folder; then one whose workflow lacks the name | neither line; the injected `gh` is asked neither question | n/a | the lines are unconditional, or the calls are still made |
| `explain wave 4 cut 8: a workflow holds the marker, both lines` | a fixture whose workflow uploads `full-sweep-green` | both lines, as today | both | the signal reads the wrong folder or name |
| `explain wave 4 cut 8: the name read is the marker's own` | `MARKER_NAME` replaced in the fixture and the module together | still both lines | — | a second literal of the name |

- [ ] Write the cases; make the edit; run the suite (197 today); run `python3 scripts/session-state.py` here and quote both lines.
- [ ] Entries (estimate 2); the places of the mutation table.
- [ ] Footer. **Register:** `w4-no-sweep-lines`.
- [ ] Commit: `State report: the nightly sweep's two lines appear only where the project has that run (backlog #1115, cut 8)`.

**FAILS IF** in the world a line begins `SWEEP-RED ISSUES` or `FULL SWEEP`; or here either is absent.

### Task 12: The conventions page (part K)

**Files:** `scripts/goal-tree-conventions.md` (new); `docs/marketplace/components.json`;
`docs/marketplace/shipping-sets.json`; the instrument's lists (Register).

**Interfaces:**
- Consumes: the table of spec §2 (R1 to R13); `session-state.py --add`; the thread-line form of the threads
  template (Task 9); the answers file's shape, `{"answers": [{"key", "asked", "q", "a"}]}` (`load_answers` of
  `goal-tree.py`); `has_nightly_sweep` (Task 11) and `default_branch` (Task 8), each in one sentence.
- Produces: one page, a file of component `goal-tree`: what a project must have and what it sees without each
  (the thirteen rows, in a reader's words); that `docs/asks/` must hold a `.gitkeep`; one fenced example of the
  command that adds a ledger entry; one fenced example of a thread line; that `check-ask-store.py` run plain
  expects this repository's own record and is not part of building the page.

| Check | Input | Expected | Fails for one reason |
|---|---|---|---|
| `w4-conventions` (CI) | the page, the world | MET | an input unnamed, an example absent, or an example that does not run as written |
| by hand in a scratch world | the two examples, as written | the first exits 0; `--snapshot --print` shows the entry and the thread | the example was written, not run |

- [ ] Write the page after Tasks 8, 9 and 11 have merged, so each sentence states what the code does; run both examples in a scratch world and paste the output in the pull request.
- [ ] Add the file to component `goal-tree` in both maps; run the closure command.
- [ ] Footer. **Register:** `w4-conventions`, `w4-subset-holds`.
- [ ] Commit: `Goal tree: one page says what a project must have and how the ledger and threads file are written (backlog #1115)`.

**FAILS IF** the page is in no component of the subset; or it leaves out a row of the table or the `.gitkeep`
rule; or either example fails as written.

### Task 13: The clone, P8, and the required list complete (part J, third)

**Files:** `scripts/check-explain-waves.py` and its list; `ci.yml`; the pin file; the growth log.

**Interfaces:**
- Consumes: every target of Tasks 3 and 4; `follow_command_file`; `w3-mutations-grew` and `WAVE3_CUTS` as the
  pattern; `WAVE4_BASE`; the refusal of the plain command here.
- Produces: `wave4_clone(ctx)`: `git clone` of the tree under test into the run's folder, run with an environment
  built from nothing (a scratch `HOME`, a scratch `TMPDIR`, the stand-in `gh` first on `PATH`, no
  `EXPLAINER_SERVE_ROOT`, no token), so the three places [F28] names (the home folder, the temp folder, the
  clone's own `.claude/`) are all inside the run's folder; `WAVE4_CUTS`; the targets below; `W4_NOT_YET_REQUIRED`
  empty.

| Target | Done item | Observes | NOT MET when |
|---|---|---|---|
| `w4-suites-here` | P8 (a) | the suites of `goal-tree.py` (at least 1127 cases) and of every other script a cut edited | one exits other than 0, or the count is lower |
| `w4-clone-runner` | P8 (b) | in the clone: the command the plain refusal names | exit not 0; no newer `goal-tree.html`; our archive link or refresh line absent |
| `w4-clone-command` | P8 (c) | in the clone: `follow_command_file`; the file's bytes beside the world's copy | the end is not exit 0; no tree; no newer page under the scratch home; the bytes differ |
| `w4-mutations-grew` | P8 (d) | each list against `WAVE4_BASE`, by the case-name prefix of each cut | a script a cut edits has no entry for that cut; the pin file disagrees with a list |

Suite cases: the clone's environment holds no variable of the caller's but those named; a listing of the real
home is not read at all (the builder is given the folder, and a case fails if it is outside the run's folder);
`W4_NOT_YET_REQUIRED` is empty; W4-2's list equals `WAVE4_TARGETS`.

- [ ] Write the cases; build the clone, then the targets. Where the page root of the clone is (the scratch home, since the server's default root is under the home folder) is read from `--print-out` in the clone, not written as a literal.
- [ ] Grow W4-2's list to every target; read `T`; set the cap.
- [ ] Entries (estimate 2); the places of the mutation table.
- [ ] Footer. **Register:** the four targets; the not-yet list is deleted with its case.
- [ ] Commit: `Explain wave 4: a clone of this repository builds the same page as before, and every case is required (backlog #1115)`.

**FAILS IF** a target of wave 4 is not in W4-2's list; or a run of the clone writes outside the run's folder; or
P8 (c)'s two files differ.

### Task 14: The acceptance run and its record (part J, last)

**Files:** `scripts/check-explain-waves.py` (`accept_wave4`, after `accept_wave3`); the acceptance record under
`docs/reviews/`; `docs/marketplace/spend-log.md`; `docs/roadmap-to-launch.md` and `docs/backlog.md` row 1115 (the
tick rides in this pull request).

**Interfaces:**
- Consumes: `accept_wave3` as the pattern; every target of wave 4; CI's run of pin W4-2 on this task's pull request.
- Produces: `accept_wave4`; one record naming the commit, the CI run, each target with MET or NOT MET, and the
  hours spent beside 15.0 and 25 to 32.

- [ ] Write `accept_wave4` with one suite case: a record with one target NOT MET is refused.
- [ ] Open the pull request; when CI's W4-2 step is green, write the record from that run's output, not from memory.
- [ ] Sum the spend log's section; state the ratio beside × 1.67 and × 2.11.
- [ ] Commit: `Explain wave 4 is accepted: the goal tree builds in a new project with one command (backlog #1115)`.

**FAILS IF** the record names a target that CI's run did not report MET; or it names no run.

## Every done item, and what shows it

"Target" is a target of `scripts/check-explain-waves.py --wave 4`, run by CI's step of pin W4-2. "Case" is a suite
case of the named script. Every target is required by the end of Task 13.

| Done item | Task that makes it true | What shows it |
|---|---|---|
| P1 (a) the subset holds wave 3, `goal-tree` and the owners of the three files | 1, then 9, 10, 12 | target `w4-subset-holds`; case `explain wave 4 P1: the subset holds wave 3 and the ten` |
| P1 (b) closure exits 0 with `0 gaps` | 1 | pin W4-1; target `w4-closure` |
| P1 (c) both CI steps, every case required | 1, 3, 13 | cases `explain wave 4 P1: the closure step is pinned` and `… the run step is pinned`; Task 13's case that W4-2's list equals `WAVE4_TARGETS` |
| P2 (a), (b), (c) | 2 | target `w4-plain-builds`; case `explain wave 4 cut 1: no runner, the plain command builds` |
| P2 (d) here the plain command refuses and names the runner | 2 (kept) | target `w4-here-refuses`; case `explain wave 4 cut 1: a runner, the plain command refuses` |
| P2 (e) `--print-out` | 2 | target `w4-print-out`; case `explain wave 4 cut 1: --print-out prints the home and writes nothing` |
| P3 (a), (b) | holds today | target `w4-page-nodes-threads` |
| P3 (c) | 6 | target `w4-page-waiting`; case `explain wave 4 cut 3: no record file, no row is pending` |
| P3 (d) | 7 | target `w4-page-words`; the three "needs" cases of cut 4 |
| P3 (e) | 7 | target `w4-page-links` |
| P4 (a) to (d), rows R1 to R13, each run twice | 4; R1 by 9; R7 by 8 | targets `w4-missing-input-R1` to `-R13`; Task 4's MET and NOT MET cases for each letter |
| P4 (e) the page on `main` | 8 | target `w4-main-page` |
| P4 (e) the state report on `main` | 8 | target `w4-main-state-report`; case `explain wave 4 cut 5: the state report names the branch` |
| P5 (a), (c) | holds once Task 2 writes the page into the page root | target `w4-served` |
| P5 (b) | 5 | target `w4-qbox-first-page`; case `explain wave 4 cut 2: a first page has the question box` |
| P6 (a), (b) | holds once Task 2 writes the page into the page root | target `w4-features-links` |
| P7 (a) | 10 | target `w4-command-shipped` |
| P7 (b), (d) | 10 | target `w4-command-text` |
| P7 (c) | 10 | target `w4-command-followed` |
| P8 (a) | every cut | target `w4-suites-here` |
| P8 (b) | 2 (kept), 7 (kept) | target `w4-clone-runner` |
| P8 (c) | 10 | target `w4-clone-command` |
| P8 (d) | every cut | target `w4-mutations-grew`; CI's mutation sweep and `check-sweep-growth.py` on each pull request |
| P9 (a) to (d) | 12 | target `w4-conventions` |
| P10 (a), (b) | 11 | target `w4-no-sweep-lines`; the three cases of cut 8 |
| spec §4, "cut 3 … the plan adds a case" | 6 | target `w4-backlog-page-unchanged`; case `explain wave 4 cut 3: our own record file is present` |

Each row of the spec's own table "each cut, and the observation that is false when its file is left alone" is a
row above: cut 1 → P2 (a), (b), (e) and the suite of `regen-pages.py`; cut 2 → P5 (b); cut 3 → P3 (c); cut 4 →
P3 (d), (e); cut 5 → R7 and P4 (e); cut 6 → P1 (a) and R1; cut 7 → P7 (b), (c) and P8 (c); cut 8 → P10 (a).

## The nine points spec §5 carried to the plan

| Point | Answer | Ground |
|---|---|---|
| 1. Where the conventions page lives | `scripts/goal-tree-conventions.md`, a new file of component `goal-tree`, beside the three templates. No existing shipped file holds it: the command file is read by an agent on every use and must stay short, and the templates are copied into a project | READ: the shipped files of the subset |
| 2. How the page root is found | `served_root` of `brief-compose.py`, through a `default_out()` of the same shape as the features page's | READ; Task 2's fourth case holds the two equal |
| 3. The home of cut 3 | `_initial_pending` of `backlog_vocab.py`; its one caller and four readers were read; fallback `needs_owner` of `goal-tree.py` | MEASURED: both prototypes, nine suites (see *Measured for this plan*) |
| 4. `check-ask-store.py` run plain | left as it is. It is not on the path that builds the page; in the world it exits 1 and names our frozen record. The conventions page says so, and a backlog row is to be filed by the coordinator (this plan edits no row) | MEASURED: the run |
| 5. A correct answers file | the page shows the question and the answer in one `<details class="qa` under the goal the key names; exit 0 | MEASURED |
| 6. The earlier snapshot of P4 (d) | a successful plain build in the world, then a second thread appended, then the row's input removed | INFERRED: `--page` with no snapshot refuses with `holds no complete snapshot` (measured), and a live build writes one; the three steps in order were NOT RUN |
| 7. How the state report knows the nightly run exists | a file under `.github/workflows/` of the main checkout holds `MARKER_NAME`; a project that copies the workflow gets the lines, one that does not gets neither, and no setting is added | MEASURED here (18 lines hold the two names); the world has no workflows folder |
| 8. The clone of P8 | `git clone` into the run's folder, an environment built from nothing with a scratch `HOME` and `TMPDIR`; a case fails if the builder is given a folder outside the run's own | NOT RUN; [F28] is the spec's measurement of what the runner writes |
| 9. The branch, when the remote's default is not recorded locally | the local record first; else `git ls-remote --symref origin HEAD`; else a refusal naming `git remote set-head origin -a` | MEASURED on git 2.49.0, both paths |

## Points that would change the spec, and points reported

None of these was chosen where it would change the spec. Each is for the coordinator or the owner.

1. **Cut 3 at its root changes a new project's backlog page too.** With no migration record, each row of a new
   project's backlog shows its own status; today each shows the `undecided` chip. The spec's cut 3 speaks of the
   goal tree only, and wave 2 accepted the backlog page of a new project as it is. This plan builds the root fix
   because the two pages then agree, and because wave 2's own cases bind the old map themselves (READ, NOT RUN
   against the edit beyond the instrument's suite, 435 of 435). If the owner wants a new project's backlog page
   left exactly as wave 2 accepted it, Task 6 becomes the caller-only edit in `needs_owner`, at the same price.
2. **Part J's hours are the spec's own open figure.** Spec §2 says the 3.75 hours were not argued again after P4
   grew. This plan does not re-argue them; it names Task 4 as the task that will show it.
3. **The nightly sweep has 5 s to spare, and the two readings disagree.** The coordinator's working rule for branch
   `agenda-lows-1229` is "no net new mutations". The partition run in memory for this plan says the limit is the
   worst shard, which holds another script's entries, and that this plan's 44 entries leave it where it is. That is
   INFERRED from a simulation. Each task therefore runs `sweep-costs.py --fit` on its own merged tree and stops if
   it does not fit; what to do then (raise the limit, retire entries, re-price) is not this plan's choice.
4. **P1 (a) cannot be true at the end of part A.** Two of the three files it names do not exist until Tasks 9 and
   12. The spec's staging says part A is first "so closure is in CI before any cut", which Task 1 does; the three
   files join as they become shippable. No done item changes; the order inside part A does.
5. **The spec's staging says cuts 2 to 8 are built one at a time.** This plan keeps one merge at a time and offers
   side-by-side building where two tasks edit no common script. The coordinator may ignore the offer.

## Human steps

None before Task 14. In Task 14 a person reads the acceptance record. P3 (e), P5 and the links are observed by a
trial server on its own port, never port 7391; a real browser is not claimed (spec, *Not claimed*).

## Before every push

As the wave 3 plan: every `python3 scripts/check-*` step of `ci.yml`, taken from the file, except two kinds that
only CI runs: the mutation sweep and the instrument's `--wave <n> --run` steps; `check-review-recorded` for the
branch; `python3 scripts/check-plan-code.py --anchors .`; `python3 scripts/sweep-costs.py --fit`; then, after the
commit, `python3 scripts/check-ask-store.py --base origin/master`, whose message must begin `ok — `. A task that
edited `docs/backlog.md` also runs `python3 scripts/gen-backlog-page.py --self-test`.

## Post-Plan Gate

The checklist's steps (`docs/process-checklists.md` → *Post-Plan Gate Checklist*), review ids
`explain-w4-plan-r<N>-claude`, `-codex`, `-coordinator`. Before round 1 the coordinator extracts and runs this
plan's commands. Reviewers are asked to REFUTE:

1. Every lettered observation of P1 to P10 has a target that is NOT MET when it is false, required by the end of
   Task 13, and a task that makes it true.
2. No task consumes a name a later task produces (`python3 scripts/check-plan-task-order.py <this file>`).
3. Each cell of `W4_ROWS` as Task 4 will write it is the spec's cell.
4. In this repository, after every cut, no command but the plain build's destination prints or writes differently.
5. Two tasks named as buildable side by side edit no common script.
6. The prices sum to 15.0 argued hours and no task is unpriced.
7. No task adds a mutation target, a second NOT RUN mechanism, a script, or a second rule for the page root, the
   runner, a page's existence or the default branch.

## Choices the spec left open, and what this plan chose

| Choice | Chosen | Why | Kind |
|---|---|---|---|
| Where the three new shipped files join the map | component `goal-tree`, each in the task that makes it shippable | the two templates already belong to their generators' components; a file that names absent scripts must not ship before cut 7 | structural |
| How "no runner" is known (cut 1) | `register_pages` of `explainer-serve.py` returns None | it is the rule the server's own 400 answer already uses | structural |
| The home of cut 3 | `_initial_pending` | point 3 above; reported as point 1 of the section before | structural |
| The question box's source on a first page (cut 2) | the shipped seed page | it is already installed with the package and already named by the script's own advice | structural |
| What decides a link (cut 4) | the page's file is in the page root at build time | the features page decides its own links this way and reports the same words | structural |
| Where the branch rule lives (cut 5) | `session-state.py`, read by `goal-tree.py` | `goal-tree.py` already imports that script; the other direction would be a new import | structural |
| The signal for cut 8 | a workflow file holds the marker's name | point 7 above | structural |
| Part J in four tasks | the world first, P4 second, the clone third, the record last | each cut needs a target to turn; the clone needs every cut | transitional |
| Part L inside each task | each task writes its own entries | the spec's staging says each cut brings its own | transitional |
| `W4_NOT_YET_REQUIRED` | a list that only shrinks, deleted by Task 13 | wave 3's instrument does the same | transitional |
| The threads the world uses before Task 9 | four lines written by the builder, deleted in Task 9 | the template does not exist yet | transitional |

## What was run for this plan, and what was not

**Run** (2026-12-29, scratch copy of `2c9ceca9c`, scratch home, stand-in `gh`; the copies are deleted): every row
of *Measured for this plan*. In short: the trial closure of 24; the plain command, `--print-out`, `--out`,
`--snapshot --print` in three worlds (`master`, no threads file, `main`); the page's words, links and ids counted;
both prototypes of cut 3 with nine suites over the first; the two ways of reading the default branch; the features
page's four links after the goal tree; a correct answers file; `check-ask-store.py` plain; `session-state.py` in
the world; `sweep-costs.py --fit`, and the partition in memory over edited counts.

**Read, not run:** the diff of branch `agenda-lows-1229` against `origin/master` (names of the functions it
edits); `register_pages`, `SERVED_ROOT_PAGES`, `default_out` of the features page, `thread_handoff`, `render`,
`_initial_pending` and its readers; wave 2's after-side cases in the instrument; the wave 3 plan; the four
coordinator rulings on the spec.

**Not run, and why:**

| What | Why | Who observes it |
|---|---|---|
| `check-explain-waves.py --wave N --run` | refused locally by the brief and by this plan | CI, pin W4-2 |
| any `--mutate` | the same | CI's sweep; Task 6 runs the one short list |
| a trial server: P3 (e), P5 (a), (c), every answer of 200 or 404 | not needed to choose; [F15] and [F24] are the spec's measurements | Task 3's targets |
| the clone of P8 (b), (c), and the runner | a clone that runs the runner writes three places; left to a builder with the isolation of Task 13 | Task 13 |
| the suite of `regen-pages.py` | not run for the spec either (its table says READ, NOT RUN) | Task 2 |
| the emitters of the four `/goals` links | counted on the page, not located in the code | Task 7's first step |
| the row runner over R1 to R13 | [F6] to [F32] are the spec's measurements; R1's refusal and R7 were re-run here | Task 4's third step |
| whether closure follows script names inside a command file | not probed | Task 10's second step |
| how `check-docs.py` and `check-reference-namespace.py` treat a new `.md` under `scripts/` | not read | Tasks 9 and 12 |
| the three steps of point 6 in order | not run | Task 4 |
| `T`, the duration of W4-2's step | no such step exists | Task 3 |

## Self-review notes

- **Coverage.** Every lettered observation of P1 to P10 has a row in *Every done item*; the spec's cut table and
  its "the plan adds a case" each have one.
- **Names.** `default_out`, `runner_registered`, `page_exists`, `default_branch`, `fetch_refspec`,
  `has_nightly_sweep`, `wave4_world`, `w4_child`, `W4_ROWS`, `follow_command_file`, `wave4_clone`, `accept_wave4`
  are this plan's names. Searched in `scripts/*.py`: `default_out` exists in the page generators (not in
  `goal-tree.py`, where this plan adds it in the same shape); `default_branch` exists only as a parameter name in
  `scripts/push-command.py`; the others are free. `scripts/check-ci-watched.py` reads `refs/remotes/origin/HEAD`
  inline with a fallback to `origin/master`; it is outside the subset and Task 8 does not touch it (a second copy
  of the rule, reported, not folded here).
- **Estimates.** The entry counts are estimates and are marked so; the hours are the spec's, and the split of part
  J and part L is this plan's.
- **Weakest places:** Task 4's price; cut 3's side effect (point 1); the sweep's 5 s (point 3); cut 4's emitters
  not yet located.
