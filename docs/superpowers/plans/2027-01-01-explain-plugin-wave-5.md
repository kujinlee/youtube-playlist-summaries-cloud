# Explain plugin, wave 5 — implementation plan (the goals page in a new project; cuts A to I)

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

<!-- lands-as: explain wave 5 -->

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development, a new subagent per task,
> fold and review round. Steps use checkbox (`- [ ]`) syntax.

**Status:** 🟠 current — DRAFT plan, written 2027-01-01 from the approved spec
`docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md` (owner approved 2027-01-01 with Q1 A; Q2 holds
its recommended B, so the two checks are backlog #1148 and not in this plan). Phase 2: dual adversarial review to
convergence or the round cap (`docs/review-method.md` §0 Q4c) before any task is dispatched. Nothing is built.
**Two points are reported, not chosen** (*Points reported*).

**Goal of the build.** In a new project that holds only the shipped files and the three templates,
`python3 scripts/gen-goals-page.py` builds the goals page into the page root with no data file, the page is served at
`/goals`, it links only to pages that exist, it names a missing or damaged input, it holds none of our words, and a
shipped page says how to write the lines it reads. Nothing changes for this repository but the sentences the spec
names.

**Architecture.** No new rule. The goals generator takes the three rules the other pages already have, each from its
one owner: the page root (`served_root` in `scripts/brief-compose.py`), the first page (`seed_retry` in the same
file) and the link rule (`only_pages` and `page_absent` in `scripts/page_markup.py`, with `pages_beside` in
`scripts/gen-features-page.py`). The instrument `scripts/check-explain-waves.py` gains wave 5: worlds, targets and
two CI pins.

**Tech stack.** Python 3 standard library, git, the existing suites and mutation lists. No new script, no new
mutation target, no new dependency.

**Spec.** `docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md`. Its words are used in its sense:
the world, the page root, the data file, bare, bare with the smallest data file, used 1, used 2, here, the start
states. This plan does not describe them again.

---

## How to read this plan: each fact has one owner

The wave 4 plan took four review rounds, and many findings were two copies of one fact that disagreed
(`docs/reviews/coordinator/architecture-review-2027-01-01-w4-t14-result-words.md`). So here:

| Fact | Its one place | Everything else |
|---|---|---|
| a world, a page root, a start state | spec §3, the worlds table | names it |
| what a done item asks | spec §3, as §9 corrects it (Task 1 writes §9 into that text) | points at the item |
| the words a run prints or a card shows | *The words* below | says "the words of row W<n>" |
| which target shows which done item | *Every done item, and what shows it* | a task lists its target ids only |
| a count, a price of a mutation, the room in the sweep | *Measured*, and after that the file named there | reads the file at build time |
| what a task must update when it adds a mutation entry | *What every new mutation entry updates* | says "the bookkeeping" |

A reviewer who finds the same fact stated twice with two values reports the second place, not a new fact.

## Measured

Run on 2027-01-01 on commit `265aef0df` of branch `explain-w5-spec` (the spec branch with branch
`small-defects-1152` merged in; merge-base with `origin/master` is `715073fac`), Python 3.14.4, git 2.49.0, macOS, a
stand-in for `gh`, a scratch home and a scratch `EXPLAINER_SERVE_ROOT`. Worlds were built from the files of subset
`explain-wave-4` plus `scripts/gen-goals-page.py` (31 files). **RUN** = run for this plan. **CARRIED** = the spec's
row, run at `3f940a85e` and not again. **READ** = read in the file, not run. M22 (as it stands) and M26 to M30
were run at `9614bdc73`, whose scripts are the same.

| # | What | How | Result |
|---|---|---|---|
| M1 | bare, plain command | RUN | exit 2, one line naming four files (spec row T3) |
| M2 | bare with the smallest data file, page root absent, plain and with `--out` into the page root | RUN | exit 1, "no explainer directory", nothing written (T14) |
| M3 | the same world, page root empty, `--out` into it | RUN | exit 1, the seed hint; the features page builds there as a first page (T14) |
| M4 | the same world, page root holding the backlog and features pages, plain | RUN | exit 0, writes `goals.html` and `goals.fragment.html` under the scratch home's `explainers`, not the page root (cut D) |
| M5 | the same, `--out` into the page root, goal tree absent | RUN | exit 0, "4 node cards, 0 docs, 0 with a spine"; four links to `/features#…` and four to `/goal-tree#…`; no "not linked" line (T18) |
| M6 | no `git` on the path | RUN | exit 1, a traceback ending `FileNotFoundError … 'git'` (T15) |
| M7 | a project with no commit | RUN | exit 0, "derived from git at unknown" (R12 today) |
| M8 | the bare page's words | RUN | holds "716", "ADR-0016", "0010-documents-declare", "Enforced by", one `id="qbox"`; "7391" only in the build output |
| M9 | a world on branch `main` (smallest data file, full page root less the goal tree) | RUN | backlog page, features page and goals page exit 0; the goals page names the commit. Spec §5's NOT RUN row for `main` is now RUN |
| M10 | the suite `python3 scripts/gen-goals-page.py --self-test` | RUN | here: 118/118, 3.4 s. Bare: exit 1, `FileNotFoundError` on the data file. Smallest data file (branch `master` and `main`): exit 1, `ValueError: shown (1) exceeds total (0)` from `excluded_count` (T17) |
| M11 | closure on a scratch map with `explain-wave-5` = wave 4's 24 and `gen-goals-page` | RUN | "0 gaps", exit 0. With `scripts/goals-page-conventions.md` added to the component's files and the file absent: "REFUSED … does not exist" (T1) |
| M12 | the place of the page in the server and the runner | READ | `SERVED_ROOT_PAGES` and `generated_page` in `scripts/explainer-serve.py` hold three pages, not `goals`; `REGENERABLE`, `PAGE_SOURCES`, `make_own_root`, the docstring of `mark_pages` and the suite literal `_home_lit` in `scripts/regen-pages.py`; the goals generator has a constant `DEFAULT_OUT` and no `--print-out` |
| M13 | mutation lists | RUN | counts in `scripts/mutations/expected_mutations.py`: `gen-goals-page` 53, `explainer-serve` 336, `regen-pages` 103, `check-explain-waves` 437. Prices in `scripts/sweep-costs.json`: 0.35 s, 83.0 s, 11.7 s, 27.0 s. `scripts/sweep-growth.jsonl` has 519 lines. Every script this plan edits has a list and is in the pinned list of `scripts/check-plan-code.py` |
| M14 | `python3 scripts/sweep-costs.py --fit` | RUN | "FITS — schedule … 8005 s against a 8280 s budget … 3% to spare"; "FITS — other … 4032 s against a 4080 s budget … 1% to spare". The tighter line has 48 s left |
| M15 | pins of wave 4 | READ | steps `shipping subset explain-wave-4 is closed (W4-1)` and `explain wave-4 targets that must hold (W4-2)` of job `verify-2` in `.github/workflows/ci.yml`; W4-2 has `timeout-minutes: 12` from T = 357 s |
| M16 | suites listed by case name | READ | `W3_SUITE_LISTS` in the instrument lists every case of `scripts/check-anchors.py` and `scripts/check-features.py` by name. Wave 4 holds counts only (`WAVE4_BASE_COUNTS`) |
| M17 | the widened `ANCHOR_CLAIM` (Task 3) against today's, in a scratch copy, over this repository's 247 specs, plans and records | RUN | the same claims in every document; no document has the form without backticks. Unchanged: `check-anchors.py` exit 0 (96 headers, 18 nodes) and its suite 40/40; `check-goal-status.py` exit 0; the suites of `gen-goals-page.py` 118/118, `check-features.py` 167/167 and `gen-features-page.py` 138/138; `check-features.py` exit 0; every mutation anchor resolves. **One difference:** the suite of `check-goal-status.py` is 34/35, its case "#731 identity" red, until its own literal copy of the pattern moves too; then 35/35 |
| M18 | the two nearly right headers of R10, today's pattern and the widened one | RUN | no backticks: found by the widened one only. No `ADR:` part: found by both. The five prose lines of Task 3's suite case are a claim in neither |
| M19 | `written_by_run` under `fetch_under_root` (Task 1), in a scratch copy | RUN | `w2-page-under-project-root`, `w4-missing-input-R1` and `w4-main-page` are MET before and after. An old page with a generator that writes nothing: MET before, NOT MET after |
| M20 | git 2.43.0 (Ubuntu 24.04, Python 3.12.3, in a container) against git 2.49.0: a world with the smallest data file, a spec, a plan and a record for one node, and commits with numbers | RUN | the backlog, features and goals pages exit 0 in both. The goals page is the same but for the line with the build time. The suite gives the same answer in both, 116/118 (two cases read our data file, M10). This is today's generator; no task adds a git command it does not already run |
| M21 | `thread_prs`: two commits of one day with one number, the newer on the plan only; and the change of Task 3, in a scratch copy | RUN | today the card gets the older commit when the spec is read first; with the change, the newer one in either order. Over this repository: 264 pull request numbers on cards, and no pair holds one number with two commits, so nothing changes here |
| M22 | `sweep-costs.py`'s own fit, with the entries of *Prices* added task by task | RUN | the tighter line, of 4080 s: 4045 after Task 1, 4051 after Tasks 2 to 5, and 4059 after Task 6. The schedule's line ends at 8059 of 8280 s. Seven entries fewer give the same six numbers. An earlier simulation ended at 4054: how the entries fall into shards moves the line by a few seconds. It fits; entries that other branches add are not in it |
| M23 | `/goals` served here, before and after `goals` joins `SERVED_ROOT_PAGES`, the variable unset | RUN by the plan's review (round 1, Claude half), not again | 200 both times, the same 133,135 characters |
| M24 | the two data-file cases in a scratch generator, mended as Task 6 says | RUN | here: 118/118. A used world made by hand, with a root and two `depends` rows of its own: 118/118. Bare, and the smallest data file: both NOT RUN by name (the suite then still ends at M10's `ValueError`). Roots but no `depends`: only the relation's case NOT RUN. With the backlog line not rendered the relation's case is red, here and in the used world; with the relation not collected, red in the used world (not tried here). The other case names no node of ours; it is red when roots are not read |
| M25 | `SHARD_CEILING` at 156, in a scratch copy | RUN | the suite of `ci-capacity.py` 1176/1182 until the table and the suite's row 9 cases say 158 (and 157 and 159 beside it), then 1182/1182; then `check-plan-code.py --anchors .` refuses until the list's case name follows; then exit 0. `sweep-costs.py --fit` and its suite pass, and so do the 117 steps of `pre-ci-gates.py` that could be judged in the copy. Not judged: the suite of `check-plan-code.py` whole (808/811, its three red cases want `node_modules`), and the steps only CI runs |
| M26 | Task 5's link rule with the topic pages in its list, in a scratch copy with one topic page whose subject is a node | RUN | the topic page in the page root: its link stays, and W8 names the three generated pages only. Not in the page root: its name without a link, and W8 names it too. `subject_pages` called inside `only_pages` adds the false note "its file name is not one an explain-page link takes"; called before it, no note. The suite was not run on this form; round 3's review ran it on the link rule without the topic pages: 118/118 |
| M27 | Task 5's chip for a backlog row that exists while the backlog page is absent, in a scratch copy | RUN | plain text, no title; a missing row keeps "no such backlog row" with the backlog page present and absent |
| M28 | `status_line` (Task 3) in a scratch `page_markup.py`, with `parse_status` using it | RUN | the suite 340/340, `check-goal-status.py`'s 35/35, every mutation anchor still resolves. For `**Status:** Draft` it gives that whole line; for no status line, nothing |
| M29 | the old page of `w5-here-unchanged` | RUN | `scripts/` unpacked alone elsewhere: exit 2, it looks for `docs/` beside itself. A clone at today's commit whose `scripts/` is replaced by the whole folder of an older commit (`71b7b3274`): exit 0, and the page differs from today's in the line with the build time only |
| M30 | this repository's page with one more spec whose header has no backticks; and a project with no commit | RUN | the count of documents that "declare no anchor" goes from 140 to 141, which W6 forbids. `unknown` stands twice in the top line and once on each card; the bar every page shares says `commit UNKNOWN (git exited 128)` |

**Not run, and what rests on it.** (a) Used worlds: spec rows T10, T11, T12, T16 (R4, R5, R7, R10, R11), T19 and T24
are CARRIED. (b) No mutation was run for this plan, and the only served run is M23's.

## Global Constraints

- **One rule, one place.** No task writes a second page-root rule, first-page rule, link rule, NOT RUN mechanism
  (`not_run` and `not_run_names` in `scripts/fixture_git.py` are the one) or header reader (`anchor_claims` in
  `scripts/check-anchors.py`, which the generator already loads through `_check_anchors`). A task that finds it
  needs one stops and reports.
- **Nothing changes here** beyond spec G8's list. Each task that edits the generator builds this repository's page
  before and after, into one scratch page root, and quotes the diff in its pull request.
- **The runner stays unshipped** and agrees: every place in `scripts/regen-pages.py` that names the goals page's
  folder changes in Task 2 and in no other task.
- **No port 7391, no real home.** A served observation takes a port from `free_port` of the instrument; every run
  of a generator in a suite or a world has a scratch home.
- **Suites listed by case name (M16).** Task 3 edits `scripts/check-anchors.py` and adds a case to its suite, so it
  updates `W3_SUITE_LISTS` in the same commit: PR #837 went red in `verify-2` for want of that. No other task edits
  that script, and none edits `scripts/check-features.py`; a task that finds it must, does the same. Wave 5 adds one
  such list of its own, `W5_DATA_CASES` (Task 6), and Task 6 is its only writer.
- **References.** `backlog #N` and `PR #N`, never a bare number, in every file a task writes, shipped text included.
- **Spend log.** Each task appends its measured agent minutes to a new section `Wave 5 (goals page)` of
  `docs/marketplace/spend-log.md`, in the form of the wave 4 section.
- **Anchors of old mutations.** Task 2 changes the line `SERVED_ROOT_PAGES = …`, which anchors entries in
  `scripts/mutations/explainer-serve.json` and `scripts/mutations/regen-pages.json`; they are re-bound there.

### What every new mutation entry updates

| When | What moves, in the same pull request |
|---|---|
| any new entry in `scripts/mutations/<script>.json` | that script's exact count in `scripts/mutations/expected_mutations.py` (today's counts: M13) |
| any task that adds entries | commit the entries first: `python3 scripts/check-sweep-growth.py` reads committed files only. Then one line in `scripts/sweep-growth.jsonl`, in a second commit: the date, the branch as `subject`, the seconds that check names, a reason. Run it again. The price behind the seconds is read from `scripts/sweep-costs.json`, key `targets`, and not edited |
| any task that adds entries | `python3 scripts/sweep-costs.py --fit`, run after `master` is merged in; its last two lines are quoted in the pull request. If either says the sweep no longer fits, see *Points reported*, point 1 |
| a mutation whose anchor line a task moved | the entry is re-bound and keeps its name and place; it moves no count. Then `python3 scripts/check-plan-code.py --anchors .` |
| a new mutation TARGET | not in this plan: every script it edits has a list (M13). `scripts/goals-page-conventions.md` is text and gets none. A task that finds it needs one stops and reports |

Locally a task runs only its own new entries (`python3 scripts/check-plan-code.py --mutate . --only <script>` is
refused past ten minutes, and that refusal is the scope rule); the whole sweep is CI's.

### Wiring pins

Each is a step of job `verify-2` in `.github/workflows/ci.yml`, beside wave 4's. The task that adds one adds a
suite case of the instrument that fails when the whole command string is absent (`pin_red`).

| Pin | Step | Added by |
|---|---|---|
| W5-1 | `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-5`, named `shipping subset explain-wave-5 is closed (W5-1)` | Task 1 |
| W5-2 | `python3 scripts/check-explain-waves.py --wave 5 --run --require <list>`, named `explain wave-5 targets that must hold (W5-2)` | Task 1 adds it with its own targets; Tasks 2 to 6 grow the list |

`pin_red` compares the whole command, so a task that grows the list in `ci.yml` grows `WAVE5_REQUIRED` in the same
commit. A target that reads MET outside the list exits 1 (the ratchet wave 4 has). The cap rule of wave 4 holds:
each task that grows the list reads the step's duration `T` from its own pull request's CI run and sets
`timeout-minutes` to 1.25 × `T` + 240 s, rounded up. `T` for wave 5 is NOT MEASURED; Task 1 starts at wave 4's 12
minutes.

### The per-task footer

Every task ends with: the suite of each script it edited, run and quoted; the checks of *Before every push*; the
bookkeeping; the spend-log line; a dual review (round 1 both halves, later rounds alternating, the round cap of
`docs/review-method.md` §0 Q4c). Review ids: `explain-w5-task<N>-r<k>-claude`, `-codex`, `-coordinator`. A task is
reviewed on its own commits, also where two tasks share a pull request.

### A target rule, and its cases

Every target is a `Target(id, fetch, rule)` of `WAVE5_TARGETS`. Its rule gets a suite case of the instrument that
shows it MET once, on an observation written by hand, and NOT MET for each clause of its FAILS IF broken alone. A
task's case table lists those clauses; it does not list the MET case again.

## The words

The one place for every new or changed text. `<…>` is filled in at run time. A task that must change a word changes
it here first, in the same commit. Rows W1 and W3 are lines of the build output, ending the run with the exit code
given; W8 and W9 are build output too; the others are on the page, and W6 is on both.

| Row | When | Words |
|---|---|---|
| W1 | `docs/features.md`, `docs/goal-threads.md` or `scripts/gen-backlog-page.py` is missing (R1, R2) | exit 2: `CANNOT RUN — <each missing path, comma separated> is missing. Treat this as NOT RUN.` The data file is never named: absent, it means empty |
| W2 | a project with no commit (R12) | the page says `no commit yet`, whole, where it said `unknown`, in three places: the commit and the day in the top line, and the commit on each card, which cuts a commit to eight characters but not these words. Only where git itself says that the branch has no commit (`git rev-parse -q --verify HEAD` exits 1): where git does not answer, or not in 20 seconds, the place whose question it was says `unknown`. With a damaged commit git can still name the commit and not its day: then the day alone is `unknown`. The bar every page shares is not one of them (M30) |
| W3 | `git` is not on the path (R9) | exit 2: `CANNOT RUN — git is not on the path. Treat this as NOT RUN.` No traceback |
| W4 | a node's `adrs:` names a record with no file (R7) | on the card: `ADR-<number> · no such record in docs/adr` |
| W5 | a status line the page cannot read (R11) | on the card, in place of "no status declared": `status line not understood: <the line's text>`, the whole line as `status_line` (Task 3) gives it |
| W6 | a header `anchor_claims` finds and `parse_header` does not read (R10) | build output, one line for each: `header not read: <path>`. On the page, under the cards: a list headed `Header not read`, one path a line. Such a spec or plan is not in the page's count of documents that declare no anchor |
| W7 | a pair with no commit subject ending in `(#N)` | `git shows no commit of these documents whose subject ends in (#N)` where the card said `no pull requests` |
| W8 | a page named in a link is not in the page root | build output: `not linked, no such page in <page root>: <names>`, the line the features page prints; the link is left out. A topic page is such a page too: then the card shows its name without a link |
| W11 | a backlog number that is not a link | the title `no such backlog row` only when `missing_row` finds the row missing; else the number is plain text, as `key_html` does it |
| W9 | the features page or the goal tree is in the page root and holds no link to `/goals#` | build output: `built before this page, build again to link to it: <names>` |
| W10 | the footer and the standfirst (cut F) | no "716", no ADR number, no path of a decision record, no "Enforced by". What stays: the counts the run made, and the names of the standard places spec G4 lists |

## Review Focus

1. A world or start state that a target leaves out (the most frequent finding of the spec's review).
2. A fact stated in two places (*How to read this plan*).
3. A target that passes with its check skipped: each rule must be NOT MET on an observation with a field missing.
4. A change to what this repository's page says or where it is written, beyond spec G8's list.
5. A second copy of a rule that *Architecture* says has one owner.

## Slice map

| Task | Needs first | Scripts it edits | May share a pull request with |
|---|---|---|---|
| 1 | nothing | the instrument | no other: every later task builds on its world |
| 2 | 1, merged | the goals generator, the server, the runner, the instrument | 3 |
| 3 | 2, built and reviewed | the goals generator, `page_markup.py`, `check-anchors.py`, `check-goal-status.py`, the instrument | 2 |
| 4 | 3, merged | the instrument (and the new text page) | no other: its review reads two worlds and the page |
| 5 | 4, merged | the goals generator, the instrument | 6 |
| 6 | 5, built and reviewed | the goals generator, the instrument | 5 |
| 7 | 6, merged, and its CI | none | no other |

**In series.** Every build task adds targets to `scripts/check-explain-waves.py` and ids to `WAVE5_REQUIRED` and
`ci.yml`, and Tasks 2, 3, 5 and 6 edit `scripts/gen-goals-page.py`. So no two build tasks share no script, and none
is built beside another. **One piece can start early:** the text of `scripts/goals-page-conventions.md` (Task 4's
first three steps) reads only *The words* and the spec, so it may be written while Tasks 2 and 3 are in review or
in CI; its world and targets wait for Task 3.

**Pull requests.** One pull request's CI takes about three hours. Seven alone are about 21 hours of CI; sharing as
the table allows makes five (1; 2 with 3; 4; 5 with 6; 7), about 15 hours. Two tasks share one only when each has
converged in its own review before the push; the wave 4 pull request that joined ten tasks took eight joint rounds,
and no review is joined here.

## File map

| File | Tasks |
|---|---|
| `docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md` | 1 |
| `docs/marketplace/components.json` | 1 (the subset), 4 (the conventions page joins the component's files) |
| `.github/workflows/ci.yml` | 1 to 6 |
| `scripts/check-explain-waves.py`, `scripts/mutations/check-explain-waves.json` | 1 to 6 |
| `scripts/gen-goals-page.py`, `scripts/mutations/gen-goals-page.json` | 2, 3, 5, 6 |
| `scripts/explainer-serve.py`, `scripts/regen-pages.py`, and their lists | 2 |
| `scripts/check-anchors.py` and its list, `scripts/check-goal-status.py` and `scripts/page_markup.py` (and their lists, if an anchor moves) | 3 |
| `scripts/goals-page-conventions.md` (new) | 4 |
| `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl` | every task that adds an entry |
| `docs/backlog.md` | 1 (row 1150 closed, one row filed), 7 (row 1147) |
| `docs/marketplace/wave-5-acceptance.md` (new), `docs/marketplace/spend-log.md`, `docs/roadmap-to-launch.md` | 7 (the spend log: every task) |

## Prices, stated before any work

**Two numbers.** The spec argues **about 14 hours**: five tasks at wave 4's recorded 163 minutes a build task (spec
§6, which also says what that rate leaves out). This plan has **six build tasks and the record: about 16.6 hours**,
6 × 163 minutes = 16.3 hours, and 0.3 hours for Task 7, the price the wave 4 plan gave its own record. The sixth
build task is the spec's fourth, split: the conventions page must exist before the used worlds, and the words it
quotes must be built before it, so "our words" (Task 3) and "the conventions page and the worlds" (Task 4) cannot
be one task. That the plan passes the spec's figure by 2.6 hours is point 2 of *Points reported*.

**No split by task is argued.** 163 is the recorded all-in rate of a build task: 1,957 minutes of builds, reviews and
folds, divided by 12 build tasks (spec §6). It is not the length of a build run, and a per-task
split would be invented. Each build task is priced 163 minutes; Task 7, 18.

| Task | Minutes | New entries (estimate, INFERRED) | Sweep seconds |
|---|---|---|---|
| 1 | 163 | instrument 8 | 216 |
| 2 | 163 | generator 8, server 2, runner 1, instrument 12 | 505 |
| 3 | 163 | generator 11, instrument 6, `check-anchors` 2 | 166 |
| 4 | 163 | instrument 10 | 270 |
| 5 | 163 | generator 11, instrument 17 | 463 |
| 6 | 163 | generator 5, instrument 11 | 299 |
| 7 | 18 | none | 0 |
| | **996** (16.6 hours) | **104**: instrument 64, generator 35, server 2, runner 1, `check-anchors` 2 | **1919** |

The entries are one for each check a task's code makes; one check can answer several of a table's NOT MET cases. The
seconds are entries × the prices of M13 (`check-anchors`: 0.09 s). The exact numbers are the ones each task writes. CI hours are not agent hours and are in *Slice map*.

---

## The tasks

### Task 1: The spec's corrections, the subset, the world and the two pins

Cut A. Also backlog #1150, and the row spec §5 leaves for the plan to file.

**Files:** the spec; `docs/marketplace/components.json`; `.github/workflows/ci.yml`;
`scripts/check-explain-waves.py` and its list; `docs/backlog.md`; the bookkeeping files.

**Interfaces:**
- Consumes: `wave4_world`, `subset_files`, `fetch_under_root`, `w4_page_run`, `pin_red`, `Target`, `Wave` and
  `WAVES` of the instrument, as they are at `265aef0df`.
- Produces: the subset `explain-wave-5`; `WAVE5_SUBSET`, `WAVE5_COMPONENTS`, `WAVE5_BASE` (the commit of
  `origin/master` this task starts from, a literal), `WAVE5_TARGETS`, `WAVE5_REQUIRED`, `W5_1`, `W5_2`;
  `wave4_world` with a parameter for the wave, default 4 (today it hands `new_project` the literal 4); `wave5_world(ctx, name, *, data=None, root="absent")`, which builds bare (`data=None`) or bare
  with the smallest data file (`data="min"`, written after the world's commit, so it is not committed), with the page
  root absent, empty or full; `written_by_run(folder, run, named)`, which notes the bytes and the time of every file
  under `folder`, runs, finds the page with `named`, and returns what `_page_age_faults` judges; the target
  `w5-closure`. `w4_page_run` stays as it is: the two share only that judgement.

| Case | Input | Expected |
|---|---|---|
| closure | the repository's map | `w5-closure` MET |
| … NOT MET, each alone | the closure command exits 1; it exits 0 and does not print "0 gaps"; the closed 24 of wave 4, without `gen-goals-page`; a closed superset of 26; 25 members, one of them another component | NOT MET, naming the gap or the member |
| the smallest data file | `wave5_world(data="min")` | the file is there and `git status` lists it as not committed; the world is wave 5's |
| old page taken for new | a generator that only prints the line, an earlier page at the path; the same with a page whose time was set back | `fetch_under_root`'s rule is NOT MET (backlog #1150's own fails-if) |
| new page | a generator that writes, from each start state | written, both times |
| the pins | `ci.yml` without the whole W5-1 or W5-2 command | the instrument's suite case is red |

- [x] Write the six rows of spec §9 into the text of §1 and §3 they correct, and add to §9 one column that names the place each was written. Change no other sentence. In §5, the row for branch `main` and old git already holds this plan's result.
- [x] Add the subset and pin W5-1. Run the closure (M11 says what to expect).
- [x] Write the cases above, watch each fail, then write `wave5_world` on `wave4_world`, and `written_by_run`.
- [x] Make `fetch_under_root` use `written_by_run`, and its rule `_page_age_faults`. The suite cases that hand this rule an observation written by hand gain its three fields and keep their expected values. Then run the real targets, one at a time: `--wave 2 --run --require w2-page-under-project-root --only w2-page-under-project-root`, and the same for `w4-missing-input-R1` and `w4-main-page` of wave 4. M19 says what to expect.
- [x] Add `w5-closure`, `WAVE5_REQUIRED` with it, `WAVES[5]`, and pin W5-2.
- [x] In `docs/backlog.md`: close row 1150 with this pull request; file one row for the last line every page generator prints, which names port 7391 (spec §5, row 4), with the area of row 1147. Run `python3 scripts/gen-backlog-page.py --self-test`.
- [x] Footer. Commit: `Explain wave 5 Task 1: the subset holds the goals generator, and an old page is no longer taken for a new one (backlog #1147, backlog #1150)`.

**FAILS IF** `w5-closure` is MET for members other than the 25; or a target of waves 2 to 4 changes its answer, with
one exception, the one backlog #1150 asks for: an old page taken for a new one goes from MET to NOT MET; or the spec
changes outside the six corrected sentences and §9's new column.

### Task 2: The plain command builds the page in the page root, with no data file

Cuts B, C, D and E. Done items G2, G5's third clause, G6 rows R1 to R3 (the behaviour; their targets are Task 5's).

**Files:** `scripts/gen-goals-page.py`, `scripts/explainer-serve.py`, `scripts/regen-pages.py`, their three lists;
the instrument and its list; `ci.yml`; the bookkeeping files.

**Interfaces:**
- Consumes: `wave5_world`, `written_by_run`, `WAVE5_REQUIRED` (Task 1); `served_root` and `seed_retry` of
  `scripts/brief-compose.py`; `default_out`, `_seed_retry` and `write_page` of `scripts/gen-features-page.py`, as
  the model to follow, but for one point: a compose that fails writes nothing and exits other than 0, where the
  features page writes a page without its question box.
- Produces: in the generator `default_out()`, the flag `--print-out`, `_seed_retry` and `write_page`, and no
  constant `DEFAULT_OUT`; an absent data file read as empty; the words of row W1; `goals` in `SERVED_ROOT_PAGES`;
  `w5_page_run(project, argv)`, which runs the generator in a world and returns the exit code, the output, the
  cards (`w5_cards(html)`: a list, one entry for each card in the page's order, with the fields of spec §1's goals
  column, so a second card of one node is seen; the topic page's field is the address its link goes to, and empty
  when the name has no link), the new files under the home folder and the count of question
  boxes; the targets `w5-plain-builds`, `w5-smallest-data-file`, `w5-print-out`. `w5_page_run` gives `written_by_run` the
  folder `project.tree.parent`, which for a project of `wave5_world` holds both the home (`world/home`) and the project
  (`tree`), and not the home for a copy by `w4_copy`.

| Case | Input | Expected |
|---|---|---|
| `w5-plain-builds` | bare, five runs: page root absent; empty; empty but for an earlier goals page; full with none; full with an earlier one | each: exit 0, the page written by this run, exactly one card for each node with its name, no new file under home, one question box |
| … NOT MET, each alone | exit 1; no page; an earlier page taken for a new one; a card missing; a second card for one node; a card for no node; a card with another node's name; a file under home; two question boxes, and none; one of the five runs left out | NOT MET, naming the run and the clause |
| `w5-smallest-data-file` | smallest data file, page root full, both start states | the same predicates, and cards equal to those of bare with a full page root (spec §9, CX4-5) |
| … NOT MET, each alone | each predicate of the row above it, by the same rule; one card that differs from bare's; no data file in the world | NOT MET, naming the clause |
| `w5-print-out` | bare: `--print-out` with the variable set, and unset; then the plain command, the variable unset and a scratch home | the page root's `goals.html`; `<home>/explainers/goals.html`, the file written before the wave; the plain run exits 0, writes the page at that path, and the only other new file under the home and the world is its fragment beside it |
| … NOT MET, each alone | another path printed, set and unset; a plain run that writes another file than the one printed; one more new file; an earlier page taken for a new one | NOT MET, naming the path |
| generator suite | no data file; a data file with only the two keys | builds as empty; builds (the backlog page's refusal of that file is the backlog page's, unchanged) |
| generator suite | `docs/features.md` absent; the threads file absent; both | the words of W1, exit 2, no file written or changed |
| generator suite | a compose that fails after the private folder is made | no `goals.html` and no fragment where there was none; an earlier one byte for byte |
| server suite | a failed rebuild of the goals page, the variable set | the record lies beside the page in the page root and `/_stale` answers `failed` for it (G5, third clause) |
| runner suite | `--print-out` of each generator, the variable unset | four answers under `<home>/explainers`; `make_own_root` makes the root for the goals generator too |

- [x] Write the generator's cases, watch them fail, then build: `default_out()`, `--print-out`, the private folder and `_seed_retry` as the features page has them, the data file optional, the refusal of W1.
- [x] Server and runner: the set, then every case and comment that used `goals` as the page *not* under the page root. Four regenerable pages are now under it, so such a case takes a page name no generator owns. Re-bind the entries *Global Constraints* names.
- [x] Add the three targets, their rule cases, and their ids to `WAVE5_REQUIRED` and W5-2.
- [x] Build this repository's page before and after into one scratch page root; the diff must be empty in this task but for the line with the commit and the build time. The old generator needs `--out` to write there.
- [x] Footer. Commit: `Explain wave 5 Task 2: the plain command builds the goals page in the page root, with no data file (backlog #1147)`.

**FAILS IF** with the variable unset this repository's page is written to another file than before; or the
generator holds its own copy of the page-root or first-page rule; or a refusal or a failed compose leaves or
changes a file; or `/goals` served here stops answering 200 (M23).

### Task 3: The words on the page

Cuts F and H's page half, and the notes of G6 rows R7, R10, R11 and R12 (the behaviour; their targets are Task 5's).

**Files:** `scripts/gen-goals-page.py` and its list; `scripts/check-anchors.py` and its list (`ANCHOR_CLAIM`,
`anchor_claims`, one suite case, the docstring that describes the pattern); `scripts/page_markup.py`
(`status_line`, one suite case) and its list, where the entries on the moved lines are re-bound; `scripts/check-goal-status.py`
(`_MASTER_CLAIM` and `_master_slug`, its independent copy of the pattern, and the comment there) and its list if an
anchor moves; the instrument (`W3_SUITE_LISTS`: the new case's name and the count) and its list; `ci.yml`; the
bookkeeping files.

**Interfaces:**
- Consumes: `w5_page_run`, `wave5_world`, `WAVE5_REQUIRED`; `anchor_claims` of `scripts/check-anchors.py` through
  the generator's `_check_anchors`; the generator's status parser (`_load_status_parser`); `prs_from_log` and
  `thread_prs` of the generator.
- Produces: the words of rows W2, W4, W5, W6, W7 and W10 on the page and in the build output; the target
  `w5-page-words`, whose rule takes a page, the list of decision records the world holds and the instrument's own
  counts of that world. In `check-anchors.py` a claim is a slug in backticks, as today, **or a bare slug that
  `— **ADR:**` follows on its line**:
  ``\*\*Anchor:\*\*(?:\s*`([^`]+)`|[ \t]*([a-z0-9-]+)(?=[ \t]*—[ \t]*\*\*ADR:\*\*))``; `anchor_claims` takes the
  group that matched. `thread_prs` keeps, for one number, the record of the **newest commit over all
  documents of the pair**; today it keeps the first document's. `%as` is a day, so the log line gains the commit time
  (`%ct`), and the suite's log lines and records written by hand gain that field. `%ct` is in whole seconds, so every
  world with a history sets `GIT_COMMITTER_DATE` (`scripts/fixture_git.py` allows it), each commit at least one second
  after the one before. `status_line(text)` in `page_markup.py` is the one read of a document's status line:
  `parse_status` takes its value from it and W5 its text (M28).

| Case | Input | Expected |
|---|---|---|
| `w5-page-words` | the bare page | no ADR number or record path the world has no file for, no "Enforced by"; every count of nodes, documents or files on the page equals the one the instrument counts in the world, where a spec or plan under "Header not read" is not one that declares no anchor |
| … NOT MET, each alone | a page with "716 files"; with another fixed count ("12 files"); with one of its own counts off by one; with none of its counts readable; with `ADR-0016` and no such file; with the record's path; with "Enforced by" | NOT MET, naming the word or the count |
| … still MET | a page that names a record the world does hold; the standard places of spec G4 | MET |
| `check-anchors` suite | the two forms of R10; a right header; five prose lines: `**Anchor:** the — page explains the design.`, `**Anchor:** none`, `**Anchor:** the page`, `**Anchor:** none.`, and `**Anchor:** word` at a line end with text on the next line | for the first two a claim that is not well formed; for the third one that is well formed; none for each prose line |
| generator suite, W4 | `adrs:` names one record with a file and one without | the second says the words of W4; the first as today |
| generator suite, W5 | `**Status:** Draft`; no status line; a status line the parser reads | W5 with the whole line; "no status declared"; the state, as today |
| generator suite, W6 | a header with no backticks; one with no `ADR:` part; a right one; a document with no header | the first two in the build output and the page's list; the other two in neither; only the last is in the count of documents that declare no anchor |
| generator suite, W7 | a pair with no numbered commit; one where two commits of one day have one number, the older on spec and plan, the newer on the plan only | W7; the number once, with the newer commit's words (spec §9, CX4-4) |
| generator suite, W2 | no commit; a commit that git cannot read | in the page's visible text, each of the three places says the whole words and none says "unknown" (not read over the HTML: the style sheet holds `.tag.unknown`); with a commit and a git that exits 128, each says "unknown" and none says the words |

- [x] First widen the pattern in its owner and move `check-goal-status.py`'s copy with it. Run `anchor_claims` on both nearly right headers of R10 in a scratch file, and the checks and suites of M17. If **either** form is not found, or a verdict of M17 differs, stop and report: no second reader is written.
- [x] Write the cases, watch them fail, build each row of *The words*. A note needs a style rule only if the page has none that fits; spec G8 allows those rules.
- [x] Add `w5-page-words` (bare; Task 4 adds used 1), its rule cases and its id to the list and W5-2.
- [x] Build this repository's page before and after; every changed line is one of spec G8's kinds, and the pull request quotes them.
- [x] Footer. Commit: `Explain wave 5 Task 3: the goals page says what it could not read, and none of our own words (backlog #1147)`.

**FAILS IF** the page names a count that the run did not make; or a header that is read is also listed as not read;
or a changed line of this repository's page is outside spec G8's list.

### Task 4: The conventions page, and the two used worlds

Cut G. Done items G3a and G3b, and G4 in used 1.

**Files:** `scripts/goals-page-conventions.md` (new); `docs/marketplace/components.json`; the instrument and its
list; `ci.yml`; the bookkeeping files. No generator is edited: a card that differs is reported, not patched here.

**Interfaces:**
- Consumes: `w5_page_run`, `w5_cards`, `wave5_world`, `WAVE5_REQUIRED`; the rule of `w5-page-words`; the words of
  rows W4 to W7, now built.
- Produces: the conventions page, a file of component `gen-goals-page`; `w5_examples(text)`, which reads the page's
  examples (each a fenced block under a comment line that names its world, its path and the subject of its
  commit, or that it is not committed); `w5_used_world(ctx, n)`, which builds used 1 or used 2 from `w5_examples` and from nothing else:
  commits are made in the order their subjects first stand in the page, files with one subject are one commit, and the
  topic page is committed while the data file is not (as the smallest one in Task 1);
  `W5_CARDS`, a literal that holds, for each node of each used world, what spec §1's goals column says its
  documents give; the targets `w5-conventions`, `w5-cards-used-1`, `w5-cards-used-2`, `w5-coverage`; used 1 added
  to `w5-page-words`.

| Case | Input | Expected |
|---|---|---|
| `w5-conventions` | the shipped page, in the world | it is there; every row of the goals column but the last has an example; it quotes the words of W5, W6 and W7 as the run prints them; it says what the pull request line counts, and that of several commits with one number the newest counts (spec §9, CX4-4); each used world holds the shipped files, the templates and its examples, and no other file |
| … NOT MET, each alone | the file absent; a row with no example; the words of W5, of W6 and of W7 changed in the page only; each of the two sentences on the pull request line removed; a used world with a file that is no example | NOT MET, naming the row or the file |
| `w5-cards-used-1`, `-2` | each world, page root full | each card equals `W5_CARDS` in every row; a missing side says "no spec" or "no plan"; the shared pull request is on both cards with the N that counts both |
| … NOT MET, each alone | each row of the column with another value; "no spec" and "no plan" left out; the shared pull request on one card only; its N one lower; a value its own node's inputs do not give (spec §9, CX4-1); the topic page named without its link; a node with documents shown as "a name only"; a milestone with another class (CX4-3) | NOT MET, naming the node and the row |
| `w5-coverage` | `W5_CARDS` | every value and state of the column is on a card of one world; the worlds differ in every row but the last |
| … NOT MET, each alone | a `W5_CARDS` whose two worlds agree in one row; one with a state no card shows | NOT MET, naming the row or the state |
| `w5-page-words`, used 1 | the page of used 1 | MET: its records have files |

- [ ] Write the page: for each row of the column, what to write and a worked example; the smallest data file, and one with `roots` and `depends`; what W5 and W6 look like; that the pull request line counts commit subjects ending in `(#N)`, each number once, and not merges (backlog #1149); and, as a second sentence, which commit counts when several have one number. Form: as `scripts/goal-tree-conventions.md`.
- [ ] Add the file to the component in `docs/marketplace/components.json`; run the closure (M11: it refuses until the file exists).
- [ ] Write `W5_CARDS` from the spec's column and the examples, by hand, before running the generator on them.
- [ ] Write the cases, watch them fail, write `w5_examples` and `w5_used_world`, add the targets, the list, W5-2.
- [ ] Footer. Commit: `Explain wave 5 Task 4: a shipped page says how to write what the goals page reads, and two worlds built from it show every card (backlog #1147)`.

**FAILS IF** a used world holds a file that is not an example of the page; or `W5_CARDS` was filled from the
generator's output.

### Task 5: Every refusal is named, and every link leads somewhere

Cuts H and I. Done items G5 (first and second clause) and G6.

**Files:** `scripts/gen-goals-page.py` and its list; the instrument and its list; `ci.yml`; the bookkeeping files.

**Interfaces:**
- Consumes: `w5_used_world`, `wave5_world`, `written_by_run`, `w5_page_run`, `WAVE5_REQUIRED`; `only_pages`,
  `page_absent` and `key_link` of `scripts/page_markup.py`; `pages_beside` of `scripts/gen-features-page.py`;
  `missing_row` and `subject_pages` of `scripts/page_markup.py` (the second finds the topic pages); the
  trial server of wave 4's served target, with `free_port`.
- Produces: the words of rows W3, W8, W9 and W11; `W5_ROWS`, one entry for each row R1 to R13 of spec G6 (the world it
  starts from, what is broken, the exit code, the words by their row of *The words* or the text spec G6 gives "as
  today"); `w5_row_rule`; the targets `w5-missing-input-R1` to `w5-missing-input-R13`, `w5-served-alone`,
  `w5-links-full`.

| Case | Input | Expected |
|---|---|---|
| `w5-missing-input-R<n>` | row n of `W5_ROWS`; R10 twice, no backticks and no `ADR:` part | the row's exit code and words; R10's words in both forms, in the output and on the page |
| … NOT MET, per row, each alone | another exit code; the words absent (R10: in one form only, or in one place only); R9 with a traceback; for a row that builds, a page not of this run; for a refusing row, a byte of an earlier `goals.html` or fragment changed, or either file left where there was none | NOT MET, naming the row and the clause |
| start states | a refusing row | observed from both; R13 once, its earlier page in the project's own `docs/explainers` staying as it was (spec §9, CX4-2). NOT MET when one start state was not observed, and when R13's earlier page changed |
| generator suite, W3 | a path with no `git` | exit 2, the words of W3, no traceback, nothing written |
| generator suite, W8 | a topic page in the page root; one that is not there | its link stays, and W8 does not name it; its name without a link, and W8 names it. No note on its file name, both times |
| generator suite, W11 | no backlog page in the page root: a row that exists, a row that does not | plain text with no title; the title |
| `w5-served-alone` | used 1, page root holding only its topic page, then the goals page; served | `/goals` 200; no link to a page not in the page root (a `/src/` link is to a file, which the server answers, and is not counted); the topic page's link stays and answers 200; no title "no such backlog row" on a row that exists; the build prints W8 with all those names |
| … NOT MET, each alone | 404; one link to `/features#…` left in, one to `/goal-tree#…`, one to `/backlog-table`; W8 absent; W8 missing one name; the topic page named without its link; the title on a row that exists | NOT MET, naming the page or the row |
| `w5-links-full` | used 1, page root full, then goals, then the features page and the goal tree again; served | the goals build prints W9 naming both; after the rebuild each node's card on each of the three pages links to `/<other page>#goal-<slug>`; each `depends` row links to `/backlog-table`; every such link answers 200 and its target holds the id |
| … NOT MET, each alone | W9 absent; W9 with one of the two names; one card without its link, on each of the three pages; a `depends` row without its link; a link that answers 404; a target page without the id | NOT MET, naming the page and the node |

- [ ] Write the generator's cases, watch them fail, build W3 (one look for `git` on the path at the start of `main`, before anything is read or written; `commit_words`, built in Task 3, catches a git that cannot be started and answers `unknown`, so it is not the place that ends the run), then the link rule by calling `pages_beside` and `only_pages` as `pages_here` of `scripts/goal-tree.py` does, but with the topic pages in the list beside the generated ones, then W9 and W11. `subject_pages` is called before `only_pages` is entered, for it asks the same link rule (M26); `pages_beside` takes names without `.html`, the list takes a topic page's name with it.
- [ ] Run the closure: the generator now loads `scripts/gen-features-page.py`, a member of the subset.
- [ ] Write `W5_ROWS` from spec G6's table, one entry a row, and the rule's cases; add the fifteen targets, the list, W5-2.
- [ ] Build this repository's page before and after into a full page root: no link may be lost.
- [ ] Footer. Commit: `Explain wave 5 Task 5: the goals page names a missing input and links only to pages that are built (backlog #1147)`.

**FAILS IF** the generator holds a third copy of the link rule; or a row of `W5_ROWS` differs from its row of spec
G6; or a refusing row is observed from one start state only, R13 apart.

### Task 6: The suite answers in a new project, and nothing changes here

Done items G7 and G8.

**Files:** `scripts/gen-goals-page.py` and its list; the instrument and its list; `ci.yml`; the bookkeeping files.

**Interfaces:**
- Consumes: `wave5_world`, `w5_used_world`, `WAVE5_BASE`, `WAVE5_REQUIRED`; `not_run` and `not_run_names` of
  `scripts/fixture_git.py`; wave 4's way of running a suite in a copy of this tree (`fetch_w4_suites`).
- Produces: a generator suite in which the two cases that read the project's own data file are NOT RUN by name
  where that file is absent or gives them nothing to read (no roots; for the relation's case, no `depends` row), and
  every other case builds its own world. Where they run, both take what they expect from that file, never from a node
  of this repository: the relation's case gives every node a `depends` row names a document in its own small tree, and
  each card must show the rows the file gives that node. `W5_DATA_CASES`, the names of those two cases; `W5_SUITE_FLOOR = 118`; the targets `w5-suite-new-project`, `w5-suites-here`,
  `w5-here-unchanged`.

| Case | Input | Expected |
|---|---|---|
| `w5-suite-new-project` | the suite in bare, in bare with the smallest data file, in used 1 | bare worlds: exit 0 with every case run, or exit 4 with only cases of `W5_DATA_CASES` NOT RUN; used 1: exit 0, none NOT RUN; no case fails |
| … NOT MET, each alone | exit 1; a traceback; exit 4 with a failed case; a third case NOT RUN; a case NOT RUN in used 1; exit 4 that names no case; one of the three worlds left out | NOT MET, naming the world |
| `w5-suites-here` | the suites of the generator, the server and the runner, in a copy of this tree | each exits 0; the generator's passes at least `W5_SUITE_FLOOR` cases and reports none NOT RUN |
| … NOT MET, each alone | exit 1, of each of the three suites; 117 cases; one NOT RUN here; exit 4 | NOT MET, naming the suite |
| `w5-here-unchanged` | this repository at one commit; the generator of `WAVE5_BASE` (with `--out`) and today's, each into one full page root; the old one runs in a clone at today's commit whose `scripts/` is the whole folder of `WAVE5_BASE`, so its helpers are old too (M29); then served | every differing line is of a kind spec G8 lists; `/goals` answers 200 |
| … NOT MET, each alone | a card's state differs; a link is lost; a line of no listed kind differs; a page root that is not full; both pages by one generator; the old generator beside a helper of today; 404 | NOT MET, quoting the line |

- [ ] Write the three suite runs as cases of the instrument and watch them fail as M10 says. Then mend the suite: a world of its own for the case that needs a spec or plan on disk; `not_run` for the two data-file cases, and the relation's case by the file (M24); no raise outside a case. With the card's backlog line taken out of the generator, that case must be red here and in used 1.
- [ ] Add the three targets, their rule cases, the list, W5-2. The kinds of spec G8 are one literal of patterns, each with the done item that allows it.
- [ ] Read W5-2's duration on this pull request's CI run and set the cap by the rule of *Wiring pins*.
- [ ] Footer. Commit: `Explain wave 5 Task 6: the goals page's suite answers in a new project, and this repository's page is unchanged (backlog #1147)`.

**FAILS IF** a case is NOT RUN in this repository; or the suite here passes fewer than 118 cases; or
`w5-here-unchanged` compares two pages built by one generator.

### Task 7: The acceptance record

**Files:** `docs/marketplace/wave-5-acceptance.md` (new, beside wave 4's); `docs/marketplace/spend-log.md`;
`docs/roadmap-to-launch.md` and `docs/backlog.md` row 1147 (the tick rides here). No script, no list, no pin.

**Interfaces:**
- Consumes: CI's run of W5-2 on the pull request of Task 6, on a commit whose tree is the merged one; the spend
  log's section `Wave 5 (goals page)`.
- Produces: one record naming that commit and run, each target of `WAVE5_REQUIRED` with MET or NOT MET, each pull
  request's mutation sweep run and `check-sweep-growth.py` run with its conclusion, the hours spent beside the
  spec's 14 and this plan's 16.6, and what stays out (spec §5, by reference).

- [ ] When Task 6 has merged, read its W5-2 step on CI's page and write the record from that output. A run that cannot be found is written NOT FOUND and reported.
- [ ] Sum the spend log's section and state the ratio to 16.6 and to 14.
- [ ] Footer, without a suite. Commit: `Explain wave 5 is accepted: the goals page builds in a new project with one command (backlog #1147)`.

**FAILS IF** the record names a target CI's run did not report MET; or it copies a fact that `WAVE5_REQUIRED`, the
spend log or the spec owns where a pointer would do; or this pull request changes a script, a list or a pin.

---

## Every done item, and what shows it

| Done item | Task | Target or case |
|---|---|---|
| G1 | 1 | `w5-closure`; pin W5-1 |
| G2, the three page roots, each existing one from both start states | 2 | `w5-plain-builds` |
| G2, the smallest data file | 2 | `w5-smallest-data-file` |
| G3a | 4 | `w5-conventions` |
| G3b | 4 | `w5-cards-used-1`, `w5-cards-used-2`, `w5-coverage` |
| G4, bare and used 1 | 3, 4 | `w5-page-words` |
| G5, first clause | 5 | `w5-served-alone` |
| G5, second clause | 5 | `w5-links-full` |
| G5, third clause (here) | 2 | the server suite's case of Task 2's table, run by `w5-suites-here` (Task 6) |
| G6, rows R1 to R13 | 5 (behaviour: R1 to R3 Task 2; R7, R10, R11, R12 Task 3; R9 Task 5; the rest as today) | `w5-missing-input-R1` to `-R13`, R10 in both forms |
| G7 | 6 | `w5-suite-new-project` |
| G8, the page and `/goals` | 6 | `w5-here-unchanged` |
| G8, the suite here | 6 | `w5-suites-here` |
| G8, the file written with the variable unset | 2 | `w5-print-out` |
| G8, waves 1 to 4 still MET | none | their own pins in `verify-2`, which every pull request of this plan runs |

## Choices the spec left open, and what this plan chose

| Open point | Choice | Reason |
|---|---|---|
| the shared link function (spec §8) | `pages_beside` with `only_pages`, as the goal tree calls them | it exists; M5 shows `key_link` already obeys it |
| how the generator answers its place | `default_out()` and `--print-out`, no constant | the runner's suite asks every generator that way (M12) |
| six build tasks, not five | spec task 4 split into Tasks 3 and 4 | *Prices* |
| where G6's rows are observed | one target a row, all in Task 5 | used 1 exists only after Task 4; one rule, `w5_row_rule`, as wave 4's |
| backlog #1150 | Task 1, `written_by_run` | the row says one helper can serve it and G2 |
| the port 7391 line | a backlog row, filed by Task 1 | spec §5, row 4 |
| the example format of the conventions page | a fenced block under a comment line naming world, path and commit (Task 4, *Produces*) | a program must build the worlds from the page alone |
| no target for "the mutations grew" | left out | the spec has no such done item; `check-sweep-growth.py` and the counts guard each pull request |

## Points reported

1. **The sweep fits, with little room.** With this plan's 104 entries the tighter line ends at 4059 of 4080 s (M22);
   entries that other branches add come on top. If a task's fit says it no longer fits, the task does what this
   repository has done twice (backlog #1094, 120 to 132; backlog #1134, 132 to 144): it raises `SHARD_CEILING` in
   `scripts/check-plan-code.py` by one wave of 12 jobs, in its own commit, and with it the three places that go red
   (M25): `heavy_jobs_per_heavy_run` in `scripts/ci-capacity.json`, the "row 9" cases of `scripts/ci-capacity.py`, and
   the case name in `scripts/mutations/ci-capacity.json`. Two notes that no check reads move too: the "Why 144"
   comment at the constant, and the two lines of history in `ci.yml`. At 156 shards the line is 3860 s (RUN in the same simulation). It raises no time
   limit and retires no entry. It costs runner time, so the pull request names it.
2. **The plan's hours pass the spec's**, 16.6 against about 14, for the reason in *Prices*. Neither figure holds
   review rounds joined across tasks or the coordinator's work (spec §6).

## Human steps

None before Task 7. In Task 7 a person copies each pull request's run ids from CI's pages into the record and reads
it. Served observations use a trial server on a free port; a real browser is not claimed.

## Before every push

As the wave 4 plan: every `python3 scripts/check-*` step of `ci.yml`, taken from the file, except the mutation
sweep and the instrument's `--wave <n> --run` steps, which only CI runs; `check-review-recorded` for the branch;
`python3 scripts/check-plan-code.py --anchors .`; `python3 scripts/sweep-costs.py --fit`; then, after the commit,
`python3 scripts/check-ask-store.py --base origin/master`, whose message must begin `ok — `. A task that edited
`docs/backlog.md` also runs `python3 scripts/gen-backlog-page.py --self-test`.

## Post-Plan Gate

The checklist's steps (`docs/process-checklists.md` → *Post-Plan Gate Checklist*), review ids
`explain-w5-plan-r<N>-claude`, `-codex`, `-coordinator`. Reviewers are asked to REFUTE:

1. Every clause of G1 to G8, as §9 corrects them, has a target or a named case that is NOT MET when it is false.
2. No task consumes a name a later task produces (`python3 scripts/check-plan-task-order.py <this file>`).
3. No fact is stated in two places with two values (*How to read this plan*).
4. No world or start state of spec §3 is missing from the target that the done-item table names for it.
5. The minutes sum to 996 by rows (16.6 hours), the entries to 104 and the seconds to 1919, in every place that states them.
6. No task adds a mutation target, a second NOT RUN mechanism, or a second rule for the page root, the first page
   or the links.
