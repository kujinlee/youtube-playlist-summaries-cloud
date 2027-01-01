# Explain plugin, wave 4 — implementation plan (the goal tree in a new project; cuts 1 to 8)

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

<!-- lands-as: explain wave 4 -->

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development, a new subagent per task,
> fold and review round. Steps use checkbox (`- [ ]`) syntax.

**Status:** 🟠 current — DRAFT plan, written 2026-12-29 from the approved spec
`docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md` (owner approved 2026-12-29 with every recommended
answer: Q1 B, Q2 A, Q3 A). Phase 2: dual adversarial review to convergence or the round cap
(`docs/review-method.md` §0 Q4c) before any task is dispatched. **Review round 3 and the architecture review folded**
(`docs/reviews/coordinator/explain-w4-plan-r3-coordinator.md`, five findings;
`docs/reviews/architecture-review-2026-12-29-explain-w4-plan.md`), after rounds 1 and 2. Nothing is built.
**Round 4 is filed, not folded: whoever builds Task 13 reads backlog #1125 first.** Its three points on Task 8
are written into Task 8 by the correction of 2026-12-30, with the review of that task's list of behaviours.
**Six points are reported, not chosen** (*Points that would change the spec, and points reported*).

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
the ten of [F1]. The rows named "Branch lookup" were run in scratch repositories that a scratch script built, under
a scratch home folder, on git 2.49.0; "the record" is `git symbolic-ref -q refs/remotes/origin/HEAD` and "the
remote" is `git ls-remote --symref origin HEAD`. The rows named "Round 2" were run on 2026-12-29 for review round
2: in a scratch copy of `48b45c3be`, and in scratch clones of a scratch remote that was then moved away ("no
network"), under a scratch home, with a stand-in `gh`, on git 2.49.0. Nothing in the repository was changed. What
was NOT run is in
*What was run for this plan, and what was not*.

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
| Branch lookup: a plain clone, as the main checkout is | the record answers `refs/remotes/origin/master`, exit 0 | `git clone <origin>`, then the record |
| Branch lookup: a worktree | the record answers `refs/remotes/origin/master`, exit 0: a worktree shares the refs of its main checkout | `git worktree add <path> -b side`, then the record there |
| Branch lookup: a checkout made by a depth-1 fetch into another ref alone, one shape a checkout can have | the record exits 1; the remote answers `ref: refs/heads/master HEAD`, exit 0. With an origin whose branch is `main` the remote answers `refs/heads/main` | `git init`, `git remote add origin <origin>`, `git fetch --no-tags --prune --depth=1 origin +<sha>:refs/remotes/pull/7/merge`, then both |
| Round 2. Branch lookup: a checkout made by a fetch of the whole history, the shape `fetch-depth: 0` asks for in job `verify-2` (`ci.yml`) | the record answers `refs/remotes/origin/master`, exit 0; the checkout is not shallow. git 2.49.0 writes the record during that fetch. A depth-1 fetch of one commit into `refs/remotes/origin/master` has the record too. The git version of CI's runner is NOT VERIFIED; that an older git leaves no record there is INFERRED. The rule answers in both | `git init`, `git remote add origin <origin>`, `git fetch --prune origin '+refs/heads/*:refs/remotes/origin/*' '+refs/tags/*:refs/tags/*'`, then the record |
| Branch lookup: the private clone of a source that is on another branch | the record answers `refs/remotes/origin/feature2`, exit 0, which is wrong: it is the branch the source had checked out. A fetch of that branch from the real origin exits 128, `couldn't find remote ref`. After `git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/master` the record answers `refs/remotes/origin/master` | `git clone --shared --no-checkout <source on feature2>`, then the steps of `clone_tree` in `scripts/regen-pages.py`, then the record |
| Branch lookup: no record, and a remote that cannot be reached | the record exits 1; the remote exits 128. Today's `git fetch origin` of `master` exits 128 there too, so the fetch in `collect` loses nothing. The two commands that never fetch do answer there today (the two rows below) | `git remote set-head origin -d`, `git remote set-url origin <a path that is absent>`, then both, then the fetch |
| Branch lookup: no remote | the record exits 1; the remote exits 128, `'origin' does not appear to be a git repository`; `git remote set-head origin -a` exits 128 too; today's fetch exits 128 | `git init`, a commit, then each command |
| Branch lookup: a record that names a branch the remote no longer has | the record answers `refs/remotes/origin/old`, exit 0; the fetch of it exits 128, `couldn't find remote ref refs/heads/old` | the origin's branch renamed after the clone, then the record and the fetch |
| Branch lookup: a record, and a remote that cannot be reached | the record answers `refs/remotes/origin/master`; the remote is not asked (asked by hand it exits 128) | a plain clone, `git remote set-url origin <a path that is absent>`, then both |
| Correction of Task 8. Branch lookup: whether the remote still has the record's branch, asked without git's words | the fetch of the gone branch exits 128 and its sentence is German under `LANGUAGE=de` (`Konnte Remote-Referenz refs/heads/old nicht finden`); `git ls-remote --exit-code origin refs/heads/old` exits 2 with no output; for a branch the remote has it exits 0; with the remote's folder moved away it exits 128 | the clone of the row above, then the remote moved away |
| Correction of Task 8. Branch lookup: the repair after a rename | `git remote set-head origin -a` alone exits 1, `Not a valid ref: refs/remotes/origin/release/é`, and the record stays; after `git fetch origin` it exits 0 and the record names the new branch | the same clone, the remote's branch renamed to `release/é` |
| Correction of Task 8. Branch lookup: what the remote prints | for a branch `release/é`: `ref: refs/heads/release/é`, a tab, `HEAD`, the name raw; for a remote whose `HEAD` is a commit: the sha, a tab and `HEAD` alone, exit 0; for an empty remote: nothing, exit 0; a record can be set to `refs/heads/elsewhere`, exit 0 | `git ls-remote --symref origin HEAD` in scratch clones; `git symbolic-ref` |
| Correction of Task 8. `backlog_status.py` in a world on `main` with no migration record | `--migrate` exits 2, ``CANNOT RUN — cannot read `origin/master`: no such commit. NOT CHECKED.``; `--check` and `--check --base origin/main` exit 0, `no migration record — the migration has not run` | a scratch repository on `main` with a copy of `scripts/` and a one-row backlog |
| Round 2. `session-state.py --done <id>` today, with no network: in a clone that has the record, and in one whose record was deleted | both check the thread: `this entry's thread is on NO tracked goal on origin/master`, then `ledger: removed job1`, exit 0. It reads `origin/master:docs/goal-threads.md` with `git show` and asks no remote | `--add` then `--done` in each clone, the remote's folder moved away first |
| Round 2. `goal-tree.py --landed <this plan>` today, with no network: the same two clones | both exit 0 and print 17 lines, `tasks named in merged subjects 0 of 14` among them. It reads `git log origin/master` and never fetches | run in each clone |
| `session-state.py` in the world | prints `SWEEP-RED ISSUES: …` and `FULL SWEEP: …`; asks `gh` for issues labelled `sweep-red` and for the artifact `full-sweep-green` | run; the stand-in's log |
| Workflow files that hold `full-sweep-green` or `sweep-red` here | 18 lines, all in `.github/workflows/ci.yml`: `full-sweep-green` 7, `sweep-red` 11. No other workflow file holds either | `grep -c` over `.github/workflows/` |
| The goal tree built first, then the features page | 4 links `/goal-tree#goal-<slug>`, 4 ids, each link names one | run |
| A correct answers file | exit 0; the page holds the question and the answer in one `<details class="qa` (0 before) | run, with `{"answers": [{"key": "goal:welcome-screen", "asked": …, "q": …, "a": …}]}` |
| `check-ask-store.py` plain in the world | exit 1, `REFUSED — L1: docs/dashboard-entries.md is missing at HEAD` | run |
| Cut 3 at its root: `_initial_pending` returns an empty map when the record file is absent | the world lists `backlog #3`; here 3 cases change in 2 suites (`backlog_vocab.py` 6 of 7, `backlog_status.py` 104 of 106) and 7 suites are unchanged (`goal-tree.py` 1127, `gen-backlog-page.py` 354, `check-features.py` 157, `check-docs.py` 22, `gen-features-page.py` 132, `session-state.py` 197, `check-explain-waves.py` 435) | the edit applied in the copy, nine suites run; baseline of five run first, all green |
| The same cut in its caller only (`needs_owner` of `goal-tree.py`) | the world lists `backlog #3`, with the word `needs-you` left in its text; no case of `goal-tree.py` changes | a prototype in a world |
| Round 2. Cut 3's entry in the list of `backlog_status.py`: in `classify_rows`, the two lines `with bound_pending(EVERY_ROW):` and `rows = _parsed(text, unread)`, given together as the anchor (the first line alone matches twice in `scripts/backlog_status.py`, the two together once), become `with bound_pending(_V.PENDING):` and the same second line | with cut 3 applied and the new case of Task 6 added, the suite is green, 107 of 107. With the entry's edit it exits 1, 31 of 107 cases fail, the new case among them: `got ['[]', 'ValueError']`. The other 30 are existing cases whose fixtures hold no record. Without cut 3 the same edit leaves the new case's classifier line as it was (`[(7, False)]`): beside no record the edit shows only after cut 3. No entry of the 119 holds the text `bound_pending(EVERY_ROW)` (a search of the list) | the copy with cut 3, the two re-pins and the new case; the suite run green, then with the edit, then with the edit and without cut 3 |
| The nightly sweep's fit | 11,339 mutations in 132 shards; worst shard 1,955 s; 4,075 s of 4,080 s used, 5 s to spare | `python3 scripts/sweep-costs.py --fit` |
| What moves the worst shard | the worst shards hold `ci-capacity.py`'s entries, not the goal tree's; goal-tree +15, +27, +60, +150 entries leave it at 1,955 s; +400 moves it to 1,981 s and no longer fits. The 50 entries this plan estimated before Task 8's correction (goal-tree 24, the instrument 15, session-state 6, regen-pages 2, explainer-serve 1, backlog_vocab 1, backlog_status 1) leave it at 1,955 s over 11,389 mutations; with the 15 of `agenda-lows-1229` too, 1,955 s over 11,404. The 57 after the correction (goal-tree 29, session-state 8) are NOT RUN through the partition; Task 8 runs it first | `sweep_partition` of `check-plan-code.py` run in memory over edited counts (a scratch script; INFERRED from it, CI has not run it) |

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
  1.0 s). `backlog_status.py` is not (119 entries at 17.0 s). For every other script of this plan the builder shows each new or re-bound entry by hand: its edit applied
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
| the price behind those seconds | the script's row of `scripts/sweep-costs.json` (key `targets`), read, not edited: 12.9 s (`goal-tree.py`), 15.261 s (`session-state.py`), 83.0 s (`explainer-serve.py`), 11.7 s (`regen-pages.py`), 27.0 s (`check-explain-waves.py`), 1.0 s (`backlog_vocab.py`), 17.0 s (`backlog_status.py`) |
| any task that adds entries | `python3 scripts/sweep-costs.py --fit` is run after `master` is merged in, and its last line is quoted in the pull request. It has 5 s to spare today. If it says the sweep no longer fits, the task stops and reports: raising the nightly limit or retiring entries is not this plan's to choose |
| a mutation whose anchor line a task moved or re-indented | the entry is re-bound, then `python3 scripts/check-plan-code.py --anchors .` |
| a new mutation TARGET, a script with no list today | a new list file, a new row in `sweep-costs.json` and the script's name in the pinned script list of `scripts/check-plan-code.py`. **Every script this plan edits has a list today** (`ls scripts/mutations/`: `goal-tree.json`, `session-state.json`, `explainer-serve.json`, `backlog_vocab.json`, `backlog_status.json`, `regen-pages.json`, `check-explain-waves.json`), **so no task does this.** A task that finds it needs one stops and reports |
| a cut adds its first entry to a script | nothing more in that task. Every cut's task has merged before Task 13 (*Slice map*); Task 13 then writes `WAVE4_CUTS` whole. Task 13 reads each list against `WAVE4_BASE`, the literal Task 1 wrote, and names every pair of a cut and a script that has no new entry |
| an entry a task re-binds or inverts | it keeps its name and its place; it is not a new entry and moves no count. Its `expect` names a case that the task shows red by hand |

**What new entries in `goal-tree.json` need.** A count line (shared with `agenda-lows-1229`, which moves it by 15),
a growth line of the entries × 12.9 s, and the fit read again. This plan estimates 29 entries there (374 s) and 57
entries in all, 1,027 s as the sum of the rows of *Prices* (INFERRED from the estimates there); the exact numbers are
the ones each task writes.

### Wiring pins

Each is a step of job `verify-2` in `.github/workflows/ci.yml`. The task that adds one adds a suite case of the
instrument that fails when the whole command string is absent (`pin_red`).

| Pin | Step | Added by |
|---|---|---|
| W4-1 | `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-4`, named `shipping subset explain-wave-4 is closed (W4-1)` | Task 1 |
| W4-2 | `python3 scripts/check-explain-waves.py --wave 4 --run --require <list>` | Task 3 adds it; every later task up to Task 13 grows the list. Task 14 does not |

`pin_red` compares the whole command, so a task that grows W4-2's list in `ci.yml` grows `WAVE4_REQUIRED` in the same
pull request. The cap rule of the wave 3 plan holds: a task that grows the list reads the step's duration `T` from
its own pull request's CI run and sets `timeout-minutes` to 1.25 × `T` + 240 s, rounded up to a minute. `T` for
wave 4 is NOT MEASURED; Task 3 sets the first cap from its first CI run.

### The per-task footer

Every task ends with: the suite of each script it edited, run and quoted; the checks of *Before every push*; the
**Register** step; a dual review (round 1 both halves, later rounds alternating, the round cap of
`docs/review-method.md` §0 Q4c). Review ids: `explain-w4-task<N>-r<k>-claude`, `-codex`, `-coordinator`. A behaviours
review (`explain-w4-task<N>-behaviours-r1-codex`) runs for Tasks 2, 3, 4 and 8, whose case and target tables have
more than 8 rows.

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
| 2 | cut 1: the plain command builds the page | B | Task 1 and `agenda-lows-1229` | `goal-tree.py`, `explainer-serve.py`, `regen-pages.py` |
| 3 | the world, pin W4-2, targets for P1, P2, P3, P5, P6, P10 | J | Tasks 1 and 2 | the instrument, `ci.yml` |
| 4 | targets for P4, P7, P9 | J | Task 3 | the instrument, `ci.yml` |
| 5 | cut 2: the question box on a first page | C | Task 3 | `goal-tree.py` |
| 6 | cut 3: the `needs-you` row is listed | D | Task 3 | `backlog_vocab.py`; `backlog_status.py` (three cases and one entry, no rule) |
| 7 | cut 4: the page names only what exists | E | Task 3 | `goal-tree.py` |
| 8 | cut 5: the branch is read from the remote | F | Task 4 | `session-state.py`, `goal-tree.py`, `regen-pages.py` |
| 9 | cut 6: the threads template | G | Task 4 | `goal-tree.py`, the map |
| 10 | cut 7: the command file | H | Task 4 | none (a text file, the map) |
| 11 | cut 8: no line about a run the project lacks | I | Task 3 | `session-state.py` |
| 12 | part K: the conventions page | K | Tasks 4, 8, 9, 10 and 11 | none (a text file, the map) |
| 13 | the clone, P8, the required list complete | J | Tasks 5 to 12 | the instrument, `ci.yml` |
| 14 | the acceptance record, the spend log's sum, the ticks | J | Task 13 | none (text files) |

**Against branch `agenda-lows-1229`** (backlog #1044 and backlog #1109; in review, not merged, so its lines are not
quoted here as settled). Its diff against `origin/master` edits, in `scripts/goal-tree.py`: the module docstring,
`landed_report`, three new functions after `snap_agenda`, `agenda_note`, `agenda_heading`, `_agenda_body_lines`,
`_agenda_current_html`, the `--record-agenda` line of `main`'s argument parser, the block of `main` that resolves
the log, and about 100 lines of the suite. It also moves `goal-tree`'s count line (1156 to 1171), `goal-tree.json`
and `sweep-growth.jsonl`.

| Task | The same function or line as that branch |
|---|---|
| 2 | `main`: the `--out` argument is the line above `--record-agenda`, and the refusal of backlog #610 sits in the block the branch edits |
| 8 | `landed_report`: the branch edits it, and cut 5 puts the lookup of `--landed` there |
| 7 | none by name: cut 4 edits `render_page`, the branch edits the agenda functions `render_page` calls; the builder reads both before editing |
| 2, 5, 7, 8, 9 | the count line of `goal-tree` in `expected_mutations.py`, `goal-tree.json`, the growth log, and the suite's own count |

So no task that edits `goal-tree.py` starts before that branch has merged. Task 1 can.

**What can be built at the same time.** No two tasks share NO file: every task that adds entries writes the pin file and
the growth log, and every task from 3 to 13 writes the instrument's required list. What the table states is which share
no SCRIPT; the shared places below have a merge rule.

- Task 2 follows Task 1: Task 1 writes `WAVE4_BASE`, a commit of `master` that holds no cut, so no cut merges
  before it.
- Tasks 3 and 4 follow one another: both write the instrument's targets.
- After Task 3: one of the goal-tree cuts (Task 5 or 7), Task 6 and Task 11 share no script with each other.
- After Task 4: one of the goal-tree cuts (Task 5, 7 or 9) beside Task 6, Task 10 and Task 11. Tasks 9 and 10
  each add a file to component `goal-tree` in the map, as Task 12 does later: 9 and 10 can be built side by side,
  and merge one after another.
- Task 8 edits `goal-tree.py` and `session-state.py`, so it is built beside neither a goal-tree cut nor Task 11.
  It also edits `regen-pages.py`, which only Task 2 edits before it, and Task 2 has merged by then.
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
| `scripts/check-explain-waves.py`, `scripts/mutations/check-explain-waves.json` | 1, 3, 4, 13; a Register step in 5 to 12 |
| `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json` | 2, 5, 7, 8, 9 |
| `scripts/explainer-serve.py`, `scripts/mutations/explainer-serve.json` | 2 |
| `scripts/regen-pages.py`, `scripts/mutations/regen-pages.json` | 2, 8 |
| `scripts/backlog_vocab.py`, `scripts/backlog_status.py` and their lists | 6 |
| `scripts/session-state.py`, `scripts/mutations/session-state.json` | 8, 11 |
| `scripts/goal-threads-template.md` (new) | 9 |
| `.claude/commands/goal-tree.md` | 10 |
| `scripts/goal-tree-conventions.md` (new) | 12 |
| `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`, `docs/marketplace/spend-log.md` | every task that adds entries; the spend log, every task |
| `docs/marketplace/wave-4-acceptance.md` (new), the acceptance record, beside wave 3's | 14 |

## Prices, stated before any work

**Two numbers.** The spec argues **15.0 hours** and prices them at **25 to 32 hours** (× 1.67 to × 2.11, the
measured ratios of `docs/marketplace/spend-log.md` that spec §2 cites). Those are the spec's figures and they stand
in the spec. Two review rounds found work the spec's argument did not hold, and this plan argues it: 3.15 hours
in round 1 and 1.05 in round 2. The architecture review moved hours between tasks and left the sum as it was. That is
**4.20 hours more, 19.20 hours in all, priced at 32 to 41 hours** by the same ratios. Both pairs are written in
Task 14's record. That the plan's hours pass the spec's is point 6 of *Points that would change the spec, and points
reported*. Each task's argued hours are the spec's hours for its part, plus its share of part L's 1.5 hours, which the
spec prices as one line and this plan spends inside each task that adds entries, plus what the reviews added.

| Task | Spec part, argued h | Share of part L, h | Added by round 1, h | Added by round 2, h | Architecture review, h | Argued h | Priced h (× 1.67 to × 2.11) | New entries (estimate) | Sweep seconds |
|---|---|---|---|---|---|---|---|---|---|
| 1 | A 0.75 | 0.10 | 0.05 | 0 | 0 | 0.90 | 1.5 to 1.9 | instrument 1 | 27 |
| 2 | cut 1, 2.0 | 0.40 | 0.25 | 0 | 0 | 2.65 | 4.4 to 5.6 | goal-tree 6, explainer-serve 1, regen-pages 1 | 172 |
| 3 | J 1.25 | 0.10 | 0.10 | 0 | +0.15 | 1.60 | 2.7 to 3.4 | instrument 6 | 162 |
| 4 | J 1.0 | 0.10 | 0.15 | 0.10 | 0 | 1.35 | 2.3 to 2.8 | instrument 5 | 135 |
| 5 | cut 2, 0.5 | 0.10 | 0 | 0 | 0 | 0.60 | 1.0 to 1.3 | goal-tree 2 | 26 |
| 6 | cut 3, 1.0 | 0.15 | 0.10 | 0.15 | 0 | 1.40 | 2.3 to 3.0 | backlog_vocab 1, backlog_status 1, and 1 entry inverted | 18 |
| 7 | cut 4, 1.0 | 0.10 | 0.10 | 0 | 0 | 1.20 | 2.0 to 2.5 | goal-tree 5 | 65 |
| 8 | cut 5, 2.0 | 0.20 | 2.00 | 0.40 | +0.60 | 5.20 | 8.7 to 11.0 | goal-tree 14, session-state 6, regen-pages 1 | 284 |
| 9 | cut 6, 1.0 | 0.10 | 0 | 0 | 0 | 1.10 | 1.8 to 2.3 | goal-tree 2 | 26 |
| 10 | cut 7, 0.5 | 0 | 0 | 0 | 0 | 0.50 | 0.8 to 1.1 | none | 0 |
| 11 | cut 8, 0.5 | 0.10 | 0 | 0 | 0 | 0.60 | 1.0 to 1.3 | session-state 2 | 31 |
| 12 | K 0.5 | 0 | 0 | 0 | 0 | 0.50 | 0.8 to 1.1 | none | 0 |
| 13 | J 1.0 | 0.05 | 0.25 | 0.25 | -0.10 | 1.45 | 2.4 to 3.1 | instrument 3 | 81 |
| 14 | J 0.5 | 0 | 0.15 | 0.15 | -0.65 | 0.15 | 0.3 to 0.3 | none | 0 |
| | **A 0.75, cuts 8.5, J 3.75, K 0.5** | **1.5** | **3.15** | **1.05** | **0** | **19.20** | **32 to 41** | **57** | **1,027** |

Where the numbers come from: the argued hours are spec §2's, split by this plan where a part became more than one
task (part J into 1.25, 1.0, 1.0 and 0.5; INFERRED, the spec gives one figure). The entries are estimates of this
plan, one for each rule a task adds: goal-tree 29, the instrument 15, session-state 8, regen-pages 2,
explainer-serve 1, backlog_vocab 1, backlog_status 1. The seconds are entries × the price of
`scripts/sweep-costs.json`, rounded in each row; 1,027 is the sum of the rows. Task 8's row holds the 7 entries and 95 s its correction of
2026-12-30 added; its hours are not argued again for the nine cases that correction added (NOT PRICED).

**What round 1 added, task by task** (INFERRED: argued, not measured).

| Task | Hours | For what |
|---|---|---|
| 1 | 0.05 | `WAVE4_BASE` as a literal, and two more negative inputs of the subset case |
| 2 | 0.25 | a prefixed case in each of `explainer-serve.py` and `regen-pages.py`; one entry re-bound; four cases of the guard's exceptions; two more entries in `goal-tree.json` |
| 3 | 0.10 | `w4-subset-holds` compares whole sets and three owners, with a case for each part; `WAVE4_PAGE_BASE` |
| 4 | 0.15 | the page's time in the verdict of "new" and "earlier", "absent stays absent" in "none", and their cases |
| 6 | 0.10 | one entry inverted, the docstring and the comment, three boundary cases |
| 7 | 0.10 | the case of a page root that is a link to the tree's own pages |
| 8 | 2.00 | 1.0 for the suite's fakes and fixtures, which must answer a question they are not asked today (about 20 places when this was argued; the search of the task's correction finds 39 distinct stand-ins, NOT PRICED again); 0.5 for five constants that become functions and their call sites, and four places in `session-state.py`; 0.25 for `clone_tree` in `regen-pages.py` with its case, entry and list; 0.25 for how a failed lookup travels, the case of no remote and the case of a record that names a gone branch |
| 13 | 0.25 | the clone built from a bare repository at the commit under test, the link of its page root, and two more cases |
| 14 | 0.15 | CI's runs written in the record |

**What round 2 added, task by task** (INFERRED: argued, not measured).

| Task | Hours | For what |
|---|---|---|
| 4 | 0.10 | the follower returns its start and each command with its exit code; the rule reads them; one negative case |
| 6 | 0.15 | one entry in the list of `backlog_status.py`, its case, and the entry shown by hand (one suite run of 21 s for each try) |
| 8 | 0.40 | three more entry points for the lookup (`landed_report`, a print with no build, `thread_handoff`), the time bound each hands in, the words of four more messages, and six cases |
| 13 | 0.25 | the rule of `w4-mutations-grew` for the scripts and the base of wave 4, and three negative cases |
| 14 | 0.15 | a pull request of its own: its checks, review and merge |

**What the architecture review moved** (INFERRED: argued, not measured).

| Task | Hours | For what |
|---|---|---|
| 3 | +0.15 | the value of `WAVES[4]` with its suite case |
| 8 | +0.60 | the snapshot's key and its three readers, `branch_literals` with its kept list, the failed lookup beside a working fetch |
| 13 | -0.10 | wave 4 has its own small rule; wave 3's is not edited |
| 14 | -0.65 | no program reads the record: its rule, two cases and one entry are not built |

**Where the price is weakest.** Spec §2 says part J's 3.75 hours were argued when P4 named two refusals and were
not argued again when P4 grew to a table run twice. Task 4 carries that: 26 runs of the plain command, each with
its page read before and after. It is likely to pass its price, and it says so here before any work.
Cut 5 (Task 8) is the widest edit and the weakest figure: `master` is on 89 lines of `goal-tree.py` above its suite
and 37 of them hold `origin/master` [F19]. The spec argued 2.0 hours for it before the suite was read. With the
shared lookup applied in a scratch copy and nothing else changed, the suite fell from 1127 cases to 403 passing of
407 run (review round 1, finding CL-4 of the Claude half; not run again for this fold). So a large part of
Task 8 is the suite's fakes, not the rule. 5.20 hours is still an argument: if the fakes take more than
the hour given to them, the task says so in the spend log and does not cut a case to fit.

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
  of pin W4-1; the constant `WAVE4_SUBSET = "explain-wave-4"` in the instrument; the constant `WAVE4_BASE`, a full
  commit id written as a literal: the commit of `master` this task's branch last merged in. No cut has merged at
  that commit, because Task 2 waits for this task. Task 13 reads it and no task writes it again.

The three files spec part A names (the command file, the threads template, the conventions page) join the map in
the task that makes each one shippable (Tasks 10, 9 and 12), because two of them do not exist yet and the third
names scripts outside the subset until cut 7. P1 (a) is complete when the last of the three has merged; Task 3's
target `w4-subset-holds` is required from Task 12 on.

| Case (in the instrument's suite) | Input | Expected | Fails for one reason |
|---|---|---|---|
| `explain wave 4 P1: the closure step is pinned` | `ci.yml` as written; then with the step's `run:` line removed | `pin_red` is empty; then names the command of W4-1 | the step is absent or its command differs by one token |
| `explain wave 4 P1: the subset holds wave 3 and the ten` | the map; then three copies: `goal-tree` dropped from the subset, `suite-stop` dropped, wave 3's `page-chrome` dropped | 24 ids, equal to wave 3's 14 and the ten; then each copy's case names the id it lacks | a component of [F1] or of wave 3 is not in the subset |

- [ ] Write both cases; run the instrument's suite; both fail (no subset, no step).
- [ ] Add the subset to `components.json`: wave 3's 14 ids in their order, then the ten in alphabetical order.
- [ ] Run `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-4`; expected `0 gaps`, exit 0 (measured on a scratch map for this plan).
- [ ] Add the step to job `verify-2` of `ci.yml`, after the step named `shipping subset explain-wave-3 is closed (W3-1)`.
- [ ] Write `WAVE4_BASE`: `git rev-parse origin/master` after the last merge of `master` into this branch, as a
  literal. Show that no list at that commit holds an entry whose `expect` begins `explain wave 4 cut`.
- [ ] Add one mutation entry (the pin case's comparison) and the places of *What every new mutation entry updates*.
- [ ] Footer. **Register:** nothing yet; wave 4 has no required list until Task 3.
- [ ] Commit: `Explain wave 4: the subset of 24 components is closed, and CI checks it (backlog #1115)`.

**FAILS IF** the closure command exits other than 0 or prints other than `0 gaps`; or `ci.yml` lacks the step; or
the subset lacks one of the 24.

### Task 2: Cut 1, the plain command builds the page into the page root

**Files:** `scripts/goal-tree.py`; `scripts/explainer-serve.py`; `scripts/regen-pages.py`; their three lists under
`scripts/mutations/`; `scripts/mutations/expected_mutations.py`; `scripts/sweep-growth.jsonl`; `.gitignore` (one line,
`docs/explainers/goal-tree.fragment.html`, beside the page's own line: the features and backlog fragments have theirs).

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
| `explain wave 4 cut 1: --print-out is used alone` | `--print-out` beside `--snapshot`, `--page`, `--record-agenda <file>` and `--out <file>`, in turn | exit 2, a line that says it is used alone; no page, no log line, no agenda | n/a | the flag is asked after a mode that writes |
| `explain wave 4 cut 1: a refused run records nothing` | the runner fixture; `--record-agenda <file> --snapshot --page` | exit 2, today's refusal; neither the log nor the agenda log is written | holds today | the guard is asked after the agenda is recorded |
| `explain wave 4 cut 1: --out alone still builds live` | no runner, then a runner; `--out <a preview>` and no other flag | exit 0; one snapshot is logged and the preview is written, both times | holds today | the plain command is told by "no argument was given" |
| `explain wave 4 cut 1: the project's own page root is made on the first build` | no runner; the working directory is the project, `EXPLAINER_SERVE_ROOT` its `docs/explainers`, which does not exist; then a root elsewhere that does not exist | the first exits 0 and both `goal-tree.html` and `goal-tree.fragment.html` are there; the second is refused in the words of `served_root` and the folder is not made | n/a | the folder is never made (`_replace_into` makes none), or any missing folder is made |
| `explain wave 4 cut 1: the home is the features page's rule` | `EXPLAINER_SERVE_ROOT` unset, then set | equal to `gen-features-page.py --print-out` with the file name replaced, in both | same | a second rule for the page root |
| `explain wave 4 cut 1: the plain build names no absent script` | the first case's output | no `scripts/<name>` that the fixture lacks | n/a | a message names the runner |
| `explain wave 4 cut 1: the runner's own run is let through` | the runner fixture, with `REGEN_MAIN_CHECKOUT` set as `regen-pages.py` sets it | exit 0; the page is written to `default_out()` | holds today | the exemption of the runner is dropped |
| `explain wave 4 cut 1: an explicit --out that is the served path is still refused` | the runner fixture; `--page --out` given the path `--print-out` prints | exit 2, today's refusal | holds today where the page root is the home folder, as here; today's guard compares with the home folder | the guard asks whether `--out` was given, not where it points |
| `explain wave 4 cut 1: a malformed registration is refused in words` | `explainer-pages.json` holds text that is not JSON; then JSON of the wrong shape; then is empty; then is a folder; then is a dangling link | exit 2 each time; the message names the file; no traceback; no page, no log line | n/a | `BadRegistration` is not caught, or is read as "no runner" |
| `explain wave 4 cut 1: only the guarded run reads the registration` | the malformed registration; `--snapshot --page --out <a preview>`; then the plain command with `REGEN_MAIN_CHECKOUT` set | exit 0 both times, and each page is written | holds today | the registration is read before the path and the exemption are asked |
| `explain wave 4 cut 1: a mode that writes no page asks for no page root` | `EXPLAINER_SERVE_ROOT` names a file, not a directory, and the registration is malformed; `--snapshot --print`, `--agenda`, `--landed`, `--since-query`, `--owed-idle`, `--record-agenda`, `--tick-agenda`; then `--page` | each of the first seven gives the exit code and the output it gives with a good root and no registration; `--page` is refused in the words of `served_root` and writes nothing | same | the page root is read for every mode, or when the script is loaded |
| `explain wave 4 cut 1: a worktree refuses as its main checkout does` | the runner fixture committed, and a `git worktree add` of it | the plain command exits 2 with the refusal in both | holds today | the rule reads a file that is not tracked, or asks a running server |
| `explain wave 4 cut 1: the server reads the goal tree page from the page root` (suite of `explainer-serve.py`) | the suite's served-root fixture, a `goal-tree.html` in the page root and another in the home folder; then a failed rebuild | `generated_page("goal-tree")` is the page root's file; `/goal-tree` answers its bytes; the failure marker lies beside it, `/_stale` answers `failed`, and none lies in the home folder | the file differs from today's only where the page root is not the home folder | `goal-tree` is absent from `SERVED_ROOT_PAGES`. (The `/goal-tree` part alone cannot show it: `resolve_page` reads the page root today) |
| `explain wave 4 cut 1: the runner writes the goal tree page where the server reads it` (suite of `regen-pages.py`) | the suite's served-root case, with `goal-tree` in the list | the runner asks `--print-out` and writes there | our page moves under the page root | the runner writes `goal-tree` to the home folder |

**What the guard keeps.** Three things hold after the cut as they hold today, and each has a case above.
The runner is let through: `regen-pages.py` sets `REGEN_MAIN_CHECKOUT`, and with it set the page is written even
where a runner is registered. The guard reads the path, not the flag: `--page --out <the served path>` is refused
where a runner is registered. A registration file that cannot be read as one makes `register_pages` raise
`BadRegistration`; `runner_registered()` lets that reach `main`, which exits 2 with words. It is never read as
"no runner". `register_pages` reads the checkout's own `scripts/explainer-pages.json`, a tracked file; it does not
ask a running server, so a worktree and the runner's private clone answer as the main checkout does.
`default_out()` is called only by a mode that writes or prints the page (`--page`, the plain command,
`--print-out`): `served_root` exits for a root that is not a directory, and `--snapshot` or `--print` alone must
not meet that. In an explicit `--page --out`, the guard needs that path to compare with, so a page root that is no
directory is refused there too.

**The order in `main`,** which the rows above fix: `--print-out` is judged where `--agenda` is, before any mode is
dispatched; then the modes that return early; then the guard, which asks in this order whether a page is to be
written, whether `REGEN_MAIN_CHECKOUT` is set, whether the path is the served one after resolving both (another
spelling and a link are refused, as the two cases of backlog #610 r1 hold), and only then whether a runner is
registered. Nothing is logged or recorded before it. The project's own missing page root is made only when the page
is ready to be written, as `gen-features-page.py` does it.

**No old copy to retire** (behaviours review, CX-9): here `~/explainers` is a link to `docs/explainers`, so the page
stays the same file, and no other project has a goal tree page yet.

- [ ] Merge `master` in after `agenda-lows-1229` has merged; read its change to `main` first.
- [ ] Write the cases; run `python3 scripts/goal-tree.py --self-test`; the new cases fail, the 1127 (plus that branch's) pass.
- [ ] Make the edit in `goal-tree.py`; every reader of `DEFAULT_OUT` (search the symbol; do not trust a count) calls `default_out()`.
- [ ] Add `goal-tree` to `SERVED_ROOT_PAGES`; update `_home_lit` and the case that pins the set in both suites.
- [ ] Re-bind the entry `explain wave 3 cut J: the server looks for the features page in the home folder again` of
  `scripts/mutations/explainer-serve.json`: its anchor is the line of `SERVED_ROOT_PAGES`, which this task edits.
  Run `python3 scripts/check-plan-code.py --anchors .`, and show the entry red by hand.
- [ ] Re-bind the four entries of backlog #610 in `scripts/mutations/goal-tree.json`, whose anchors hold `DEFAULT_OUT` or
  the guard's condition: `a direct run writes the served page again (the guard is gone)`, `the guard ignores the clone
  marker, so regen-pages' own build is refused`, `the guard refuses an explicit --out preview too`, and (r1) `the guard
  compares the path's spelling, not its destination`. Their cases replace the module constant `DEFAULT_OUT` today: give
  that fixture a registered runner and a page root of its own, keep the case names, and show each entry red by hand. Read
  too the three `explain-w2-t11` entries on the served root (two in `explainer-serve.json`, one in `regen-pages.json`):
  a case that uses `goal-tree` as the page that is NOT under the page root needs another page.
- [ ] Run the three suites; quote the counts. Run `python3 scripts/check-vocabulary-collisions.py` and `python3 scripts/check-docs.py`.
- [ ] Search `docs/`, `.claude/commands/` and `scripts/` for the old home (`explainers/goal-tree.html` under the home folder) and correct each sentence that states it.
- [ ] Entries (estimate 8, 1, 1 since the behaviours review; *Prices* counts 6). In `goal-tree.json`: `--print-out` used alone; the page root made on the first build;
  the refusal's condition; the runner's exemption; the guard
  on the path; the malformed registration; `--print-out` writing nothing; the page root read only by a mode that
  needs it. In `explainer-serve.json` and `regen-pages.json`: one each, whose `expect` is that suite's case above.
  Then the places of the mutation table and `sweep-costs.py --fit`.
- [ ] Footer. **Register:** nothing; Task 3 follows.
- [ ] Commit: `Goal tree: the plain command builds the page where no runner is registered (backlog #1115, cut 1)`.

**FAILS IF** in a project with no runner the plain command exits other than 0 or writes under the home folder; or
here the plain command stops refusing; or the runner's own run is refused; or a malformed registration ends in a
traceback or in a page; or `--print-out` writes a file; or `explainer-serve.py` or `regen-pages.py` has no case
that begins `explain wave 4 cut 1:`; or either suite fails.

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
  `WAVES[4]`; `WAVE4_PAGE_BASE`, a full commit id written as a literal, read only by `w4-backlog-page-unchanged`;
  the CI step of pin W4-2.
- `WAVES[4]` is `Wave(WAVE4_SUBSET, tuple(WAVE4_TARGETS), functools.partial(wave_tree, 4), no_acceptance_run)`.
  `no_acceptance_run(world_dir, port, judged)` raises `NotRun("wave 4 has no acceptance run: every target runs in
  CI under pin W4-2, and the record is docs/marketplace/wave-4-acceptance.md")`. `accept_main` prints that as
  `CANNOT RUN`, exit 2 (READ: its one outer seam). One suite case holds the exit code and the record's path.

Each target is added with its rule and a suite case over a hand-built observation, in two forms: one that is MET
and one that is NOT MET for the reason in the table. A target that is red today is in `W4_NOT_YET_REQUIRED` with
the task that turns it.

| Target | Done item | Observes, in the world | NOT MET when | Required from |
|---|---|---|---|---|
| `w4-closure` | P1 (b) | the closure command's exit code and last line | not 0, or no `0 gaps` | Task 3 |
| `w4-subset-holds` | P1 (a) | the subset's ids as a set; wave 3's 14 ids and the ten of [F1], each a literal in the instrument; the owners of the command file, the template and the conventions page | the set is not equal to the 14 and the ten (the id that is absent or extra is named); or one of the three files is in no component of the subset | Task 12 |
| `w4-plain-builds` | P2 (a), (b), (c) | the plain command's exit code; modification times under the page root and the scratch home; script names in the output | exit not 0; the page the run names is not the one under the page root; the page not newer; the page without a node id; a file under home newer; an absent script named | Task 3 |
| `w4-print-out` | P2 (e) | `--print-out`'s exit code, its line, the newest modification time | exit not 0; another path; a file newer than the start | Task 3 |
| `w4-here-refuses` | P2 (d) | in this repository's tree with a scratch home: the plain command | exit not 2; `python3 scripts/regen-pages.py --page goal-tree` not between backticks; the refusal does not name this tree | Task 3 |
| `w4-page-nodes-threads` | P3 (a), (b) | the page built after the backlog and features pages | a node id absent; the thread under another goal or under none | Task 3 |
| `w4-page-waiting` | P3 (c) | three builds: template row and one ask; neither; each alone | either is not listed; or "nothing waits" is absent with neither | Task 6 |
| `w4-page-words` | P3 (d) | the page text, and the build's exit code | one of the four words is present; exit not 0; the page without a node id | Task 7 |
| `w4-page-links` | P3 (e) | every link of the page, asked of a trial server on the page root; a link that begins with a scheme is listed and not asked | no link to `/features` or `/backlog-table`; an answer that is not 200; a fragment that names no id of the page it leads to, this page included | Task 7 |
| `w4-served` | P5 (a), (c) | `/goal-tree` on the trial server; the page's own "since" request (spec P5 (c): `t=yesterday`) with its header, and the same request without the header | not 200; `id="goal-welcome-screen"` absent; the answer is not JSON; `ok` not true; the request without the header is answered with `ok` true | Task 3 |
| `w4-qbox-first-page` | P5 (b) | the plain command in a world whose page root holds no other page | no `id="qbox"` | Task 5 |
| `w4-features-links` | P6 | the goal tree built first, then the features page, with both exit codes and both pages newer than the start | an exit code not 0; a page not newer; not four links, or one names an id the goal tree page lacks | Task 3 |
| `w4-no-sweep-lines` | P10 (a), (b) | `session-state.py` in the world and in this tree, with both exit codes | an exit code not 0; a run that does not print the report's own first and last lines; a line begins `SWEEP-RED ISSUES` or `FULL SWEEP` in the world; either is absent here | Task 11 |
| `w4-backlog-page-unchanged` | risk "cut 3" of spec §4 | the backlog page built by `WAVE4_PAGE_BASE`'s scripts and by this tree's, over one repository with one history and one working backlog, the two build stamps and the words of each row's age set aside | an exit code not 0; a page absent or without a row; the two differ | Task 3 |

Further suite cases: `explain wave 4 P1: the run step is pinned` (pin W4-2, by `pin_red`); the set
`W4_NOT_YET_REQUIRED` equals the target ids not in `WAVE4_REQUIRED`; a rule given an observation with no exit code
answers NOT MET and names it; `wave4_world` writes nothing outside its own folder (the scratch home's listing
before and after). For `w4-subset-holds`, five hand-built observations that are NOT MET, each for its own reason:
the subset without wave 3's `page-chrome`; without `suite-stop`; and each of the three files owned by no
component of the subset.

**Corrected 2026-12-30, after the review of this list (`explain-w4-task3-behaviours`), before the build:**

- **What the world answers.** The stand-in `gh` answers each command it knows in that command's own shape: `gh repo
  view` an object with `nameWithOwner`, the lists of pull requests and issues an array, the artifact request an
  object. Any other call is written to its log and exits 1; a target whose run made such a call is NOT MET and names
  it. After `git clone --bare` the world fetches its origin, so `origin/master` exists. The world's environment is
  the one `build_world` makes from nothing, as `wave3_world`'s is; `git`'s own configuration of the machine is shut
  out as `scripts/fixture_git.py` does it.
- **"Newer"** is never one comparison of the newest time. The builder takes the list of files with their contents'
  digests before and after the run: a file is written when it is new or its digest or its time changed.
- **`w4-backlog-page-unchanged`** reuses the history and the archive step of `fetch_w3_home`, not its set-aside
  rule, which belongs to the features page. The two build stamps of `gen-backlog-page.py` are set aside, each
  matched as a whole; a page where a stamp is not found is NOT MET. So are the words of a row's age ("N days ago"),
  which count whole days up to the build and can differ at any hour. The day, the time and the seconds an age is made
  from are compared. A wrong count of days in the words is not seen.
- **Joining `WAVES`.** Five cases print or list the known waves as `1, 2, 3` (`wave 2 Task 5 behaviour 3`,
  `behaviour 4`, `r1 Info`, `r2 Codex M`, and `wave 2 Task 5: WAVES holds wave 1 …`). They become four waves, and
  every entry whose `expect` names a case that is renamed is re-bound. They keep their names where they can.
- **More suite cases.** (1) Each target of the table is given an EMPTY observation of its own kind (an empty page, no
  link, no line, a page that was not rebuilt) and answers NOT MET: one case that loops over every target, so a new
  target cannot leave it out. (2) `w4-subset-holds`: each of the 24 ids taken away in turn, and one unknown id
  added, each naming the difference; this holds the five observations above except the three files with no owner.
  (3) `w4-here-refuses` and `w4-plain-builds`: the right exit code with another reason, NOT MET. (4)
  `w4-backlog-page-unchanged`: two pages that differ in a stamp alone, MET; in one row, NOT MET. (5) The step of
  pin W4-2 is excused by no key: `step_excused`, as the case of pin W3-2 does it.

- [ ] Read `wave3_world`, `w3_child`, `served`, `follow_links` and the fetch of `w3-home-page-unchanged` whole before writing; reuse them, do not copy them.
- [ ] Write the suite cases; they fail. Build the world builder, then the targets, one commit each group.
- [ ] `WAVE4_PAGE_BASE` is the commit of `master` this task's branch last merged in; write it as a literal. It holds
  cut 1 and not cut 3, which is what the comparison needs. It is not `WAVE4_BASE` (Task 1), which holds no cut.
- [ ] Add the step of pin W4-2 to job `verify-2` with the required ids; open a DRAFT pull request when `ci-capacity.py --status` allows; read `T`; set the cap.
- [ ] Entries (estimate 8, 27 s each): one per rule whose inversion a case catches, the set comparison of `w4-subset-holds`
  among them; the places of the mutation table.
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
  runs that command and goes on (spec §1's definition). It returns the time it started and, in the order run,
  each command with its exit code and output; a rule reads nothing else of it. Also the targets below.

| Target | Done item | Observes | NOT MET when | Required from |
|---|---|---|---|---|
| `w4-missing-input-R<n>`, thirteen | P4 (a) to (d) | the row's world made by removing or damaging one input; the plain command run with no snapshot, and again after a build and a second thread; the page's bytes and time before and after each run | the exit code or a word differs; a traceback; an absent script named; "new" with a page that is not newer than the start, without the second thread where one was added, or with "could NOT run"; "none" with changed bytes, or with a page that was absent before and is there after; "earlier" with a page that is not newer than the start, without the first thread, without "could NOT run", or with the second | Task 4, but R1 from Task 9 and R7 from Task 8 |
| `w4-main-page` | P4 (e), the page | a world whose only branch is `main`: the plain command with its exit code, then the page | the exit code absent or not 0; no page newer than the start; the page without the thread; or its text holds the word `master` | Task 8 |
| `w4-main-state-report` | P4 (e), the report | `session-state.py --add` twice, then `--done` for each: a thread that is in the committed threads file and one that is not | exit not 0; `NOT CHECKED` or `master` printed; no "on NO tracked goal" and `main` for the second; a line beginning `⚠` for the first | Task 8 |
| `w4-command-shipped` | P7 (a) | the map and `shipping-sets.json` | the file is in no component of the subset, or not in its package's files | Task 10 |
| `w4-command-text` | P7 (b), (d) | the file's text | a script outside the subset, a port number or a backlog row number, each found by the pattern written below; or one of the four kept things is absent | Task 10 |
| `w4-command-followed` | P7 (c) | `follow_command_file` in the world: its start, each command it ran with its exit code, the page's time | the end is not exit 0; a command exited 2 naming a command, and that command is not the next one run or did not exit 0; a command exited otherwise than 0 or such a 2; the thread's line is not printed; the page is not newer than the follower's own start; the start or an exit code is absent | Task 10 |
| `w4-conventions` | P9 (a) to (d) | the page's owner, its text, its two fenced examples run in the world, then `--snapshot --print` | not in the subset; an input of the table with no line of its own that says what is seen without it; no sentence that names both `docs/asks/` and `.gitkeep`; an example absent; the first exits other than 0; the second is refused; the entry is not shown as declared in the ledger; the thread is not under its goal | Task 12 |

How each part of P4 is made able to fail (coordinator round 4, points CX-3 and CX-4): every run's observation
carries the page's bytes and modification time before and after, the run's start time, the exit code and the
output; "new" and "earlier" compare the page's time with the start, and are NOT MET if either time is absent;
"none" compares bytes, is NOT MET if the before-read was not made, and where no page was there before requires
that none is there after; "earlier" requires a first build whose exit code 0 is in the observation. The earlier
snapshot of P4 (d) is made by a successful plain build, then the second thread appended, then the row's input
removed (spec §5, point 6).

Suite cases: for each of (a) to (d), one hand-built observation that is MET and one NOT MET for that letter's
reason. Then one NOT MET observation for each part of (b), (c) and (d) that the first set leaves out: "new" whose
page holds the right words and is the old page, unchanged; "new" with no page time in the observation; "earlier"
whose page holds the right words and is the old page, unchanged; "earlier" with no start time; "none" with no page
before and a page after. `W4_ROWS` has thirteen rows whose ids are R1 to R13; the follower run over a stand-in file with a block of
two commands, the first exiting 2 with a command in backticks, runs three commands in order and returns the three
with their exit codes; the follower given an exit of 1 ends as a failure. For `w4-command-followed`: a hand-built
observation whose page was written before the follower's start, whose commands hold the refusal and not the
command it named, and whose last command printed the thread's line, is NOT MET. It is what a follower that skips
the rebuild gives after an earlier run left a page.

**Corrected 2026-12-30, after the review of this list (`explain-w4-task4-behaviours`), before the build:**

- **A page the run wrote** has a modification time, read in nanoseconds, that is not before the start AND differs
  from the time read before the run. A page dated in the future by an earlier step therefore does not count. What
  this cannot see, and the docstring says so: a file written by another process during the run.
- **Each row proves its own damage.** `make` returns what it changed, read back from the disk: the input before and
  after. A row whose input is the same after `make` is NOT MET. The first build's page holds the first thread and not
  the second, read before the second is added; otherwise the row is NOT MET, for its "earlier snapshot" is not one.
- **A control for the words.** Each word of the row must be ABSENT from the output of the same world's successful
  build before the damage. A word that an undamaged world prints too shows nothing, and the row is NOT MET.
- **The world holds no `master` of its own** for `w4-main-page` and `w4-main-state-report`: a case reads every text the
  world builder writes for them and finds the word in none. The spec's plain search is then exact there.
- **The follower.** It reads the FIRST fenced block marked `bash`; no such block, or two, ends as a failure that says
  so. A blank line and a line that begins `#` are skipped. A line that holds `;`, `|`, `&`, `$`, `<`, `>`, a backtick or a
  trailing backslash ends as a failure that names the line: the shipped file needs none, so the follower has no shell.
  After an exit 2 it takes the commands between backticks that begin `python3 scripts/`; none, or more than one
  different one, ends as a failure. A named command that this run has already run ends as a failure, so it always ends.
  Today's file (one line with `;`) ends as a failure for that reason until Task 10.
- **The patterns of `w4-command-text`.** A script: every name that ends in `.py` or `.sh`, with or without a folder,
  is one of the subset's files. A port: `127.0.0.1` or `localhost`, a `:` followed by two to five digits, or `port` followed
  by a number. A row: `#` followed by a digit. So the four numbered rules, `PR #N` and `backlog #N` as
  placeholders, and `[mm-dd hh:mm]` pass; a case holds each of them, and one refused text for each pattern that
  is not today's `7391` or `#363`.
- **`w4-conventions`** does not judge whether a sentence is true: a reader of Task 12's review does, sentence by
  sentence against the code. The target holds what a program can: every input has its line, and both examples run.
- **Rows, one by one.** One case loops over the thirteen records: it builds the MET observation from the record
  itself, and then changes one field at a time (the exit code; each word taken away in turn; a traceback; an absent
  script's name; the page's state of each of the two runs; the damage not made; the first page holding the second
  thread), and each change is NOT MET and names the field. A second case compares `W4_ROWS` with the spec's table,
  read from the spec file in this repository, cell by cell; where that file is absent the case says NOT RUN.
- **The five entries** and the case that kills each: the page's time compared with the time before (the future-dated
  page); "none" comparing the bytes (a page changed under "none"); every word and not any word (the loop over the
  records); the named command must be the next one run (the follower that skips the rebuild); the exit code of
  `w4-main-page` (a failed build that left a page).
- **Time.** Job `verify-2` took 17 min 48 s of its 30 minutes on `PR #828`. The builder measures the eleven rows
  locally. If the pull request's `verify-2` takes more than 25 minutes, stop and report: the job's cap is not raised here.

- [ ] Write `W4_ROWS` from the spec's table, cell by cell; a reviewer compares it with the spec, row by row.
- [ ] Write the suite cases; they fail. Build the row runner, then the follower, then the targets.
- [ ] Run each row once by hand in a scratch world, and quote the exit code and the message's first line beside the spec's cell. A cell that differs from the spec today, other than R1's template and R7, is reported, not adjusted.
- [ ] Grow W4-2's list with the rows that hold today (eleven); read `T`; set the cap.
- [ ] Entries (estimate 5), the comparison of the page's time with the start among them; the places of the
  mutation table.
- [ ] Footer. **Register:** the eleven rows.
- [ ] Commit: `Explain wave 4: every missing input is run twice and compared with the spec's table (backlog #1115)`.

**FAILS IF** a row of the spec's table has no target; or a target passes on an observation that lacks its
before-read or a time it compares; or "new" or "earlier" is MET on a page the run did not write; or `W4_ROWS`
differs from the spec's table in a cell; or the follower goes on after an exit that is
neither 0 nor a 2 that names a command; or `w4-command-followed` is MET on a page an earlier run wrote, or without
the named command run to exit 0.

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

**Files:** `scripts/backlog_vocab.py` and its list; `scripts/backlog_status.py` and its list (two cases re-pinned,
one case and one entry new; no rule of the script changes); the pin file; the growth log; the instrument's lists
(Register).

**Interfaces:**
- Consumes: `_initial_pending()`, `RECORD_PATH`, `EVERY_ROW`, `PENDING` and `bound_pending` of
  `scripts/backlog_vocab.py`; `fixture_git.not_run` and `is_source_repository`.
- Produces: `_initial_pending()` returns an empty map when `RECORD_PATH` (`scripts/backlog-status-migration.json`,
  a file of no component) is absent, and what it returns today when the file is present, whatever the file holds.
  The module's docstring and the comment above `RECORD_PATH` say today that an absent record means every row;
  both are rewritten to the new rule.

Why here and not in the caller: read for this plan, `_initial_pending` has one caller (the module's own
`PENDING = _initial_pending()`), and the readers of `PENDING` are `gen-backlog-page.py` (`parse`),
`check-docs.py`, `backlog_status.py` and, through each row's `pending`, `needs_owner` of `goal-tree.py`. Fixed
here, the backlog page and the goal tree of a new project agree about the row. Fixed in `needs_owner` only, the
goal tree lists the row while the backlog page shows it as undecided. Measured: three cases change (below), seven
suites do not. **This also changes a new project's backlog page** (each row shows its own status, no longer the
`undecided` chip). The edit at the root is this plan's own choice, made for that agreement; it is reported as
point 1 of *Points*.

| Case | Input | Expected | Here | Fails for one reason |
|---|---|---|---|---|
| `explain wave 4 cut 3: no record file, no row is pending` | the module loaded beside no record file | `PENDING` is empty | n/a | the absent file still means every row |
| `explain wave 4 cut 3: a record file decides as before` | a record file naming two rows, then one naming three | exactly those rows, both times | same | the present-file path changed |
| `explain wave 4 cut 3: a record with nothing pending, and an empty file, are as today` | a record file that is valid and whose `pending` is empty; then a file of no bytes | an empty map; then `json.JSONDecodeError`, as today | same | the new branch reaches a present file |
| `explain wave 4 cut 3: our own record file is present` | this repository | the file exists, is read without error, and its `decided` holds at least one row (today `pending` holds 0 rows and `decided` 92); NOT RUN outside the source repository | holds | our file was moved or emptied. Our page would not change today, since nothing is pending; the record of what was decided would be gone with no check red |
| `explain wave 4 cut 3: beside no record nothing is pending, and the classifier still reads every row` (suite of `backlog_status.py`) | a child process beside a copy of every `scripts/*.py` and no record file; it prints `PENDING`, then `classify_rows` of a row whose status is the older form `BUILT in PR 3` | `[]`, then `[(7, False)]` | n/a | the classifier of the migration reads the pending set of the project, which is empty in a new one, and no longer every row |
| re-pinned: `the record is found from the script, not the current directory` (both suites) | as today | the absent-file half expects the empty map | — | — |
| re-pinned: `the vocabulary's own suite passes beside only fixture_git.py` | as today | passes | — | — |

- [ ] Run the five baseline suites first and quote them (`backlog_vocab.py` 7, `backlog_status.py` 106, `check-features.py` 157, `goal-tree.py`, `gen-backlog-page.py` 354).
- [ ] Read wave 2's after-side cases in the instrument, which bind `backlog_vocab.bound_pending(backlog_vocab.EVERY_ROW)` themselves; run the instrument's suite after the edit. If a wave 2 or wave 3 case changes, stop and report.
- [ ] Write the cases; make the edit; run the nine suites named in *Measured for this plan*; quote each.
- [ ] Invert the entry `backlog #471: with no record PENDING is {} instead of EVERY_ROW` of
  `scripts/mutations/backlog_vocab.json`: after the cut `{}` is the code, so the entry's edit puts `EVERY_ROW` back
  and its `expect` names `explain wave 4 cut 3: no record file, no row is pending`. It keeps its place.
- [ ] Entries in `backlog_vocab.json` (estimate 1 new: a present record's `pending` is ignored, caught by `explain
  wave 4 cut 3: a record file decides as before`); the list goes from 8 to 9.
- [ ] Then, with both entries written, `python3 scripts/check-plan-code.py --mutate . --only scripts/backlog_vocab.py`
  (short); quote its last line. A list that is not all red is a stop, not a note.
- [ ] One entry in `scripts/mutations/backlog_status.json`, as spec P8 (d) asks of every script a cut edits: in
  `classify_rows`, the two lines `with bound_pending(EVERY_ROW):` and `rows = _parsed(text, unread)`, given together
  as the anchor (the first line alone matches twice in `scripts/backlog_status.py`, the two together once), become
  `with bound_pending(_V.PENDING):` and the same second line; its `expect` names the
  new case of that suite. The list goes from 119 to 120 and the suite from 106 to 107 cases. That list is not
  short, so the entry is shown by hand: the edit in a scratch copy, the suite run, the `[FAIL]` line of the case.
  Measured for this plan: 31 of 107 fail under it, the named case among them. Then the places of the mutation
  table for both lists.
- [ ] Footer. **Register:** `w4-page-waiting` moves to `WAVE4_REQUIRED`; `w4-backlog-page-unchanged` stays MET.
- [ ] Commit: `Backlog words: a project with no migration record reads each row's own status (backlog #1115, cut 3)`.

**FAILS IF** in the world the template's `needs-you` row is not listed as waiting on the owner; or our own backlog
page differs from the page `WAVE4_PAGE_BASE` builds; or a suite other than the two named changes; or a present
record file, empty or not, is read otherwise than today.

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
| `explain wave 4 cut 4: a page root that is a link keeps its links` | a page root that is a symbolic link to a tree's `docs/explainers`, which holds `work-lines-archive.html` | the archive link and `backlog #389` are on the page | n/a here; it is the page root of Task 13's clone | `page_exists` looks in another folder than the server reads, or refuses a link |
| `explain wave 4 cut 4: our page is the same` | a fixture with a runner and both pages, rendered by the code before and after | equal bytes | equal | an edit reached a line it should not |

- [ ] Locate every emitter by symbol (`WORK_LINES_ARCHIVE`, the refresh line, `/goals`) and list them in the pull request; the four `/goals` links were counted on the page, and their emitters were NOT READ for this plan.
- [ ] Write the cases; make the edit; run the suite; quote the count.
- [ ] Entries (estimate 5); the places of the mutation table.
- [ ] Footer. **Register:** `w4-page-words` and `w4-page-links`.
- [ ] Commit: `Goal tree: the page names the runner and links a page only where the project has them (backlog #1115, cut 4)`.

**FAILS IF** the world's page holds one of `regen-pages`, `work-lines-archive`, `backlog #389`, `7391`; or a link
on it answers other than 200; or our own page loses a line.

### Task 8: Cut 5, the branch is read from the remote

**Files:** `scripts/session-state.py`, `scripts/goal-tree.py`, `scripts/regen-pages.py` and their three lists; the
pin file (today `regen-pages` 93, at 11.7 s an entry); the growth log; the instrument's lists (Register).

**Corrected before the build** (2026-12-30) from `docs/reviews/codex/explain-w4-task8-behaviours-r1-codex.md`, each
finding checked against the code at `cfb5ea06b`; its marks CX-1 to CX-13 stand beside what they changed. Nothing is
built. The three points of backlog #1125 on this task are CX-3, CX-5 and CX-4.

**Interfaces:**
- Consumes: `collect` of `goal-tree.py` (`git fetch --quiet origin` with two refspecs), which never raises and
  writes a failed fetch as `errors["merged"]`; `thread_handoff(entry, main, run, gt)` of `session-state.py`, which
  reads `origin/master:<threads file>` and prints `thread NOT CHECKED` and `on NO tracked goal on origin/master`;
  the injected `run` both scripts already take for git; `clone_tree` of `regen-pages.py`, which builds the
  runner's private clone and writes `refs/remotes/origin/master` there.
- Produces: `default_branch(run, cwd, timeout, clock=time.monotonic) -> str` in `session-state.py`, the one rule: the
  local record (`git symbolic-ref -q refs/remotes/origin/HEAD`), else the remote's own answer (`git ls-remote
  --symref origin HEAD`), else it raises `NoDefaultBranch`, whose message names `git remote set-head origin -a`. It
  never returns a guess. With a record the remote is not asked.
  - **What counts as an answer (CX-8).** The record is an answer only when it begins `refs/remotes/origin/` and
    names something after it; any other record is no record, and the remote is asked. The remote's answer is the
    line `ref: refs/heads/<name>`, a tab, `HEAD`; the name is taken whole, with its slashes and its letters outside
    ASCII. A remote whose `HEAD` is a commit prints no such line and an empty remote prints nothing, both with exit
    0 (*Measured for this plan*): each is no answer.
  - **One deadline (CX-7).** `timeout` bounds the whole lookup. The second call gets what the clock says is left;
    with nothing left it is not made and the rule raises. Today's `_run` bounds each call apart and drains a killed
    call for `DRAIN` more, so two calls at 10 s could take over 20 s (READ: `_run`); under one deadline the worst
    case is `timeout` + `DRAIN`.
- Produces, in `goal-tree.py`: **one value and its reason.** `src["branch"]` is the name `default_branch` gave, or
  `None` when the lookup failed; `src["branch_why"]` is then the lookup's sentence with the repair, and `None`
  otherwise. Three entry points ask for it, each once: `collect` (a build), `landed_report` (`--landed`,
  bound 10 s), and `main` for a print with no build (bound 10 s). No function below them asks git for it. Every git
  argument and every word that says `master` today is built from that value by the function that holds it today: a
  function that has `src` reads it there; `behind_master`, `behind_ff`, `ask_copies`, `read_merged_log` and
  `merged_log_reach` take it as a parameter; `behind_line` with no `src` takes the name from `main`. Six constants
  become functions of the branch: `fetch_refspec`, `merged_log_args`, `behind_count`, `behind_ancestor`,
  `ask_skip_refs` and `not_on_branch` (today `NOT_ON_MASTER`), which `_pr_state` writes with and `_blocker` and
  `eval_done_when` read. A word built from `None` is `origin's default branch`. A failed lookup in a print with no
  build puts the repair in the line of `behind_line` and changes no exit code.
- Produces: **the snapshot's key, three states on two shapes (CX-2).** `derive` writes `"branch"` as the name when
  it is known and is not `master`, as `null` when it is not known, and not at all when it is `master`. One function
  reads it and holds the word once: a name, not known, or, with no key, `master`. No key means `master` as a fact,
  not as a default: a snapshot of before this cut was logged only after the fetch of `refs/heads/master` had worked
  (READ: `collect`; `append_if_changed` refuses a snapshot that carries `cannot`). A `null` is never logged, for the
  same reason; it lives in the snapshot `main` derives and hands to `render_page` as `live`, which is the one the
  review found (READ: `main`, `render_page`). On the page every word about the live snapshot is built from the live
  snapshot's branch, and the label of the logged head from the logged snapshot's. So the page of a failed lookup says
  `origin's default branch`, and `master` stands on it only where the logged snapshot was of `master`. In this
  repository no snapshot gets the key, so the log and the fingerprint are today's (READ: `fingerprint` reads every key
  but `at` and `head`; NOT RUN).
- Produces: **a change of branch is not a merge (CX-1).** `_since_merge` walks back only through snapshots of the
  newest one's branch. Where the snapshot before is of another branch it refuses, in words that name both branches,
  whether the two heads differ or not; it reports a move only between two snapshots of one branch. `changes` gives
  one line, `default branch: <old> → <new>`, when the two differ, and `story` shows it as a line of its own.
- Produces: **`story` (CX-3).** It holds only change lines. Of a line that begins `declared on `, the words before
  its first `: ` are the heading, where today it cuts by a length (READ: `changes` writes the branch there, and git
  allows no colon in a branch name). The thread is the rest up to ` (was in the ledger`, the cut it makes today.
- Produces: **the list of readers is the output of a command, not a table here.** `branch_literals(path)` in
  `session-state.py` walks the syntax tree and gives each text literal, outside docstrings and outside the suite,
  that matches `\bmaster\b`. A top-level name is the suite's when it begins `self_test` or `_self_test`, or when, in
  its own file, only names of the suite use it and no other `*.py` file of the same folder holds it after a dot
  **(CX-5)**. The other files are read as text, not parsed: 0.74 s for the 137 of `scripts/`, where parsing them took
  about 30 s. So `_mark_worlds` and `_plan_landed_cases` are the suite's; `main` is not, though in
  `session-state.py` it stands below the suite; `waits_on_owner` is not, since `goal-tree.py` calls it; and
  `_t8_fake_world` is not, since the suite of `regen-pages.py` runs it. At `cfb5ea06b` it gives 30 for `goal-tree.py`
  and 9 for `session-state.py` (a prototype, run for this correction; 29 and 9 under the rule without the other
  files). After this task it gives only the kept ones, each named in the case with its reason. In `goal-tree.py`: the
  snapshot's default; the refusal of the plain command where a runner is registered (ours alone); the help text of
  `--landed`; the ref `_t8_fake_world` answers, a world on `master`. In `session-state.py`: the four literals of the
  nightly sweep in `render` and `green_sweep_status` (ours alone, cut 8); the help text of `--thread`. A help text is
  printed before any lookup can be made.
- Produces, in `session-state.py`: `thread_handoff` reads `origin/<branch>:<threads file>` and names the branch in
  its words. It is the one reader there, reached from `--done` for an entry that carries a thread. It asks
  `default_branch` once, under 10 s, the bound its `git show` has today. **What changes for a command that works
  today:** in a clone with no record and no network, `session-state.py --done` prints `thread NOT CHECKED` with the
  repair, where today it checks the thread from the local ref. It still removes the entry and exits 0. A clone
  with the record is not affected, and the main checkout and its worktrees have it (*Measured for this plan*). The line that compares a run's `head_branch` with `master` belongs to the nightly sweep's marker,
  which cut 8 keeps for this repository only; it stays, with that reason beside it.
- Produces, in `regen-pages.py`: `clone_tree` writes `refs/remotes/origin/HEAD` as a symbolic ref to
  `refs/remotes/origin/master`, beside the ref it writes today. Without it the clone's record is the branch the
  source had checked out (*Measured for this plan*). The runner is ours and outside the subset; `master` is a
  literal there today and stays one.
- Not in this task **(CX-10)**: `LANDING_REF` of `backlog_status.py`. Its one reader is `landed_state`, whose one
  caller is `migrate_main`, reached by `--migrate` alone; no hook, command file, convention or other shipped script
  names that flag (READ: a search of `scripts/`, `.claude/`, `.agents/`, `.githooks/` and `docs/marketplace/`).
  `--check` in a world on `main` with no migration record exits 0 with `no migration record`, and `--migrate` typed
  there by hand exits 2 with ``CANNOT RUN — cannot read `origin/master`: no such commit. NOT CHECKED.`` (*Measured for
  this plan*). The spec counts those two lines (F19) and gives cut 5 the goal tree alone.

**How a failed lookup travels.** `collect` catches `NoDefaultBranch` and does not raise. It then runs the fetch
without the branch's refspec. If that fetch fails, `errors["merged"]` is today's sentence, `git fetch origin exited
<rc>: …`, and nothing more: this is the project with no remote `origin` (row R5 of spec §2, whose words stay) and
the project that is offline with no record, and today's fetch fails in both (*Measured for this plan*). If that
fetch works, `errors["merged"]` is the lookup's sentence with the repair, and `fetch_why` is `None` **(CX-4)**:
`fetch_why` carries a failed fetch and nothing else, since `ask_copies` and `branch_rows` say `not refreshed` for
whatever it holds (READ: `ask_copies`, `_head_unread_why`). In both cases `src["branch"]` is `None`, and three calls
have this input; the reason they give is `src["branch_why"]`. `behind_master` is not called: the distance
is `(None, <the reason>)`, so `behind_line` says NOT READ with it. `behind_ff` is not called and its answer is `None`,
its own word for not known. `ask_copies` is called with no branch: it adds `origin's default branch's asks NOT READ
(<the reason>)`, skips `refs/remotes/origin/HEAD` alone, and reads every branch tip as not merged, which is what it
does today when `origin/master` cannot be parsed (READ in the three functions; NOT RUN). In every one of these the
page of the earlier snapshot is still written, as for any other entry of `errors`. `thread_handoff` prints its
`thread NOT CHECKED` line with the lookup's sentence. `landed_report` gives the lookup's sentence, with the repair,
as the reason the merged log is NOT READ, and `--landed` exits 2, as its docstring says of anything NOT READ. **What
changes for a command that works today:** in a clone with no record and no network, `--landed` exits 2 where today
it answers from the local ref. `--landed` still never fetches: with no record it reads the remote's `HEAD` once and
brings nothing in.

**A record that names a branch the remote no longer has (CX-9).** The record is believed and the fetch fails. No
word of git is read: its sentence is translated (*Measured for this plan*). After a failed fetch whose branch came
from the record, `collect` asks `git ls-remote --exit-code origin refs/heads/<branch>` under 10 s. Exit 2 means the
remote answered and has no such branch: `errors["merged"]` is today's sentence followed by the repair, which is
`git fetch origin`, then `git remote set-head origin -a` (the second alone exits 1 until the new branch is fetched;
*Measured for this plan*). Any other exit, 128 for a remote that cannot be reached among them, gets today's sentence
and no repair, so an owner who is offline is not told that the branch is gone. `fetch_why` is today's sentence in
both.

**What the rule does not see**, said in the docstring of `default_branch`: a record that names an older branch
which the remote still has is believed, and the page is built from that branch until the owner runs
`git remote set-head origin -a`.

**What the shapes answer** (*Measured for this plan*): the main checkout and a worktree answer from the record;
a checkout made by a fetch into another ref alone has no record and the remote answers; a checkout made by a fetch
of the whole history, which is what job `verify-2` asks for with `fetch-depth: 0`, has the record on git 2.49.0
(the runner's git is NOT VERIFIED, and the rule answers with or without it); the runner's private clone answers
`master` once `clone_tree` writes the record; with a record, a remote that cannot be reached is not asked.

**The suite's fakes and fixtures (CX-6).** The suite of `goal-tree.py` answers git through stand-ins that do not
know the new question. With the lookup added and nothing else changed, 403 of 407 cases run pass, where 1127 pass
today (review round 1, CL-4). The table below names kinds, not all of them. **The list is the output of a search the
builder runs first and quotes in the pull request:** over the syntax tree of each suite, every expression handed
over for a parameter named `run`, by keyword or at the place `run` has in the function called, lambdas and functions
defined inside a case among them. A prototype of it at `cfb5ea06b` finds 152 hand-overs of 39 distinct stand-ins in
`goal-tree.py` (12 lambdas, 20 names, the rest calls of a builder) and 86 of 24 in `session-state.py` (18 lambdas).
It does not see a `run` handed to a function defined inside a case, or through `**kwargs`: the builder adds those by
reading.

| Kind | Names, in the suite of `goal-tree.py` |
|---|---|
| stand-ins keyed by argument | the three functions named `fake(answers)`; `_t8_fake_world` and `_t8_main`; the `run_` stand-ins, the one inside `fake_net` among them; `run_br`, `run_ev`, `run_wt` |
| builders of a world | the four functions named `world`; `_mark_worlds`; `_write_world` |
| real-git fixtures that write `refs/remotes/origin/master` | five places, and one that deletes the ref |
| cases that compare a constant | three compare `MERGED_LOG_ARGS`, one `BEHIND_ANCESTOR`: each calls the function with `master` |

A stand-in answers the record, with `refs/remotes/origin/master`, only where its case reaches one of the three entry
points or `thread_handoff`; a real-git fixture of such a case writes the record beside its ref. Every other
stand-in, asked either question of the lookup, writes the question into one list of the suite, and the suite fails
at its end naming each. It does not raise there: `collect` never raises, so a raise could be swallowed (READ).
The builder finds each by its name, not by a line number.
**May change:** what a stand-in answers to git, and the ref a fixture writes. **May not change:** any expected
message, any expected page, any count a case states. A case whose expected words would have to change is reported,
not edited. The suite of `session-state.py` gets the same treatment for its stand-ins of `run`.

| Case | Input | Expected | Here | Fails for one reason |
|---|---|---|---|---|
| `explain wave 4 cut 5: the local record answers` | `run` answering `refs/remotes/origin/main`, then `…/release/é` | `main`, then `release/é`; the remote is not asked | `master` | a literal, or a name cut at its slash |
| `explain wave 4 cut 5: no local record, the remote answers` | the first call exits 1; `ls-remote` prints `ref: refs/heads/main`, a tab and `HEAD`, then the same for `release/é` | `main`, then `release/é` | n/a | the fallback is absent or parses another line |
| `explain wave 4 cut 5: neither answers, a refusal names the repair` | both fail | `default_branch` raises `NoDefaultBranch`; the message holds `git remote set-head origin -a` | n/a | a guess is returned |
| `explain wave 4 cut 5: an answer that names no branch is refused` | no record, and a remote that prints a sha, a tab and `HEAD` alone; no record, and a remote that prints nothing with exit 0; the record `refs/heads/elsewhere` and a remote that fails; that record and a remote that answers `main` | `NoDefaultBranch` three times; then `main`, and the remote was asked | n/a | a sha, an empty text or a ref outside `refs/remotes/origin/` is read as a branch |
| `explain wave 4 cut 5: the lookup has one deadline` | a clock the case moves: the record's call takes 4 of 10 s and fails; then it takes 10 | the second call is given 6 s; then it is not made, and `NoDefaultBranch` | n/a | each call gets the whole bound |
| `explain wave 4 cut 5: a failed lookup is an error of the build, not a traceback` | `collect` over a project whose lookup fails and whose fetch works | `collect` returns; `errors["merged"]` holds the repair; the plain command exits 2 and writes the earlier snapshot's page | n/a | the exception leaves `collect` |
| `explain wave 4 cut 5: no remote, today's words` | a real repository with no remote `origin` | `errors["merged"]` begins `git fetch origin exited 128`; it does not hold `set-head` | the same words as today | the lookup's sentence replaces row R5's |
| `explain wave 4 cut 5: a gone branch gets the repair, an unreachable remote does not` | a stand-in whose fetch exits 128 with git's German sentence and whose `ls-remote --exit-code` exits 2, then 128; a real clone whose origin's branch was renamed after the clone, then one whose origin's folder was moved away | `errors["merged"]` holds `git fetch origin` and `git remote set-head origin -a` for the first of each pair, and no `set-head` for the second; `fetch_why` is the fetch's sentence all four times | n/a | the repair hangs on an English word, or on any failure |
| `explain wave 4 cut 5: a worktree reads the record of its main checkout` | a real clone and a `git worktree add` of it | the branch is the same in both; the remote is not asked | `master` | the record is looked for under the worktree's own folder |
| `explain wave 4 cut 5: a checkout made by a fetch alone asks the remote` | `git init`, `git remote add`, a depth-1 fetch of one commit into a ref outside `refs/remotes/origin/`; the case first holds that the record is absent | the answer is the remote's branch | n/a | the fallback needs a ref that such a checkout lacks |
| `explain wave 4 cut 5: every git argument names the branch` | branch `main`, then `release/é` | `merged_log_args`, `behind_count`, `behind_ancestor`, `ask_skip_refs` and the two asks arguments name it; none holds `master` | today's arguments, whole | one reader still holds the literal |
| `explain wave 4 cut 5: the private clone's record names master` (suite of `regen-pages.py`) | a source repository that has another branch checked out; `clone_tree` | `git symbolic-ref refs/remotes/origin/HEAD` in the clone answers `refs/remotes/origin/master` | our runner builds from `master` whatever the main checkout has checked out | the record is the source's branch |
| `explain wave 4 cut 5: the fetch asks for that branch` | branch `main`, then `master` | the refspec names it on both sides | today's refspec, whole | the constant is still read |
| `explain wave 4 cut 5: the state report names the branch` | `thread_handoff` over a `main` project: thread committed; thread not committed | no line beginning `⚠`; then `on NO tracked goal` and `main`, no `master`, no `NOT CHECKED` | today's words with `master` | a message keeps the literal |
| `explain wave 4 cut 5: the words that name the branch, whole` (each suite for its own script) | branch `main`, then `release/é` | each sentence as a literal of the case, whole: the two warnings of `thread_handoff`; the line of `behind_line`; the `NOT READ` line of `ask_copies`; the `declared on <branch>: ` line of `changes`; the detail `not_on_branch` gives | today's sentences, whole | a word beside the branch changed, or a name is cut or escaped |
| `explain wave 4 cut 5: --landed reads the project's branch` | `landed_report` over a real clone whose branch is `main`, then one on `master`; the stand-in `run` counts the calls | the merged subjects of that branch both times; one lookup each; no fetch | today's lines, whole | `--landed` still reads `master`, or asks twice |
| `explain wave 4 cut 5: --landed with a record asks no remote` | a real clone with the record, its remote's folder moved away | the same lines as before the move; exit 0 | the same | a record is not enough offline |
| `explain wave 4 cut 5: --landed with no record and no network is NOT READ` | the same clone after `git remote set-head origin -d` | exit 2; the reason holds `git remote set-head origin -a`; no traceback | n/a | a guess is read, or the exception leaves `landed_report` |
| `explain wave 4 cut 5: --done with a record asks no remote` | `thread_handoff` in a real clone with the record, the remote moved away: a `main` project, then a `master` one | the thread is checked both times; no `NOT CHECKED` | today's words | a record is not enough offline |
| `explain wave 4 cut 5: --done with no record and no network says NOT CHECKED` | the same after the record is deleted | `thread NOT CHECKED` and the repair; the lookup was given 10 s | n/a | a guess is read, or the lookup has no bound |
| `explain wave 4 cut 5: the behind line names the branch` | `behind_line` over a `src` that names `main`; with no `src` and the name `main`; with no `src` and a failed lookup; with the name `master` | `origin/main` twice; then `origin's default branch` with the repair, and never `master`; then today's line, whole | today's words with `master` | the word is still a literal |
| `explain wave 4 cut 5: no reader holds the literal` (each suite over its own script; the hand-built source in `session-state.py`'s) | `branch_literals` over the script at this tree; then over a hand-built source that holds `master` in an f-string, in a docstring and in a comment; then with one kept line that matches nothing | only the kept lines; then the f-string alone; then a refusal that names the line | the same | a reader not found by hand keeps the word |
| `explain wave 4 cut 5: a name another script uses is not the suite's` | a scratch folder of two files: one holds a function with `master` in it that only its suite calls, the other calls it after a dot; then the same folder without the second file | the literal is given; then it is not | `waits_on_owner` is read | a reader that only another script calls is passed over |
| `explain wave 4 cut 5: a failed lookup with a working fetch` | `collect` over a stand-in whose lookup fails and whose fetch works; then one whose fetch fails too | the three inputs above; `fetch_why` is `None` and no line holds `not refreshed`; then `fetch_why` is the fetch's sentence and the line holds it; no call of `behind_master` or `behind_ff`; no traceback | n/a | a call gets a guess, or the lookup's reason is said of the fetch |
| `explain wave 4 cut 5: a failed lookup never says master` | the plain command with a failing lookup, over a log whose newest snapshot is on `main`; then over a log of before the cut | exit 2 both times; the page holds `origin's default branch`; first no word `master` on it, then `master` in the label of the logged head alone | n/a | not known is read as `master` |
| `explain wave 4 cut 5: a change of branch is not a merge` | a log of two snapshots, on `main` and then on `trunk`: with two heads; with one head | `_since_merge` refuses both times and names `main` and `trunk`; `changes` holds `default branch: main → trunk` | n/a | two heads of two branches are read as a merge |
| `explain wave 4 cut 5: a snapshot from before the cut is on master` | a log whose older snapshot has no key: the newer has none either and another head; the newer is on `main` | the move of `master` between the two heads, in today's words; then the refusal that names `master` and `main` | today's words | the missing key is read as not known, or as the newer one's branch |
| `explain wave 4 cut 5: the story of a thread declared on another branch` | a change line with its ledger note, declared on `main`, then on `release/é` | the heading names the branch; the thread ends before ` (was in the ledger` | today's story, whole | the ledger note is read as part of the thread |
| `explain wave 4 cut 5: a lookup no case expects fails the suite` | a stand-in of the second kind, asked the record; then one of the first kind | the suite's list holds the question and the stand-in's name; then it is empty | n/a | a case gets a branch it did not ask for |
| `explain wave 4 cut 5: on master the messages, the page and the log are unchanged` | the suite's existing fixtures | every expected message, page and logged snapshot is today's; the calls to git differ by the lookup's alone, and in the runner's clone by the one that writes the record **(CX-11)** | unchanged | the edit changed our words |

**The entries, one for each condition (CX-12).** 21: 14 in `goal-tree.json`, 6 in `session-state.json`, 1 in
`regen-pages.json`; 284 s at 12.9, 15.261 and 11.7 s (INFERRED from the prices; 14 entries and 189 s before this
correction). `sweep-costs.py --fit` stands at 4,075 of 4,080 s (run for this correction): **the builder runs it over
the tree with the entries before the build is pushed, and an entry that does not fit is reported, not dropped in
silence.** `behind_ancestor` and `not_on_branch` get no entry; the case of the git arguments holds them.

| List | The edit the entry makes | The case that goes red, after `explain wave 4 cut 5: ` |
|---|---|---|
| `goal-tree.json` | `fetch_refspec` names `master` | `the fetch asks for that branch` |
| `goal-tree.json` | `merged_log_args` names `master` | `every git argument names the branch` |
| `goal-tree.json` | `behind_count` names `master` | `every git argument names the branch` |
| `goal-tree.json` | `ask_skip_refs` names `master` | `every git argument names the branch` |
| `goal-tree.json` | `master` is back in the reason `read_merged_log` gives | `no reader holds the literal` |
| `goal-tree.json` | `collect` does not catch `NoDefaultBranch` | `a failed lookup is an error of the build, not a traceback` |
| `goal-tree.json` | after a failed lookup and a failed fetch, the lookup's sentence is the error | `no remote, today's words` |
| `goal-tree.json` | the repair is attached for any exit of `ls-remote --exit-code` but 0 | `a gone branch gets the repair, an unreachable remote does not` |
| `goal-tree.json` | the word for a branch that is not known is `master` | `the behind line names the branch` |
| `goal-tree.json` | the page reads a `null` key as `master` | `a failed lookup never says master` |
| `goal-tree.json` | the lookup's sentence is written to `fetch_why` | `a failed lookup with a working fetch` |
| `goal-tree.json` | `_since_merge` does not compare the branches | `a change of branch is not a merge` |
| `goal-tree.json` | `changes` leaves out the line of the branch | `a change of branch is not a merge` |
| `goal-tree.json` | `story` does not cut at ` (was in the ledger` | `the story of a thread declared on another branch` |
| `session-state.json` | the record is taken without its prefix being held | `an answer that names no branch is refused` |
| `session-state.json` | the remote's answer is taken from any line that ends in `HEAD` | `an answer that names no branch is refused` |
| `session-state.json` | `master` is returned where the rule raises | `neither answers, a refusal names the repair` |
| `session-state.json` | the second call is given the whole bound | `the lookup has one deadline` |
| `session-state.json` | `thread_handoff` names `master` | `the state report names the branch` |
| `session-state.json` | `branch_literals` reads its own file alone | `a name another script uses is not the suite's` |
| `regen-pages.json` | `clone_tree` does not write the record | `the private clone's record names master` |

**One pull request, two commits, each green (CX-13):** a pull request costs a CI run of hours, so the two parts the
review asks for are commits of one. The first holds the rule and no caller of it; the second routes the callers.

- [ ] Run `sweep-costs.py --fit` and the partition over the 21 entries; report before building if they do not fit.
- [ ] Commit 1. Write `default_branch` with its two parses and its deadline, and `branch_literals` with every line
  it finds today in the kept list; write their cases (the first five rows of the table, `no reader holds the
  literal` and `a name another script uses is not the suite's`) and the six entries of `session-state.json` but the
  one of `thread_handoff`. Nothing calls `default_branch` yet. Run the suite of `session-state.py`. Commit:
  `State report: one rule reads a project's default branch from its remote, and no caller uses it yet (backlog #1115, cut 5)`.
- [ ] Commit 2, first step: run the search for the stand-ins, teach the ones of the first kind the record and the
  others the list, with no other edit; run both suites; every case passes with its expected words untouched (1127,
  plus what has merged since, and 197).
- [ ] Write the other cases; make the edit in `thread_handoff` first, then `goal-tree.py` with the snapshot's key,
  then `clone_tree`; each edit takes its lines out of the kept list, and the pull request quotes the list that is
  left. Run the three suites.
- [ ] Run the world on `main` by hand in a scratch folder; quote the exit code and `grep -c master` of the page.
  Run `python3 scripts/regen-pages.py --page goal-tree` by hand under a scratch home, from a checkout that has
  another branch checked out; quote the branch the clone's record names.
- [ ] The other entries of the table, each shown red by hand through the case it names. Then the places of the
  mutation table.
- [ ] Footer. **Register:** `w4-missing-input-R7`, `w4-main-page`, `w4-main-state-report`.
- [ ] Commit: `Goal tree and state report: the project's branch is read from the remote, not assumed to be master (backlog #1115, cut 5)`.

**FAILS IF** a world on `main` gets no page, or a page or state report that says `master`; or `--landed` in a
`main` project reads `master`; or a clone that has the record asks the remote; or a project whose
branch cannot be read gets a guess, a traceback, or a page that calls the branch `master`; or a change of branch is
reported as a merge; or a working fetch is said not to have refreshed origin; or an owner who is offline is told the
branch is gone; or a lookup takes longer than its bound and one drain; or a project with no remote gets another
`errors["merged"]` than today's; or the runner's clone names another branch than `master`; or one of our own
messages, or one expected message of either suite, changes.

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

- [ ] Write the text. Cut 7 of the spec drops the owner's quoted words with the port and the row numbers. Show by `diff` against today's file in the pull request that the quotation is gone, and that the two kept things no target observes (the note on the first line of `--print`, the reply's format) are still there.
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
| by hand in a scratch world | the two examples, as written | the first exits 0; the second is accepted; `--snapshot --print` shows the entry as the ledger declares it and the thread under its goal | the example was written, not run |

- [ ] Write the page after Tasks 8, 9, 10 and 11 have merged, so each sentence states what the code does and the last of the three files of P1 (a) is in the map before `w4-subset-holds` is required; run both examples in a scratch world and paste the output in the pull request.
- [ ] Add the file to component `goal-tree` in both maps; run the closure command.
- [ ] Footer. **Register:** `w4-conventions`, `w4-subset-holds`.
- [ ] Commit: `Goal tree: one page says what a project must have and how the ledger and threads file are written (backlog #1115)`.

**FAILS IF** the page is in no component of the subset; or it leaves out a row of the table or the `.gitkeep`
rule; or either example fails as written.

### Task 13: The clone, P8, and the required list complete (part J, third)

**Files:** `scripts/check-explain-waves.py` and its list; `ci.yml`; the pin file; the growth log.

**Interfaces:**
- Consumes: every target of Tasks 3 and 4; `follow_command_file`; `without_their_own`, `expect_names`,
  `_w3_manifest`, `_few` and `wave3_base_present`, which name no wave; `WAVE4_BASE` (the literal Task 1 wrote); the
  refusal of the plain command here; `clone_tree` of `regen-pages.py` as Task 8 leaves it.
- Produces: `wave4_clone(ctx)`, built in three steps inside the run's folder. First a bare repository that holds
  one branch, `refs/heads/master`, at the commit under test (`git rev-parse HEAD` of the tree), with its `HEAD`
  naming that branch. Then `git clone` of that bare repository: the clone's origin has `master` whatever branch
  the tree under test has checked out, which is what the runner fetches. Then `<scratch home>/explainers` made as a
  symbolic link to the clone's own `docs/explainers`: the runner writes to the home's page root, and our archive
  link is written only where `work-lines-archive.html` is in that root (cut 4), a tracked file of ours. The clone
  is run with an environment built from nothing (a scratch `HOME`, a scratch `TMPDIR`, the stand-in `gh` first on
  `PATH`, no `EXPLAINER_SERVE_ROOT`, no token), so the three places [F28] names (the home folder, the temp folder,
  the clone's own `.claude/`) are all inside the run's folder.
- Produces: every observation of the clone carries the commit it was built from, and the instrument prints it.
  Files that are not committed are not in the clone and are not tested; the instrument says so in the same line.
- Produces: `WAVE4_CUTS`. The script's own list is the one that counts: later cuts edited more scripts than this first draft
  names. Cut 1 `goal-tree.py`, `explainer-serve.py`, `regen-pages.py`; cut 2
  `goal-tree.py`; cut 3 `backlog_vocab.py`, `backlog_status.py`; cut 4 `goal-tree.py`; cut 5 `goal-tree.py`, `session-state.py`,
  `regen-pages.py`; cut 6 `goal-tree.py`; cut 8 `session-state.py`. Cut 7 edits no script. Also the targets below, and
  `W4_NOT_YET_REQUIRED` empty.
- Produces: `w4_mutations_rule(obs, cuts=WAVE4_CUTS)` and `fetch_w4_mutations(ctx, present=wave3_base_present)`,
  wave 4's own, about 40 lines. No line of wave 3's rule, fetch or cases is edited. The fetch reads, for each
  script a cut names: its list at this tree and at `WAVE4_BASE`, the script's text at both, and the pin file. A
  base that is absent is NOT RUN with wave 4's own sentence. It runs no suite. The rule is the row
  `w4-mutations-grew` below. What it does not ask, and who does: that the case passes is `w4-suites-here`; that the
  edit turns exactly that case red is CI's mutation sweep on the cut's pull request (P8 (d), last clause).

| Target | Done item | Observes | NOT MET when |
|---|---|---|---|
| `w4-suites-here` | P8 (a) | the suites of `goal-tree.py` (at least 1127 cases) and of every other script a cut edited | one exits other than 0, or the count is lower |
| `w4-clone-runner` | P8 (b) | in the clone: the plain command, then the command its refusal names; the commit the clone was built from | the plain command names no command; the named command exits other than 0; no `goal-tree.html` newer than the start; our archive link or the refresh line absent; no commit in the observation, or another than the one under test |
| `w4-clone-command` | P8 (c) | in the clone, after `w4-clone-runner` has ended: `follow_command_file`, its start and each command with its exit code; the file's bytes beside the world's copy | the end is not exit 0; the command the refusal named is not the next one run, or did not exit 0; the tree is not printed; no page under the scratch home newer than the follower's own start; the bytes differ |
| `w4-mutations-grew` | P8 (d), the lists and the pin file | what `fetch_w4_mutations` reads: each list and each script's text, at this tree and at `WAVE4_BASE`; the pin file | a pair of a cut and a script has no entry that the base's list lacks and whose `expect` begins `explain wave 4 cut <n>:`; or that name is not in the script's text; or the base's script already holds the prefix; or two pairs have only one entry between them; or a list is not longer than the base's by at least the number of cuts that edit the script; or the pin file disagrees with a list |

The rest of P8 (d), CI's mutation sweep and `check-sweep-growth.py` on each pull request, is not a target: the
instrument cannot read CI from inside CI's own run. Task 14 writes those runs in the record, as wave 3 did.

Suite cases: the clone's environment holds no variable of the caller's but those named; a listing of the real
home is not read at all (the builder is given the folder, and a case fails if it is outside the run's folder);
`W4_NOT_YET_REQUIRED` is empty; W4-2's list equals `WAVE4_TARGETS`. For the clone: a hand-built observation whose
page lacks the archive link is NOT MET, and it is what a clone without the link of its page root gives; a tree
with an uncommitted edit gives a clone without that edit, and the observation names the commit; a tree that has
another branch checked out gives a clone whose origin still has `master`. For the lists: at `WAVE4_BASE` no entry's
`expect` begins `explain wave 4 cut`; an entry that is new and has another prefix counts for no cut. Three
hand-built observations are NOT MET, each for its own reason: an entry turned round, as Task 6 turns one, with no
entry added (its text differs from the base's, so it reads as new; the list is no longer, and that refuses it); an
entry replaced by one with the prefix (the same refusal); and a new entry whose name is not in the script's text.
For the clone's command: a page that `w4-clone-runner` wrote, and a follower that printed the tree without running the
command the refusal named, is NOT MET.

- [ ] Write the rule and the fetch with their cases.
- [ ] Write the cases; build the clone, then the targets. The page root of the clone is read from `--print-out` in the clone, not written as a literal, and a case holds that it is the link.
- [ ] Grow W4-2's list to every target; read `T`; set the cap.
- [ ] Entries (estimate 3): the archive link in the rule of `w4-clone-runner`; the commit in the observation; the
  length rule (a list no longer than the base's is refused). Then the places of the mutation table.
- [ ] Footer. **Register:** the four targets; the not-yet list is deleted with its case.
- [ ] Commit: `Explain wave 4: a clone of this repository builds the same page as before, and every case is required (backlog #1115)`.

**FAILS IF** a target of wave 4 is not in W4-2's list; or a run of the clone writes outside the run's folder; or
the clone holds another commit than the one under test; or `w4-clone-runner` is MET on a page without our archive
link; or P8 (c)'s two files differ; or `w4-clone-command` is MET on the page the runner's target wrote; or
`w4-mutations-grew` is MET on an entry turned round or replaced, or on a name that is no text of the script; or a
case of wave 3 changes.

### Task 14: The acceptance record (part J, last)

**Files:** the acceptance record `docs/marketplace/wave-4-acceptance.md`, beside wave 3's;
`docs/marketplace/spend-log.md`; `docs/roadmap-to-launch.md` and `docs/backlog.md` row 1115 (the tick rides in
this pull request). No script and no list: this pull request adds no mutation entry.

**Interfaces:**
- Consumes: CI's runs on the pull request of Task 13, which is the last that changes a script or a list. The run of
  W4-2 the record names is that pull request's, on a commit whose tree is the merged one, as wave 3's record says of
  its own.
- Produces: one record naming that commit, that run of W4-2, and each target with MET or NOT MET. For P8 (d) it
  holds one line for each pull request of Tasks 1 to 13 that added an entry: the pull request, the id and the
  conclusion of its mutation sweep run, the id and the conclusion of the run that holds the step of
  `check-sweep-growth.py`, and the commit both ran on. It holds each list's length at `WAVE4_BASE` and at the merge
  of Task 13, in the form of *The mutation sweep (C3 (f))* in wave 3's record. It holds the hours spent beside the
  spec's 15.0 and 25 to 32 and this plan's 19.20 and 32 to 41.
- Why this pull request owes no line of its own: it adds no entry and changes no script, list or pin, so P8 (d)
  asks nothing of it. Every run the record names had ended before the record was written: Task 13 merges only after
  its own runs.
- The record is a recital of CI's results and no program reads it. The reviewer of this pull request opens two of
  those runs on CI's pages and says which. What makes the lines true is checked earlier, by a program: pin W4-2 on
  Task 13's pull request, and `check-merge-ready.py` at each merge, which refuses a failing check.

- [ ] When Task 13 has merged, read its pull request's W4-2 step on CI's page; write the record from that run's output, not from memory.
- [ ] For each pull request that added an entry, read its two runs on CI's page and write its line. A run that cannot be found is written as NOT FOUND, and that is reported, not worked around.
- [ ] Sum the spend log's section; state the ratio beside × 1.67 and × 2.11, and the sum beside 19.20.
- [ ] Footer, without a suite: no script was edited.
- [ ] Commit: `Explain wave 4 is accepted: the goal tree builds in a new project with one command (backlog #1115)`.

**FAILS IF** the record names a target that CI's run did not report MET; or it names no run of W4-2; or a pull
request that added an entry has no mutation sweep run and no `check-sweep-growth.py` run written with the
conclusion `success`; or this pull request changes a script, a list or a pin.

## Every done item, and what shows it

"Target" is a target of `scripts/check-explain-waves.py --wave 4`, run by CI's step of pin W4-2. "Case" is a suite
case of the named script. Every target is required by the end of Task 13.

| Done item | Task that makes it true | What shows it |
|---|---|---|
| P1 (a) the subset holds wave 3, `goal-tree` and the owners of the three files | 1, then 9, 10, 12 | target `w4-subset-holds`; case `explain wave 4 P1: the subset holds wave 3 and the ten` |
| P1 (b) closure exits 0 with `0 gaps` | 1 | pin W4-1; target `w4-closure` |
| P1 (c) both CI steps, every case required | 1, 3, 13 | cases `explain wave 4 P1: the closure step is pinned` and `… the run step is pinned`; Task 13's case that W4-2's list equals `WAVE4_TARGETS`. These are suite cases, not targets: the instrument's suite is a step of CI, so CI shows them |
| P2 (a), (b), (c) | 2 | target `w4-plain-builds`; case `explain wave 4 cut 1: no runner, the plain command builds` |
| P2 (d) here the plain command refuses and names the runner | 2 (kept) | target `w4-here-refuses`; case `explain wave 4 cut 1: a runner, the plain command refuses` |
| P2 (e) `--print-out` | 2 | target `w4-print-out`; case `explain wave 4 cut 1: --print-out prints the home and writes nothing` |
| P3 (a), (b) | holds today | target `w4-page-nodes-threads` |
| P3 (c) | 6 | target `w4-page-waiting`; case `explain wave 4 cut 3: no record file, no row is pending` |
| P3 (d) | 7 | target `w4-page-words`; the three "needs" cases of cut 4 |
| P3 (e) | 7 | target `w4-page-links` |
| P4 (a) to (d), rows R1 to R13, each run twice | 4; R1 by 9; R7 by 8 | targets `w4-missing-input-R1` to `-R13`; Task 4's MET and NOT MET cases for each letter, and for each part of (c): a page newer than the start, the second thread, and no page where none was |
| P4 (e) the page on `main` | 8 | target `w4-main-page` |
| P4 (e) the state report on `main` | 8 | target `w4-main-state-report`; case `explain wave 4 cut 5: the state report names the branch` |
| P5 (a), (c) | holds once Task 2 writes the page into the page root | target `w4-served` |
| P5 (b) | 5 | target `w4-qbox-first-page`; case `explain wave 4 cut 2: a first page has the question box` |
| P6 (a), (b) | holds once Task 2 writes the page into the page root | target `w4-features-links` |
| P7 (a) | 10 | target `w4-command-shipped` |
| P7 (b), (d) | 10 | target `w4-command-text` |
| P7 (c) | 10 | target `w4-command-followed` |
| P8 (a) | every cut | target `w4-suites-here` |
| P8 (b) | 2 (kept), 7 (kept), 8 (the clone's record), 13 (the clone's page root) | target `w4-clone-runner`, which reads a clone of the commit under test whose page root holds our archive page |
| P8 (c) | 10 | target `w4-clone-command`, which reads the follower's own start and the commands it ran |
| P8 (d) the lists and the pin file | every cut; Task 6 for both scripts of cut 3 | target `w4-mutations-grew`, wave 4's own rule |
| P8 (d) CI's mutation sweep and `check-sweep-growth.py` on each pull request | every cut | the acceptance record, read by a person (Task 14) |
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
| 7. How the state report knows the nightly run exists | a file under `.github/workflows/` of the main checkout holds `MARKER_NAME`; a project that copies the workflow gets the lines, one that does not gets neither, and no setting is added | MEASURED here (18 lines of `ci.yml` hold the two names, 7 and 11); the world has no workflows folder |
| 8. The clone of P8 | a bare repository with `master` at the commit under test, a `git clone` of it into the run's folder, the scratch home's page root a link to the clone's own pages, an environment built from nothing; a case fails if the builder is given a folder outside the run's own | NOT RUN as a whole; the branch a clone records was MEASURED (*Measured for this plan*); [F28] is the spec's measurement of what the runner writes |
| 9. The branch, when the remote's default is not recorded locally | the local record first; else `git ls-remote --symref origin HEAD`; else a refusal naming `git remote set-head origin -a`, kept inside `collect` as an error of the build; with no remote, today's words | MEASURED on git 2.49.0: eight shapes, each a row of *Measured for this plan* |

## Points that would change the spec, and points reported

None of these was chosen where it would change the spec. Each is for the coordinator or the owner.

1. **Cut 3 at its root is this plan's own choice, and it changes a new project's backlog page too.** With no
   migration record, each row of a new project's backlog shows its own status; today each shows the `undecided`
   chip. The spec's cut 3 speaks of the goal tree only, and wave 2 accepted the backlog page of a new project as
   it is. This plan builds the root fix because the two pages then agree, and because wave 2's own cases bind the
   old map themselves (READ, NOT RUN against the edit beyond the instrument's suite, 435 of 435). The edit also
   inverts one existing entry and rewrites two comments (Task 6). If the owner wants a new project's backlog page
   left exactly as wave 2 accepted it, Task 6 becomes the caller-only edit in `needs_owner`.
2. **Part J's hours are the spec's own open figure.** Spec §2 says the 3.75 hours were not argued again after P4
   grew. This plan does not re-argue them; it names Task 4 as the task that will show it.
3. **The nightly sweep has 5 s to spare, and the two readings disagree.** The coordinator's working rule for branch
   `agenda-lows-1229` is "no net new mutations". The partition run in memory for this plan says the limit is the
   worst shard, which holds another script's entries, and that the 50 entries this plan first estimated leave it where it is (57 since Task 8's correction, NOT RUN).
   That is INFERRED from a simulation. Each task therefore runs `sweep-costs.py --fit` on its own merged tree and
   stops if it does not fit; what to do then (raise the limit, retire entries, re-price) is not this plan's choice.
4. **P1 (a) cannot be true at the end of part A.** Two of the three files it names do not exist until Tasks 9 and
   12. The spec's staging says part A is first "so closure is in CI before any cut", which Task 1 does; the three
   files join as they become shippable. No done item changes; the order inside part A does.
5. **The spec's staging says cuts 2 to 8 are built one at a time.** This plan keeps one merge at a time and offers
   side-by-side building where two tasks edit no common script. The coordinator may ignore the offer.
6. **This plan's hours pass the spec's.** The spec argues 15.0 hours and prices 25 to 32. Two review rounds showed
   work the spec did not count: 3.15 hours in round 1, 2.00 of them in Task 8, and 1.05 in round 2; the architecture
   review moved hours and left the sum (*Prices*). The plan argues 19.20 and prices 32 to 41. The spec's two figures
   are not edited; whether the spec is amended is the owner's.

## Human steps

None before Task 14. In Task 14 a person copies each pull request's two run ids from CI's pages into the
acceptance record, and reads the record. P3 (e), P5 and the links are observed by a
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
6. The prices sum to 19.20 argued hours, 15.0 of them the spec's, and no task is unpriced; the entries sum to 57
   and their seconds to 1,027, in every place that states them.
7. No task adds a mutation target, a second NOT RUN mechanism, a script, or a second rule for the page root, the
   runner, a page's existence or the default branch.

## Choices the spec left open, and what this plan chose

| Choice | Chosen | Why | Kind |
|---|---|---|---|
| Where the three new shipped files join the map | component `goal-tree`, each in the task that makes it shippable | the two templates already belong to their generators' components; a file that names absent scripts must not ship before cut 7 | structural |
| How "no runner" is known (cut 1) | `register_pages` of `explainer-serve.py` returns None | it is the rule the server's own 400 answer already uses | structural |
| The home of cut 3 | `_initial_pending` | point 3 above; the plan's own choice, reported as point 1 of the section before | structural |
| How a failed branch lookup is shown (cut 5) | an entry of `errors` inside `collect`; with no remote, today's words | row R5 of the spec keeps its words; every other failure of `collect` travels this way | structural |
| The clone's source and page root (P8) | a bare repository at the commit under test; the home's page root a link to the clone's pages | the runner fetches `master` from its origin, and our archive link needs our archive page in the root | structural |
| Where CI's runs of P8 (d) are shown | the acceptance record, read by a person; no program reads it | The spec does not ask that a program reads the record. Pin W4-2 checks the targets in CI, and `check-merge-ready.py` refuses a failing check at each merge | structural |
| The question box's source on a first page (cut 2) | the shipped seed page | it is already installed with the package and already named by the script's own advice | structural |
| What decides a link (cut 4) | the page's file is in the page root at build time | the features page decides its own links this way and reports the same words | structural |
| Where the branch rule lives (cut 5) | `session-state.py`, read by `goal-tree.py` | `goal-tree.py` already imports that script; the other direction would be a new import | structural |
| The signal for cut 8 | a workflow file holds the marker's name | point 7 above | structural |
| Part J in four tasks | the world first, P4 second, the clone third, the record last in a pull request of its own | each cut needs a target to turn; the clone needs every cut | transitional |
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

**Run for review round 1** (2026-12-29, real git 2.49.0 in a scratch folder, no network; the folder is deleted):
the eight shapes of the branch lookup, each a row of *Measured for this plan* with its command; the partition in
memory again, over the 50 entries. **Read for round 1:** every place the two reviews name, among them `collect`
and its fetch, the constants of `goal-tree.py` that hold `master`, `clone_tree`, `served_root`, the guard of the
plain command, the record file of cut 3 and its entry, and wave 3's acceptance record. The suite run of review
finding CL-4 (403 of 407) was not repeated.

**Run for review round 2** (2026-12-29, scratch copy of `48b45c3be` and scratch clones of a scratch remote, scratch
home, stand-in `gh`, git 2.49.0; all deleted): the rows of *Measured for this plan* that begin "Round 2". In
short: cut 3 with a new case and the entry of `backlog_status.py`, its suite run green, then red under the entry,
then with the entry and without the cut; `session-state.py --done` and `goal-tree.py --landed` with no network, in
a clone with the record and in one without; a checkout made by a fetch of the whole history. **Read for round 2:**
every reader of the branch in `goal-tree.py` and `session-state.py`, `behind_line` whole; the checkout
step of job `verify-2`; the price of
`backlog_status.py` in `scripts/sweep-costs.json`. **Not run for round 2:** anything after cut 5, which is not
built, so what `--landed` and `--done` will answer is this plan's rule and not a measurement; that `--landed`
exits 2 on a failed lookup is INFERRED from the docstring of `landed_report`.

**Run for this fold** (2026-12-29, at `8de32a6c4`, nothing written): a prototype of `branch_literals` over both scripts
(29 and 9); the count of the anchor of Task 6; the partition in memory over the 50 entries, with and without the 15 of
`agenda-lows-1229`. **Read:** the holder of each of the 38 literals, and how it gets the branch; `accept_main`; the five
helpers Task 13 consumes. Nothing of cut 5 was built.

**Run for the correction of Task 8** (2026-12-30, at `cfb5ea06b`, real git 2.49.0 in a scratch folder under a scratch
home, no network; the folder is deleted; nothing written but this plan): the four rows of *Measured for this plan*
that begin "Correction of Task 8"; a prototype of `branch_literals` with the other scripts read as text (30 and 9)
and parsed (29 and 9, about 30 s); a prototype of the search for what is handed over as `run` (152 of 39, and 86 of
24); `sweep-costs.py --fit` (4,075 of 4,080 s). **Read:** `_since_merge`, `fingerprint`, `changes`, `story`,
`render_page`, `main`, `collect` and the readers of `fetch_why`, `_run`, `landed_state` and its caller. **Not run:**
the partition over the 57 entries; anything of cut 5, which is not built; the German sentence on the runner's git.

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
| the runner over a clone whose page root is a link | the same | Task 7's link case, then Task 13 |
| the two suites with their stand-ins taught the record | it is Task 8's first step | Task 8 |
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
- **Names.** `default_out`, `runner_registered`, `page_exists`, `default_branch`, `NoDefaultBranch`,
  `fetch_refspec`, `merged_log_args`, `behind_count`, `behind_ancestor`, `ask_skip_refs`, `not_on_branch`,
  `branch_literals`, `has_nightly_sweep`, `wave4_world`, `w4_child`, `W4_ROWS`, `WAVE4_PAGE_BASE`,
  `follow_command_file`, `wave4_clone`, `no_acceptance_run`, `w4_mutations_rule`, `fetch_w4_mutations` are
  this plan's names. Searched in `scripts/*.py`: `default_out` exists in the page generators (not in
  `goal-tree.py`, where this plan adds it in the same shape); `default_branch` exists only as a parameter name in
  `scripts/push-command.py`; the others are free. `scripts/check-ci-watched.py` reads `refs/remotes/origin/HEAD`
  inline with a fallback to `origin/master`; it is outside the subset and Task 8 does not touch it (a second copy
  of the rule, reported, not folded here).
- **Estimates.** The entry counts are estimates and are marked so. Each task's estimate is the number in *Prices*
  and in the mutation table: 57 in all, 1,027 s. Of the hours, 15.0 are the spec's and 4.20 are this plan's
  (point 6); the split of part J and part L is this plan's.
- **Weakest places:** Task 8's price, whose size rests on one suite run that was not repeated; Task 4's price;
  cut 3's side effect (point 1); the sweep's 5 s (point 3); cut 4's emitters not yet located; the clone of Task
  13, no part of which was run but the branch it records; two commands that answer offline today and will not in a
  clone without the record (Task 8).
