# Explain plugin, wave 3 — implementation plan (the checkers in a new project; cuts L, N)

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

<!-- lands-as: explain wave 3 checkers -->

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development, a new subagent per task,
> fold and review round. Steps use checkbox (`- [ ]`) syntax.

**Status:** 🟠 current — DRAFT plan, written 2026-12-26 from the approved spec
`docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-checkers-design.md` (owner approved 2026-12-25 with every
recommended answer: Q1 A, Q2 A, Q5b A; the ask is `docs/asks/2026-12-24-explain-wave-3-checkers-spec.md`). Phase 2:
dual adversarial review to convergence or the round cap (`docs/review-method.md` §0 Q4c) before any task is
dispatched. Gate G0 was run on `789b5359f` and again on `14e28cef8`, both on 2026-12-27, and the spec's facts and
this plan's numbers were corrected from each. Four review rounds have run; the fourth converged, and its four small corrections of wording are in.
The paragraph on tasks built side by side went wrong in two rounds running, so it was restructured after a design
review (`docs/reviews/architecture-review-2026-12-27-wave-3-checkers-parallel-merge.md`). Nothing is built. **All
four points that would change the spec are settled** (*Points that would change the spec*).

**Goal of the build:** in a project that holds only the `explain-wave-3` subset and keeps no goal tree,
`python3 scripts/check-features.py` names the faults in the project's feature tree and exits 0 on a sound one, and
each of the three suites (`gen-features-page.py`, `check-features.py`, `check-anchors.py`) exits 0, or exits 4 and
names the cases it did not run.

**Architecture:** two cuts in existing scripts, no new script. Cut L is one rule in `main` of
`scripts/check-features.py`: with neither goal-tree file present, the two checks that read them are skipped and the
run says so, in its summary line or after its faults; a new flag, `--goal-tree`, refuses when either file is missing,
and CI runs it here. Cut N makes each suite build its own fixtures, print every case that ran, and report a case
whose point is one of this repository's real files as NOT RUN through `scripts/fixture_git.py`, the mechanism wave 2 built. The instrument
(`scripts/check-explain-waves.py`) gets the targets for C1 to C4, red first.

**Tech stack:** Python 3 standard library; `scripts/fixture_git.py` (`isolated`, `not_run`, `report_not_run`,
`suite_rc`, `is_source_repository`); the mutation harness (`scripts/check-plan-code.py`); job `verify-2` of
`.github/workflows/ci.yml`.

**Spec:** the file named above. Done items C1 to C4 are in its §1; the 44 situations of C2 are its table; cuts L
and N are its §2. The features-page plan is `docs/superpowers/plans/2026-12-25-explain-plugin-wave-3-page.md`
("the page plan" below); this plan has its shape and repeats none of its work.

**Measured for this plan** (2026-12-27, at `789b5359f`; the counts, the list lengths and the 44 situations read
again at the base commit, `14e28cef8`, G0 Step 4; the seconds are of the first reading; the method and its bounds
are in *What was run for this plan, and what was not*):

| What | Value |
|---|---|
| `check-features.py --self-test`, here | 132 cases, 132 distinct names, 6.6 s |
| `check-anchors.py --self-test`, here | 38 cases, 38 distinct names, 0.2 s; a passed case prints `  ✓ <name>` |
| `gen-features-page.py --self-test`, here | 127 cases, 127 distinct names, 14.1 s; a passed case prints `  ok     <name>` |
| the three mutation lists | `gen-features-page.json` 129, `check-features.json` 81, `check-anchors.json` 17; every `expect` is a printed case name |
| the 44 situations, today, over the shipped template with the recipes of Task 1 | red: rows 1 to 6, 27, 29, 31, 33; the other 34 already give the spec's outcome; one pass takes 17 to 20 s |
| the same, with a prototype of cut L | all 44 met |
| the three suites in the world, today | each exits 1; the world's file list is unchanged apart from `scripts/__pycache__` |

---

## Global Constraints

The page plan's Global Constraints hold here unchanged and are not repeated: suites isolated, local runs, mutations,
shipping sets, references, spend log (section *Wave 3*), ports and pages. What differs:

- **The spec decides.** A task that needs a different behaviour stops and reports; it does not edit the spec. The
  four reported points are the coordinator's, and all four are settled.
- **Out of scope** (spec §2): the page; the goal tree and its pages (wave 4); making the `check-anchors` audit
  configurable (Q1 A: a plain run of `check-anchors.py` in a new project is not claimed to work); any other reader
  of the goal-tree files.
- **Here, no command but the suites prints or exits differently,** except one thing the owner approved (Q2 A): with
  both goal-tree files gone, plain `python3 scripts/check-features.py` exits 0 and says `no goal tree`, and a run that
  finds faults there says it too, after them, still exit 1. Pin W3-3 is what still refuses. The three suites (`--self-test`) do print differently: a line `  ok     <name>` for each passed case,
  which cut N asks for, and the line for a case not run.
- **One NOT RUN mechanism.** A suite reports a case as not run only through `fixture_git.not_run`, and its exit
  code comes from `fixture_git.suite_rc`. No suite gets a second mechanism. Inside this repository
  (`fixture_git.is_source_repository`) a missing real file is a failure, never NOT RUN.
- **Case names.** A case a cut adds begins `explain wave 3 cut L:` or `explain wave 3 cut N:`; a case of the
  instrument that a new entry names begins `explain wave 3 C<n>:`. `w3_mutations_rule` reads these prefixes in each
  entry's `expect`, so the entry that counts for a cut names a case the cut added. A converted case keeps its name,
  because a mutation entry may name it, and so an entry that names one does not count for the cut.
- **A case about a reporter does not touch the suite's own tally.** A case that shows a failed or a NOT RUN line
  captures the output and passes its own tally or recorder, as `_shipped_half` of `scripts/brief-compose.py` takes
  its `not_run` as an argument. `fixture_git.not_run` called by such a case would record a name, and the suite would
  exit 4 here.
- **Mutations run locally only where they are short.** One local command is allowed: `python3
  scripts/check-plan-code.py --mutate . --only scripts/check-anchors.py`, about 4 s. `--only` runs all of a script's
  entries, and for the other three that is too long (seconds a suite × entries and one more): `check-features.py`
  541 s today and close to the harness's own 600 s refusal with this plan's entries, `gen-features-page.py` about
  1,800 s, the instrument over 8,000 s. For those three, CI's shards on the draft pull request are the evidence for
  the whole list. Before the push the builder shows each new or re-bound entry by hand: its edit applied in a scratch
  copy, that one suite run, and the `[FAIL] <name>` line of the case its `expect` names.
- **Whole values** (backlog #1083). A printed value is compared as a whole token with a clear end: `4 nodes` does
  not meet a wanted `14 nodes`; a case name is compared whole, never as a prefix. Each rule that reads a printed
  value has one adjacent negative.
- **Counts move with cases** (backlog #1077). A new or removed case moves the suite's count in its own docstring
  (`scripts/check-selftest-counts.py` reads it) and a new function or parameter moves the list
  `scripts/check-fixture-variation.py` holds for the file (nothing is red when the new key is left out). This is for four files: the three scripts and the
  instrument, `scripts/check-explain-waves.py`, to which every one of Tasks 1 to 6 adds or changes cases.
- **Lines are read by their prefix.** A rule never searches a suite's output for a word: six case names of
  `check-features.py` and four of `check-anchors.py` hold `not run`, `skip` or `traceback` (measured), so the word
  search of `SUITE_REFUSED` would refuse a sound run.

### What every new mutation entry updates

| When | What moves, in the same pull request |
|---|---|
| any new entry in `scripts/mutations/<script>.json` | that script's exact count in `scripts/mutations/expected_mutations.py` (today: `check-features` 81, `check-anchors` 17, `gen-features-page` 129, `check-explain-waves` 285) |
| any task that adds entries | one line in `scripts/sweep-growth.jsonl`: the date, the branch as `subject`, the seconds `python3 scripts/check-sweep-growth.py` names, a reason |
| the price behind those seconds | the script's row of `scripts/sweep-costs.json`, read, not edited: 5.055 s (`check-features.py`), 0.092 s (`check-anchors.py`), 12.0 s (`gen-features-page.py`), 30.0 s (`check-explain-waves.py`) |
| a mutation whose anchor line a task moved or re-indented | the entry is re-bound, then `python3 scripts/check-plan-code.py --anchors .`, and the entry is shown to die as *Mutations run locally only where they are short* says |
| a new mutation TARGET, a script that has no list today | a new list file, a new row in `sweep-costs.json` (timed by hand until CI has a cost), and the script's name in the pinned script list of `scripts/check-plan-code.py` (the list that names `scripts/check-anchors.py`, `scripts/check-explain-waves.py`, `scripts/check-features.py` and `scripts/gen-features-page.py`). **This plan adds no new script, so no task does this.** A task that finds it needs one stops and reports. |
| cut L or cut N adds its first entry to a script | the task's **Register** step puts the script in `WAVE3_CUTS`. From then on `w3-mutations-grew`, which is required, asks for a new entry whose `expect` the script's suite prints as `  ok     <name>`: the printed line comes first. Task 1 builds the reading of the two checkers |

### Wiring pins

Each is a step of job `verify-2` in `.github/workflows/ci.yml`. The task that adds one adds a suite case that fails
when the command string is absent (`pin_red`).

| Pin | Step | Added by |
|---|---|---|
| W3-2 (exists) | `python3 scripts/check-explain-waves.py --wave 3 --run --require …`; this plan's tasks grow the list | Tasks 2 to 5 grow it |
| W3-3 | `python3 scripts/check-features.py --goal-tree` | Task 2 |

`pin_red` compares the whole command, so a task that grows W3-2's list in `ci.yml` grows `WAVE3_REQUIRED` in the same
pull request (the page plan's rule). The page plan's cap rule for W3-2's `timeout-minutes` holds: every task that
grows the list reads the step's duration `T` from its own pull request's CI run and sets the cap to 1.25 × `T` + 240
s, rounded up to a minute. On the build machine this plan's targets are estimated to add about 51 s to the step: 17 to
20 s for the situations, 21 s for the three suites in the world (14.1 + 6.6 + 0.2), 7 s for the two checkers' suites
here (`gen-features-page.py`'s run here is one the step already makes), and the four runs of W3-3 with their copy.
CI's number is read, not this one.

W3-3 sits beside today's step `Feature map` (job `verify-1`, `run: python3 scripts/check-features.py`), which
stays. That step is the "today's step" of C4 (c): after cut L it exits 0 with both files gone, so it cannot be the
one that refuses. This sentence is the fact row backlog #1047 point (4) asks for; it names the step by its command,
not by a line number.

### The per-task footer

The page plan's footer holds unchanged. Review ids: `explain-w3-checkers-task<N>-r<k>-claude`, `-codex`,
`-coordinator`. Behaviours review (`explain-w3-checkers-task<N>-behaviours-r1-codex`): Tasks 1, 2 and 4. Tasks 3,
5, 6 and 7 have 8 or fewer behaviours.

## Review Focus

1. **Cut L must not hide a missing file where a goal tree is kept.** "No goal tree" is said only when neither file
   is there, and then by every run that checked the tree: one that passes and one that finds faults. A refusal says
   only its own line. One file there and the other gone is refused as today, and so is anything unreadable at either
   path.
2. **A refusal still wins over a fault.** Measured: with a tree fault and a refusal in one world, only the refusal
   is printed, exit 2. Cut L keeps that order. Row 7 depends on it.
3. **NOT RUN is not a place to put a hard case.** A case is on a NOT-RUN list only when its point is a real file of
   this repository. A case whose point is `main` or a rule is converted to a fixture, not listed.
4. **The lists are written, not derived.** The instrument holds each suite's names as literals. A rule that built
   the lists from the suite's own output would pass for any suite.
5. **Nothing here weakens the page plan's targets.** `w3-suites-fresh` and `w3-checkers-here` keep their own base
   and their own rule.

## Slice map

| Task | What | Spec part | Merged first | Edits a script that a page task also edits |
|---|---|---|---|---|
| G0 | the spec's facts re-run (done, on `14e28cef8`); the base commit chosen | §2, last paragraph | page Tasks 5 and 6 (2 to 4 are merged) | none (the coordinator's, not a build task) |
| 1 | the targets for C1 to C4, red where the spec says red | Set | G0 | the instrument (page Tasks 2 to 5) |
| 2 | cut L, the flag, pin W3-3 | L | Task 1 | the instrument, `ci.yml` |
| 3 | cut N for `check-anchors.py` | N | Task 1 | the instrument |
| 4 | cut N for `check-features.py` | N | Tasks 1 and 2 | the instrument |
| 5 | cut N for `gen-features-page.py` | N | Task 1; page Tasks 2, 3 and 4 | the instrument, `gen-features-page.py` (page Tasks 2 to 4) |
| 6 | the acceptance run's four more cases; the required list complete | Run, C4 (e) | Tasks 2 to 5; page Task 5 | the instrument (`accept_wave3` is page Task 5's) |
| 7 | the second acceptance run and its record | Run, C4 (d) | Task 6; page Task 6 | none |

**What can be built at the same time.** After Task 1: Tasks 2, 3 and 5 share no script with each other
(`check-features.py`, `check-anchors.py`, `gen-features-page.py`). Task 4 edits the script Task 2 edits, so it
follows Task 2. The pairs that can be built side by side are 2 + 3, 2 + 5, 3 + 5, 4 + 3 and 4 + 5, in either order of
merging; three at once follow the same rule. Every one of Tasks 1 to 6 edits `scripts/check-explain-waves.py` and the
shared files below, so each merges `master` in before its pull request opens.

**This paragraph names no id, no count and no cut.** Each of Tasks 2 to 5 has one step headed **Register**. That step
is the one place that says what the task moves, and it is written to be done on whatever `master` holds
(`docs/reviews/architecture-review-2026-12-27-wave-3-checkers-parallel-merge.md`). A task that merges after another:

1. merges `master` in;
2. in each place of the table but the append-only one, takes `master`'s value whole and drops its own side of the
   conflict; in the append-only one keeps both sides;
3. does its own **Register** step again, on that value. The growth line is kept, so it is not written a second time:
   its seconds are corrected if they moved (a doubled line doubles the allowance and nothing is red);
4. runs the instrument's suite and the checks of *Before every push*, and reads `T` from a CI run of the merged tree.

| Shared place | What is red when the merge got it wrong |
|---|---|
| `WAVE3_REQUIRED`, and W3-2's line in `ci.yml` | the case of pin W3-2, which compares the whole command; Task 1's case that counts the targets. ⚠ Ids missing from all three places alike, this row's two and the next row's, can leave these cases green: then only CI's W3-2 step is red, since it refuses a target that is met and not required |
| `W3_NOT_YET_REQUIRED` | Task 1's case: the set must equal the ids not required |
| `WAVE3_CUTS` | a script with no new entry: `w3-mutations-grew`. ⚠ A script DROPPED from a cut is red nowhere until Task 6, whose case A8 holds each cut's scripts |
| the instrument's docstring count | `scripts/check-selftest-counts.py`. The number is the one the merged suite prints, which is neither branch's |
| the exact counts in `scripts/mutations/expected_mutations.py` | `scripts/check-plan-code.py`, and the pin half of `w3-mutations-grew`. The number is the merged list's length |
| the instrument's list in `scripts/check-fixture-variation.py` | that script, only for a key the source no longer has. ⚠ A dropped key is red nowhere: the merged list is compared with `master`'s and the branch's by hand |
| W3-2's `timeout-minutes` | nothing. It is set from `T` of the merged tree's run, by the rule under *Wiring pins* |
| `scripts/sweep-growth.jsonl`, the spend log | append-only: both branches' lines are kept. `scripts/check-sweep-growth.py` reads the first |

A task's own entry of `W3_SUITE_LISTS` and its own cases and mutation entries are not shared. Where git reports a
conflict there, both sides are kept; a suite with no entry is red.

**Against the page plan.** As the spec is written (its §2, *Staging*, and C4 (a)), every task here merges after the
page build's last merge, page Task 6's. That task writes documents only, so on file grounds a task here could be built
beside it; the base commit would then have to change (point 2 below), so none is.

## File map

| File | Tasks |
|---|---|
| `scripts/check-explain-waves.py`, `scripts/mutations/check-explain-waves.json` | 1 to 6 |
| `scripts/check-features.py`, `scripts/mutations/check-features.json` | 2, 4 |
| `scripts/check-anchors.py`, `scripts/mutations/check-anchors.json` | 3 |
| `scripts/gen-features-page.py`, `scripts/mutations/gen-features-page.json` | 5 |
| `.github/workflows/ci.yml` | 2 (W3-3, W3-2), 3 to 5 (W3-2) |
| `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl` | 1 to 6 |
| `scripts/check-fixture-variation.py`; the docstring counts of the instrument (1 to 6) and of the three scripts (2 to 5) | 1 to 6 |
| `docs/marketplace/wave-3-acceptance.md`, `docs/roadmap-to-launch.md`, `docs/backlog.md` | 7 |
| `docs/marketplace/spend-log.md` | every task |
| `scripts/fixture_git.py` | none; read only |

## Prices, stated before any work

The spec argues 9.0 hours. The last closed wave, wave 2, cost **2.11 times** its plan price: 3963.4 measured
minutes over 1,875 priced minutes (`docs/marketplace/spend-log.md`, graded `reconstructed`). So **9.0 h × 2.11 =
19.0 h**. The ratio is of agent run time; coordinator time is on neither side.

| Task | Spec line | Argued h | × 2.11 | Where the argued number comes from |
|---|---|---|---|---|
| 1 | Set | 1.5 | 3.2 | the spec's line |
| 2 | L, and the printed names of `check-features.py` | 2.2 | 4.6 | the spec's line (Q2 A), 2.0, and 0.2 moved here from Task 4 with the work |
| 3 | N, `check-anchors.py` | 0.7 | 1.5 | this plan's split of the spec's 4.5 h, below |
| 4 | N, `check-features.py`, without the printed names | 2.2 | 4.6 | the same split, 2.4, less the 0.2 that moved to Task 2 |
| 5 | N, `gen-features-page.py` | 1.4 | 3.0 | the same split |
| 6 | Run, the four cases | 0.6 | 1.3 | this plan's split of the spec's 1.0 h: the code |
| 7 | Run, the record | 0.4 | 0.8 | the rest of that 1.0 h |
| **Sum** | | **9.0** | **19.0** | |

**The split of cut N's 4.5 h** is this plan's, not the spec's. Each suite gets 0.6 h for the work every suite
needs (the printed names, the tally, the written lists, one mutation), 1.8 h in all. The other 2.7 h goes by the
number of case sites that reach a real file, which is what has to be converted or listed: 1, 15 and 7 of 23
(measured, below). That gives 0.7, 2.4 and 1.4. Of the 2.4, 0.2 h is the printed names and their case, which Task 2
does, because cut L's own entries need them; the sum does not move.

**G0 is not in the 9.0 h.** The spec prices no re-run of its facts. It is about half an hour of one agent run
(42 fact rows, most of them one command), argued, and it is reported here as unpriced work.

**Mutation floor and growth.** At the least: one entry per done item in the instrument's list (4 × 30 s), one for
cut L in `check-features.py` (5.1 s), one for cut N in each of the three scripts (5.1 s + 0.1 s + 12.0 s): 142 s.
Task 1 is expected to write about 14 instrument entries, one per lettered observation its rules hold, about 420 s.
Task 2 names five entries for cut L in `check-features.py`, about 25 s (5 × 5.055 s), two of them for the faulting
run's sentence.
Each task writes the seconds its own count gives.

---

### Gate G0: the spec's facts, re-run on `master` after the page build merges

Not a build task: the coordinator runs it, or a fresh agent that reports and edits nothing. The spec's §2 asks for it
before the first task is dispatched.

**Run once, on 2026-12-27, on `789b5359f`** (page Tasks 1 to 5, on a branch): 42 rows, 30 held, 12 moved, none that
could not run. Moved, and corrected in the spec: F44, F52 to F56, F64, F70, F72, F80, F81, F84. None moves a done
item; F44 and F70 move only the "Before" notes of C3 (f) and C4 (e). The table and probes of Step 4 were re-read there
too.

**Run again the same day on `14e28cef8`**, `master` with the whole page build and PR #812: 42 rows, 41 held, one
moved (F84, by the case PR #812 added), none that could not run; no done item moves. The steps below are done.

- [x] **Step 1.** On `master`, after page Task 6's merge: re-run each row of the spec's §3 by its own command.
- [x] **Step 2.** A row that moved is corrected in the spec by the coordinator, and §3 names the commit of this run. A
  row that moves a done item goes to the owner.
- [x] **Step 3.** **BASE COMMIT: `14e28cef8cae2a88ff287fc23b14344f5e44dd55`**, for C4 (a): the last commit of
  `master` before this plan's first change, one merge after page Task 6's (`3c9ac043d`). Read there: cases 127
  (`gen-features-page.py`), 132 (`check-features.py`) and 38 (`check-anchors.py`); mutation entries 129, 81 and 17.
  The method: each of the three suites' case count (run each suite in a `git archive` copy of that commit, in scratch)
  and each of the three mutation lists' length (`git show <commit>:scripts/mutations/<name>.json`).
- [x] **Step 4.** Amend this plan's *Measured for this plan* table with the numbers at that commit, and re-run the
  plan's probes that the page build could have moved: the 44 situations against the shipped template tree, and the
  real-file reads of `gen-features-page.py`.

**FAILS IF** Task 1 is dispatched while the spec's §3 names a commit older than the page build's last merge, or
while this plan names no base commit.

### Task 1: The targets for C1 to C4, red where the spec says red

**Files:**
- Modify: `scripts/check-explain-waves.py`, `scripts/mutations/check-explain-waves.json`,
  `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`; for the instrument, its docstring count
  and its list in `scripts/check-fixture-variation.py`
- Test: `python3 scripts/check-explain-waves.py --self-test`

**Interfaces:**
- Consumes: `wave3_world`, `w3_child`, `here_tree`, `planted`, `run_child`, `pin_red`, `Target`, `WAVE3_TARGETS`,
  `NR_NAME`, `NR_COUNT`, `W3_OK_LINE`, `PASS_LINE_RE`, `need_base`, `wave3_suites`, `fetch_w3_mutations`,
  `w3_mutations_rule`, `tracked_tree` (all exist).
- Produces: `WAVE3_CHECKERS_BASE` (the commit G0 chose) and `WAVE3_CHECKERS_BASE_COUNTS` (per suite: cases,
  mutation entries); `W3_SITUATIONS` (the 46 situations); `W3_SUITE_LISTS` (per suite: `written`, `not_run`,
  `must_run`; Task 1 writes no entry, and a suite with no entry is red); `W3_3` (the command of pin W3-3);
  `fetch_w3_no_goal_tree`, `w3_no_goal_tree_rule`; `fetch_w3_situations`, `w3_situations_rule`;
  `fetch_w3_goal_tree_step`, `w3_goal_tree_step_rule`; `fetch_w3_suite_world`, `w3_suite_world_rule`;
  `fetch_w3_suite_here`, `w3_suite_here_rule`; nine targets joined to `WAVE3_TARGETS`, none required yet;
  `checker_seen(world, tree, run=w3_child)` and `suite_seen(world, tree, suite, run=w3_child)`, the observations Task 6
  uses again; `w3_suite_run(ctx, script)`, one cached run a script; the literal set `W3_NOT_YET_REQUIRED`.

**The nine targets.**

| Target | Done item | What it runs | Red today because |
|---|---|---|---|
| `w3-no-goal-tree` | C1 (a), (b) | the checker in the world, then again with one more node | exit 2 (the spec's F19; measured) |
| `w3-checker-situations` | C2 | the checker once per situation, each in its own copy of the world | rows 1 to 6, 27, 29, 31, 33, and 45 |
| `w3-goal-tree-step` | C4 (c) | `W3_3` over the fetch's own copy of this repository in four states (both files; each one removed; both removed), and `pin_red` over `ci.yml` | no such step; with both removed today's script names one file, not both |
| `w3-anchors-suite-world`, `w3-features-suite-world`, `w3-page-suite-world` | C3 (a), (b), (c), (e) | one suite in the world, with the world's file list, `__pycache__` folders set aside, read before and after | exit 1 (the spec's F31 to F33; measured), and no list is written |
| `w3-anchors-suite-here`, `w3-features-suite-here`, `w3-page-suite-here` | C3 (d), C3 (f) as far as a file can show it, C4 (a) | one suite over `here_tree`; the suite's two lists; its mutation list; the base counts | no list is written |

The three suites' two rules are each one function, bound to a suite with `functools.partial`, so each suite's
targets can be required by the task that makes them pass. C4 (b) is already `w3-checkers-here`, which the page plan
requires; it is not added again. C4 (d) is a person's reading and has no target. C3 (f)'s sweep itself is CI's.

**Observing is apart from building a world.** `checker_seen` runs the checker once over a given tree and returns the
exit code, the output and the tree's text; `suite_seen` runs one suite over a given tree and returns its output and
the two file lists. Each takes the world, the tree and the runner, as `no_tree_seen` and `links_seen` do. A target's
fetch builds a world and calls them; the acceptance run (Task 6) passes its own. `w3_no_goal_tree_rule` judges a list
of runs and is told how many are wanted: two for the target, C1 (a) and (b); one for the acceptance run, C1 (a).

**The goal-tree step works on its own copy.** The fetch copies the tracked `docs` and `scripts` folders side by side
into its own scratch folder (`tracked_tree`, everything else in its `drop`): `check-features.py` finds `docs` from its
own place and imports its neighbours in `scripts`. The two goal-tree files are removed and put back in that copy only.
`here_tree`'s copy is shared by every target and is never changed; `planted` cannot be used, since it writes files and
cannot take one away.

**The mutation target learns the two checkers** (`w3-mutations-grew`, which is required today). It reads the scripts
of `WAVE3_BASE_COUNTS` and the instrument, so a cut that names a checker would crash its rule. In this task:
- `fetch_w3_mutations`, `w3_mutations_rule` and `_cut_groups` take the cuts as an argument, `WAVE3_CUTS` when none is
  given. The fetch also reads each script a cut names that `WAVE3_BASE_COUNTS` does not hold. `WAVE3_BASE_COUNTS` does
  not grow, so `w3-suites-fresh` keeps its six.
- The output of such a script comes from `w3_suite_run`, which the `…-suite-here` targets read too: for a script of
  `WAVE3_BASE_COUNTS` it is `wave3_suites`'s own result, for another it is one run over `here_tree`, kept in
  `ctx.cache`. So no suite runs twice here.
- A script with no output is NOT RUN, naming it. Today `suites.get(rel, (0, ""))` reads a missing run as one that
  passed nothing; only the instrument has no run, and it is named as the exception.
- **Which commit each list is compared with.** The two checkers' entries: `WAVE3_CHECKERS_BASE`, the last commit
  before this plan's first change, so an entry another pull request added before it is not counted as a cut's. The six
  scripts of `WAVE3_BASE_COUNTS`, `gen-features-page.py` and its cut N included, and the instrument: `WAVE3_BASE`, as
  now, because cuts J, K and M are counted in those lists from there and one list has one base.
- `need_base` takes the commit it asks for. `fetch_w3_home` asks for `WAVE3_BASE`; `fetch_w3_mutations` asks for both.
- The rule asks the instrument's list for C1 to C4 beside P1 to P8, and for twelve entries more than the base's, not
  eight. The existing case "… when the instrument gained seven" becomes eleven, and the entry that names it moves
  with it.

**The case that counts the targets.** Today it is "explain wave 3: WAVES holds wave 3, its subset and eighteen targets,
every one of them required; …", and it goes red as soon as a target joins. It becomes: twenty-seven targets, and the
ids not required are exactly `W3_NOT_YET_REQUIRED`, a literal set of the nine new ids. Its name says so; an entry whose
`expect` holds the old name moves with it (none does today). Each of Tasks 2 to 5 takes out of the set the ids its own
**Register** step requires, in the same pull request, so it is empty after the last of them; Task 6 removes it and the
case says again that every target is required.

**The situations.** `W3_SITUATIONS` holds the spec's 44 rows by number, each as: which goal-tree files exist, one
edit to the tree or the backlog, the wanted exit code, the words the output must hold, and the words it must not
hold (rows 10 and 19: `no goal tree`). Each recipe is the one the spec's fact row gives, with the names of the table
below; three more were easy to get wrong when probed, and are written out here: row 12's
answers key is `goal:omega-node` (F27); row 27 and 28's unreadable row changes the id `4` to
`4a` (F87); rows 41 and 42 strip the `(area)` tags and delete no row (F88).
Two more rows answer backlog #1047 point (2): **45** (neither file) and **46** (both), a backlog row that declares
no kind: exit 0, the summary line as rows 1 and 10, and the warning `declares no kind` on the error stream.
Measured with the prototype: both hold; today row 45 is red and row 46 holds.

**The world's tree is the shipped template**, `scripts/features-template.md` (four nodes), and its backlog is
`scripts/backlog-template.md`. The spec's fact rows ran over a stand-in tree whose node names the template does not
have, so three names in the recipes change. The words a run's output must hold do not change.

| In the spec's fact rows | In `W3_SITUATIONS` | Rows |
|---|---|---|
| `## GOAL alpha-node` in a sound threads file | `## GOAL welcome-screen` | every row whose threads file is sound: 8, 10 to 16, 21 to 26, the even rows 28 to 44, and 46 |
| `/^for: Welcomes/d` | `/^for: Tells a new reader/d` | 5, 24 |
| `### beta-node` renamed to `### alpha-node` | `### setup-notes` renamed to `### welcome-screen` | 31, 32 |

The template and its backlog hold every other name a recipe looks for: `areas: (docs)`, the area `onboarding`,
`state: built`, `(site/print)`. `billing` and `omega-node` are names the recipes bring in.

Measured over the template with these names (2026-12-27): today red rows 1 to 6, 27, 29, 31, 33 and 45, and green the
other 35; with the prototype of cut L all 46 are met. With the fact rows' own names, rows 10, 24, 32 and 46 are red
today as well, and rows 5, 10, 24, 31, 32 and 46 stay red after cut L: the edits of rows 5, 24, 31 and 32 then change
nothing, and rows 10 and 46 name a node the tree lacks.

**One more node** (C1 (b)): a node with `state: absent`, an `expected-because:` line and a `for:` line. Measured: a
`built` node with no `areas:` line is itself a fault, so that recipe would turn C1 (b) red for the wrong reason.

| Case | Input (a stand-in observation, no child run) | Expected |
|---|---|---|
| S1 | exit 0, one line `feature map: 4 nodes …; no goal tree …`, the world's tree has 4 nodes; then 5 and 5 | met |
| S2 | S1 with each of these alone: exit 2; no line beginning `feature map: `; two such lines; `14 nodes` for 4; the words `no goal tree` absent; the second count 4 | not met, and the message names that one |
| S3 | 46 situation results, each as its row wants | met |
| S4 | S3 with one row broken, for every row in turn: the exit code one off; a wanted word absent; for rows 10, 19 and 46, `no goal tree` present | not met; the message names that row's number and no other |
| S5 | W3-3: exit 0 with both; non-zero naming the file with each removed; non-zero naming both with both removed; the step present | met |
| S6 | S5 with each alone: exit 0 with one removed; both removed and only one file named; exit non-zero with both present; the step absent from the workflow | not met, each named |
| S7 | a suite in the world: exit 4, NOT RUN names equal to its list, ran plus NOT RUN equal to `written`, every must-run name printed as ran, file list unchanged but for a new `scripts/__pycache__` | met; and exit 0 with an empty list is met |
| S8 | S7 with each alone: a NOT RUN name not on the list; a listed name not printed; one case fewer than `written`; a `[FAIL]` line; a must-run name not printed; exit 0 with a NOT RUN line; exit 4 with an empty list; a `Traceback` line; one file more after | not met, each named |
| S9 | a suite here: exit 0, the names it printed equal to the two lists together, the lists disjoint, the NOT-RUN list at most one in ten of `written`, cases no fewer than the base's, the mutation list no shorter than the base's, every `expect` a printed name | met |
| S10 | S9 with each alone: a printed name on neither list; a name on both; 4 NOT RUN of 38; one case fewer than the base; one entry fewer than the base; an `expect` no case prints; no entry in `W3_SUITE_LISTS` | not met, each named |
| S11 | the node count of a tree text: 1 trunk and 3 nodes; then one node more | 4, then 5 (two inputs in one case) |
| S12 | the real `fetch_w3_mutations` over a small git repository of the case's own, with cuts that name both checkers and stand-in suite outputs; then the same with one checker's output missing | the observation holds both checkers' lists, counts and passed names, and the rule over it is met; then NOT RUN, naming that checker |
| S13 | in S12's repository, an entry of a checker's list that is newer than `WAVE3_BASE` and older than `WAVE3_CHECKERS_BASE` | not counted as new |
| S14 | `need_base` with only `WAVE3_BASE` in the history; then with only `WAVE3_CHECKERS_BASE` | NOT RUN naming the other, each time; with both, it goes on |
| S15 | `w3-mutations-grew` and the three `…-suite-here` fetches with one `ctx` and a counting runner | each suite is run once |
| S16 | the goal-tree step's fetch with a runner that records its tree | the four states are as named, in a tree that is not `here_tree`'s; `here_tree`'s two goal-tree files are there, unchanged, after it |

- [ ] **Step 1.** Write S1 to S16, S1 to S11 over stand-in observations; see each fail for its stated reason. The
  stand-in world of `w3_mutations_rule`'s cases gains the two checkers, with cuts that name them; the case that calls
  the real fetch with an empty `w3-suites` gives an output for each script; the stand-ins for `present` take the
  commit.
- [ ] **Step 2.** Write the rules, the observation helpers and the fetches, and the wiring of `w3-mutations-grew`. The
  instrument counts the tree's nodes itself (S11); it does not ask the checker. The situations run in copies of one
  staged world, built once per run.
- [ ] **Step 3.** Run each fetch once through the suite's own seam (never `--wave 3 --run`): each target is red
  today for the reason in the table above, and the situations target's message names exactly the eleven rows.
- [ ] **Step 4.** Mutations, each naming a case that begins `explain wave 3 C<n>:`, one per lettered observation a rule
  holds, and one for the missing run of S12. Pins; the growth line; the instrument's docstring count and
  fixture-variation list.
- [ ] **Step 5.** Commit: `Explain wave 3 checkers Task 1: nine targets for C1 to C4, red where the spec says red`.

**FAILS IF** a target is met today that the spec says is red; or the situations rule is met with any one row
broken; or a list is read from a suite's output instead of from `W3_SUITE_LISTS`; or `w3-mutations-grew`, or any other
target required today, is not met after this task.

### Task 2: Cut L — the tree checker runs with no goal tree

**Files:**
- Modify: `scripts/check-features.py`, `scripts/mutations/check-features.json`, `scripts/check-explain-waves.py`
  (`WAVE3_REQUIRED`, `W3_NOT_YET_REQUIRED`, `WAVE3_CUTS`), `.github/workflows/ci.yml`, the pins of the footer; the
  docstring count and fixture-variation list of the script and of the instrument
- Test: `python3 scripts/check-features.py --self-test`; `python3 scripts/check-explain-waves.py --self-test`

**Interfaces:**
- Consumes: `w3-no-goal-tree`, `w3-checker-situations`, `w3-goal-tree-step`, `W3_3` (Task 1); in the script,
  `GOAL_THREADS`, `ANSWERS`, `done_problems`, `read_threads`, `read_threads_text`, `thread_name_problems`,
  `answer_key_problems`, `summary_line` (exist).
- Produces: the suite prints `  ok     <name>` for each case that ran (today it prints no line for a passed case); in
  `main`, the rule "no goal tree is kept" (neither path exists); the flag `--goal-tree`; the summary line's added
  words, and the same words after a faulting run's faults; pin W3-3; the targets its **Register** step names,
  required.

**The rule, as probed.** In `main`: a goal tree is kept when a file is at either of `GOAL_THREADS` and `ANSWERS`,
by `os.path.lexists`, so a dangling link counts as a file there and is refused as today. When none is kept, the two
calls that read those files for names (`thread_name_problems(read_threads_text(GOAL_THREADS), nodes)` and
`answer_key_problems(ANSWERS.read_text(…), nodes)`) are not made, and the run says so. The sentence is `no goal tree
is kept here (neither docs/goal-threads.md nor docs/goal-tree-answers.json exists), so its names were not checked`, and
one function builds it for both paths. A run with no fault ends its summary line with `; ` and the sentence. A run
with faults prints `FAILED — …` and every fault as today, then one last line on the error stream, `note — ` and the
sentence; its exit code is 1, unchanged (round 3's CX-2: today's `main` returns before the summary line, so such a
run would say nothing of the skipped checks). With a file at either path the sentence is never printed. A run that
ends in a refusal prints the refusal only (case L5). The call
`done_problems(nodes, lambda: read_threads(GOAL_THREADS))` is unchanged: a well-formed `done:` line still reads the
threads file, which is row 7's refusal. `--goal-tree` is read first: if either file is missing it prints one
`CANNOT RUN` line naming each missing file and exits 2; otherwise the run goes on as a plain run.

**The situations target does not ask for the faulting run's sentence.** The spec's column A names the words rows 2
to 6, 27, 29, 31 and 33 must hold, and `no goal tree` is not among them; the sentence breaks no row, since column A
forbids those words only in rows 10 and 19, and row 46 here, where both files are kept. The spec leaves a function's
other messages to the suite (C2), so L9 and L10 hold it, here and in the world.

**The printed names come first.** `w3-mutations-grew` is required, and once cut L is registered it wants each new
entry's case printed as passed. So this task makes `check` print that line, though it is part of cut N.

| Case (each but N-F1 begins `explain wave 3 cut L:`) | Input | Expected |
|---|---|---|
| N-F1 (`explain wave 3 cut N:`) | the suite's `check` given one passed and one failed case | `  ok     <name>` for the first; the `[FAIL]` line for the second, unchanged |
| L1 | a fixture tree, neither file | exit 0; one `feature map: ` line holding `no goal tree` |
| L2 | the same tree, both files sound | exit 0; the line holds no `no goal tree` (the adjacent negative of L1) |
| L3 | threads only; answers only | each exit 2, naming the missing file (as today) |
| L4 | neither file, a well-formed `done:` line | exit 2, naming `goal-threads.md` |
| L5 | neither file, an area claimed twice AND a well-formed `done:` line | exit 2, the refusal only; the fault is not printed, and `no goal tree` is not said |
| L6 | a dangling link at the threads path, no answers file; then a dangling link at the answers path, no threads file | each exits 2; `no goal tree` is not said |
| L7 | `--goal-tree` over four trees: both files; threads gone; answers gone; both gone | 0; then 2 naming that file; 2 naming that file; 2 naming both, in one line |
| L8 | plain run, both gone, here's fixture copy | exit 0 with `no goal tree` (the row C4 (c) says the old step cannot catch) |
| L9 | neither file, an area claimed twice, no `done:` line | exit 1; the `FAILED — ` line and the fault naming the area, the same two that today's script prints when both files are sound; then one line that is `note — ` and L1's sentence, compared whole |
| L10 | L9's tree, both files sound | exit 1; the same `FAILED — ` line and fault; no line holds `no goal tree` (the adjacent negative of L9) |

- [ ] **Step 1.** Write N-F1, see it fail, and print the passed line. The `[FAIL]` line is not touched: the mutation
  harness reads it.
- [ ] **Step 2.** Write L1 to L10 through the suite's `main` driver over fixture trees; L1, L7, L8 and L9 fail today
  (L9 exits 2 today); L2 to L6 and L10 hold today and are kept as the bounds of the cut. Implement in `main`, with the
  sentence built in one function that both paths call.
- [ ] **Step 3.** Re-bind the one entry of `check-features.json` whose anchor line the cut moves: "G2: main does not
  read the threads file's names". It deletes a line that is now indented under an `if`, so its replacement must leave
  valid Python. Then `python3 scripts/check-plan-code.py --anchors .`, and the entry shown to die by hand.
- [ ] **Step 4.** New entries: the rule read as "either file missing" (L3 goes red); the flag ignored (L7); the
  skip dropped (L1); the faulting run does not say it (L9); the faulting run says it whatever is kept (L10). Each
  shown to die by hand.
- [ ] **Step 5. Register** (done again on `master`'s values if another task merged first; *What can be built at the
  same time*). Add the step W3-3 to `ci.yml` and its `pin_red` case. Then:
  - `WAVE3_CUTS`: cut L holds `scripts/check-features.py`. No other task writes cut L.
  - `WAVE3_REQUIRED` and W3-2's line: add `w3-no-goal-tree`, `w3-checker-situations`, `w3-goal-tree-step` after what
    is there, in the same order in both; take the same three out of `W3_NOT_YET_REQUIRED`.
  - Counts: each of the two suites' docstring count is the number that suite prints; each list's exact count in
    `expected_mutations.py` is that list's length; the fixture-variation lists; the growth line.
  - Read `T` from this pull request's CI run; set the cap.
- [ ] **Step 6.** Commit: `Explain wave 3 checkers Task 2: check-features runs with no goal tree; CI refuses a
  missing goal-tree file here`.

**FAILS IF** a world with one goal-tree file exits 0; or any of the 46 situations misses its row; or a run with
neither file finds a fault and does not say `no goal tree`; or this repository's plain run changes while both files
are there; or W3-3 exits 0 with a file removed; or
`w3-mutations-grew` is not met once cut L is registered.

### Task 3: Cut N — `check-anchors.py` answers for itself

**Files:**
- Modify: `scripts/check-anchors.py`, `scripts/mutations/check-anchors.json`, `scripts/check-explain-waves.py`
  (its entry of `W3_SUITE_LISTS`, `WAVE3_REQUIRED`, `W3_NOT_YET_REQUIRED`, `WAVE3_CUTS`), `.github/workflows/ci.yml`
  (W3-2), the pins; the docstring count and fixture-variation list of the script and of the instrument
- Test: `python3 scripts/check-anchors.py --self-test`, here and in a scratch world

**Interfaces:**
- Consumes: `w3-anchors-suite-world`, `w3-anchors-suite-here`, `W3_SUITE_LISTS` (Task 1); `fixture_git.not_run`,
  `report_not_run`, `suite_rc`, `is_source_repository` (exist).
- Produces: the suite prints `  ok     <name>` for each case that ran; its exit code is `suite_rc`'s; the entry
  `W3_SUITE_LISTS["scripts/check-anchors.py"]`; the targets its **Register** step names, required.

Measured: 1 of 38 cases reads a real file, "G3 reads the shipped data file at docs/backlog-page.json, and it holds
roots and depends" (`_shipped`, `DATA`). It is the NOT-RUN list: its point is this repository's own data file.
One in 38 is under the cap of one in ten (3).

| Case | Input | Expected |
|---|---|---|
| N-A1 (`explain wave 3 cut N:`) | the suite's reporter given one passed and one failed case | the passed one prints `  ok     <name>`, the failed one `[FAIL] <name>: got … want …`, unchanged |
| N-A2 (`explain wave 3 cut N:`) | the G3 case with the source marker absent, and a recorder in place of `fixture_git.not_run` | NOT RUN, named whole; with the marker present and the data file absent, a failure |
| the suite, in a world | | exit 4; one `NOT RUN: ` line; `1 cases NOT RUN`; 39 `  ok     ` lines (the other 37 cases, N-A1 and N-A2) |
| the suite, here | | exit 0; no `NOT RUN: ` line; no fewer cases than 38 |

- [ ] **Step 1.** Write N-A1 and N-A2; see them fail (today a passed case prints `  ✓ <name>`).
- [ ] **Step 2.** Change the reporter's passed line; flag the one real-file case; take the exit code from
  `suite_rc`. The `[FAIL]` line is not touched: the mutation harness reads it. This comes before Step 5 registers the
  cut: today the suite prints no `  ok     ` line, and `w3-mutations-grew` would go red.
- [ ] **Step 3.** Write the suite's entry in `W3_SUITE_LISTS` from the names the suite prints here, by hand, and
  check it against the world run. Run the suite in a scratch world with a scratch `HOME`.
- [ ] **Step 4.** One new mutation at the least (the real-file case run in the world as a plain case; N-A2 goes red);
  `python3 scripts/check-plan-code.py --anchors .` and `python3 scripts/check-plan-code.py --mutate . --only
  scripts/check-anchors.py`.
- [ ] **Step 5. Register** (done again on `master`'s values if another task merged first; *What can be built at the
  same time*).
  - `WAVE3_CUTS`: cut N holds `scripts/check-anchors.py`. If `master` has no cut N, add it with this script alone; if
    it has one, add this script to it and keep the others.
  - `WAVE3_REQUIRED` and W3-2's line: add `w3-anchors-suite-world`, `w3-anchors-suite-here` after what is there, in
    the same order in both; take the same two out of `W3_NOT_YET_REQUIRED`.
  - Counts: each of the two suites' docstring count is the number that suite prints; each list's exact count in
    `expected_mutations.py` is that list's length; the fixture-variation lists; the growth line.
  - Read `T` from this pull request's CI run; set the cap.
- [ ] **Step 6.** Commit: `Explain wave 3 checkers Task 3: the check-anchors suite names what it ran and what it
  did not`.

**FAILS IF** the suite exits 0 in a world while a case did not run; or a name on the NOT-RUN list runs in a world;
or the suite here runs fewer than 38 cases.

### Task 4: Cut N — `check-features.py` answers for itself

**Files:**
- Modify: `scripts/check-features.py`, `scripts/mutations/check-features.json`, `scripts/check-explain-waves.py`
  (its entry of `W3_SUITE_LISTS`, `WAVE3_REQUIRED`, `W3_NOT_YET_REQUIRED`, `WAVE3_CUTS`), `.github/workflows/ci.yml`
  (W3-2), the pins; the docstring count and fixture-variation list of the script and of the instrument
- Test: `python3 scripts/check-features.py --self-test`, here and in a scratch world

**Interfaces:**
- Consumes: `w3-features-suite-world`, `w3-features-suite-here`, `W3_SUITE_LISTS` (Task 1); the cases L1 to L10
  and the rule of Task 2, and its printed line for a passed case; the `fixture_git` names of Task 3.
- Produces: the exit code is `suite_rc`'s; the entry `W3_SUITE_LISTS["scripts/check-features.py"]`; the targets
  its **Register** step names, required.

Measured, in the world today: the suite ends early with `StopIteration` at its first read of the real backlog
(`tags().BACKLOG`) and prints no case. Of 113 `check(` sites (132 cases), 15 reach a real file. The cap is 13 of
132, so listing all 15 is not allowed, and it would be wrong: most of the 15 are about `main` or a rule, and use
the real tree only because it was there.

| Reads a real file today | This plan's reading | Then |
|---|---|---|
| "a decorated row inside a copy of the REAL `## Items` table…" | the point is this repository's own table | NOT-RUN list |
| "rules: every current slug follows the slug grammar"; "grammar: a slugless trunk yields no node"; "G6: a goal- slug with no partner passes"; "G9: no done line needs no threads file"; "G2: a request quoting a retired slug is not read" | two points in one case: a rule, shown on fixtures, and a fact of the real tree or threads file | split: the fixture part keeps the name and must run in a world; the real part becomes a case of its own, `explain wave 3 cut N: <the fact> (this repository)`, on the NOT-RUN list |
| "main: a built node with only an anchored document passes"; "main: without its document it is refused"; "main: G2 reads the threads file"; the three "G9: … threads file is CANNOT RUN" cases; "G2: an unreadable answers file is CANNOT RUN"; "explain wave 2 Task 7 (moved): a tree with no node is CANNOT RUN…" | the point is `main` | converted: `main` is driven over a fixture tree the case builds |
| "summary line names no anchor count" | the point is a rule | converted to a fixture |

So the NOT-RUN list is expected to hold 6 names, under the cap. The 15 names were measured on 2026-12-27 by recording
the suite's file opens (the behaviours review of this task); the builder confirms each row's reading by the case.

| Case | Input | Expected |
|---|---|---|
| N-F2 (`explain wave 3 cut N:`) | EVERY NOT-RUN-list case, for each real file it needs: with the source marker absent, and a recorder in place of `fixture_git.not_run`; then with the marker present and that file absent | NOT RUN, named whole; then a failure that names the case |
| N-F3 (`explain wave 3 cut N:`) | one converted `main` case, with every path the script holds (`FEATURES`, `DOCS_DIR`, `ADR_DIR`, `GOAL_THREADS`, `ANSWERS` and the backlog's) first pointed at a folder that does not exist | passes: it reads only what it built. The working directory is not the input: the script finds `docs` from its own place |
| N-F4 (`explain wave 3 cut N:`) | the suite's own reporter and ending, on a tally of its own: one passed, one failed and one NOT RUN case; then the same with no failed case | the `[FAIL]` and `NOT RUN: ` lines, a total over the two that ran, exit 1; then exit 4 |
| the suite, in a world | | exit 4; the NOT RUN names equal to the list; ran plus NOT RUN equal to the written number |
| the suite, here | | exit 0; no fewer cases than the base's; every `expect` of the 81 entries and Task 2's still printed |

- [ ] **Step 1.** Write N-F2, N-F3 and N-F4; see them fail.
- [ ] **Step 2.** Move every read of a real file out of the suite body's top and into the cases that need it, so the
  body runs in a world. Take the exit code from `suite_rc`.
- [ ] **Step 3.** Split the cases of the table's second row and convert those of the third and fourth, one at a time,
  each keeping its name; run the suite here after each. Flag the first row's case and the five real parts.
- [ ] **Step 4.** Write the suite's entry in `W3_SUITE_LISTS`, with L1, L9 and L10 among the names that must run; run
  the suite in a scratch world.
- [ ] **Step 5.** `python3 scripts/check-plan-code.py --anchors .`. Every entry whose case was converted still dies by
  the case it names: each shown by hand, and the whole list by CI's shards on the draft pull request. New entries: at
  least one, naming N-F2, N-F3 or N-F4 (the converted `main` case reading the real path again).
- [ ] **Step 6. Register** (done again on `master`'s values if another task merged first; *What can be built at the
  same time*).
  - `WAVE3_CUTS`: cut N holds `scripts/check-features.py`. If `master` has no cut N, add it with this script alone; if
    it has one, add this script to it and keep the others. Cut L keeps the script too (Task 2).
  - `WAVE3_REQUIRED` and W3-2's line: add `w3-features-suite-world`, `w3-features-suite-here` after what is there, in
    the same order in both; take the same two out of `W3_NOT_YET_REQUIRED`.
  - Counts: each of the two suites' docstring count is the number that suite prints; each list's exact count in
    `expected_mutations.py` is that list's length; the fixture-variation lists; the growth line.
  - Read `T` from this pull request's CI run; set the cap.
- [ ] **Step 7.** Commit: `Explain wave 3 checkers Task 4: the check-features suite builds its own trees and names
  what it did not run`.

**FAILS IF** a case is on the NOT-RUN list whose point is not a real file; or more than one case in ten is on it;
or a mutation entry that died before this task survives after it; or the suite here runs fewer cases than the base.

### Task 5: Cut N — `gen-features-page.py` answers for itself

**Files:**
- Modify: `scripts/gen-features-page.py`, `scripts/mutations/gen-features-page.json`,
  `scripts/check-explain-waves.py` (its entry of `W3_SUITE_LISTS`, `WAVE3_REQUIRED`, `W3_NOT_YET_REQUIRED`,
  `WAVE3_CUTS`), `.github/workflows/ci.yml` (W3-2), the pins; the docstring count and fixture-variation list of the
  script and of the instrument
- Test: `python3 scripts/gen-features-page.py --self-test`, here and in a scratch world

**Interfaces:**
- Consumes: `w3-page-suite-world`, `w3-page-suite-here`, `W3_SUITE_LISTS` (Task 1); the script as page Tasks 2, 3
  and 4 leave it; the `fixture_git` names of Task 3.
- Produces: the entry `W3_SUITE_LISTS["scripts/gen-features-page.py"]`; the targets its **Register** step names,
  required.

The suite already prints `  ok     <name>`. Measured on `14e28cef8`, in the world: exit 1, three failures of cases
over the real tree, then an early end (`KeyError: '0010'`, an ADR this repository has and the world has not). With
that lookup made harmless in a scratch copy, 123 of the 127 cases pass there; the other four are those three and
"collect: ADRs come from the node's adrs". Of 122 `check(` sites (127 cases), 7 reach a file only this repository
has (the 7 counted at `789b5359f`, not again); the cap is 12 of 127. The cases page Tasks 2 to 4 added read shipped files only (the seed page, the two
templates and others). Every render reads `.claude/settings.json`, and its absence is allowed.

| Reads a real file today | This plan's reading | Then |
|---|---|---|
| "every REAL tagged row lands under a node…"; "over the REAL tree, every index line's count…"; "over the REAL tree, the nodes that claim no area are exactly these"; the real half of "the page's backlog band lists exactly the rows match_rows places, for every node" | the point is the real tree | NOT-RUN list; the fourth case is split so its fixture half runs everywhere |
| "no chrome id carries the card-id prefix…"; "every card's heading and index line count…"; "collect: ADRs come from the node's adrs" | the point is the page's markup or a rule | converted to a fixture tree and a fixture ADR folder |

**The split case.** The fixture half keeps the name "the page's backlog band lists exactly the rows match_rows places,
for every node", because it runs everywhere and a mutation entry names it: "collect matches the raw cell again instead
of calling match_rows". That entry must die by the fixture half. So the half builds its own tree and its own backlog
(today both halves read the real rows, and `collect` reads the real backlog), with a row that carries two area tags:
matching the raw cell and matching by `match_rows` place it differently. The real half takes a new name, beginning
"over the REAL tree, ", and goes on the NOT-RUN list.

| Case | Input | Expected |
|---|---|---|
| N-P1 (`explain wave 3 cut N:`) | one NOT-RUN-list case with the source marker absent, and a recorder in place of `fixture_git.not_run`; then present with the real tree absent | NOT RUN, named whole; then a failure |
| N-P2 (`explain wave 3 cut N:`) | "collect: ADRs come from the node's adrs", with `DOCS` first pointed at a folder that holds no `adr` | passes: it reads the ADR folder it built |
| the suite, in a world | | exit 4; names equal to the list; no page written anywhere (the file list is unchanged) |
| the suite, here | | exit 0; no fewer cases than the base's; `w3-suites-fresh` and `w3-home-page-unchanged` still met |

- [ ] **Step 1.** Write N-P1 and N-P2; see them fail.
- [ ] **Step 2.** Move the real-tree reads into the flagged cases; convert the three; split the fourth. Take the exit
  code from `suite_rc`.
- [ ] **Step 3.** Write the suite's entry in `W3_SUITE_LISTS`, cases added by page Tasks 2 to 4 included; run the
  suite in a scratch world with a scratch `HOME`.
- [ ] **Step 4.** `python3 scripts/check-plan-code.py --anchors .`; the entry of the split case and those of the three
  converted cases shown to die by hand, the whole list by CI's shards on the draft pull request; new entries, at least
  one naming N-P1 or N-P2.
- [ ] **Step 5. Register** (done again on `master`'s values if another task merged first; *What can be built at the
  same time*).
  - `WAVE3_CUTS`: cut N holds `scripts/gen-features-page.py`. If `master` has no cut N, add it with this script alone;
    if it has one, add this script to it and keep the others. Cuts J, K and M keep the script too.
  - `WAVE3_REQUIRED` and W3-2's line: add `w3-page-suite-world`, `w3-page-suite-here` after what is there, in the same
    order in both; take the same two out of `W3_NOT_YET_REQUIRED`.
  - Counts: each of the two suites' docstring count is the number that suite prints; each list's exact count in
    `expected_mutations.py` is that list's length; the fixture-variation lists; the growth line.
  - Read `T` from this pull request's CI run; set the cap.
- [ ] **Step 6.** Commit: `Explain wave 3 checkers Task 5: the features-page suite runs in a new project and names
  what it did not run`.

**FAILS IF** the suite writes or removes a file in a world; or this repository's features page changes; or a page
target that was met before this task is not met after it.

### Task 6: The acceptance run's four more cases, and the required list complete

**Files:**
- Modify: `scripts/check-explain-waves.py`, its mutation list, its docstring count and fixture-variation list, the pins
- Test: `python3 scripts/check-explain-waves.py --self-test`

**Interfaces:**
- Consumes: `accept_wave3` and its stand-in seams (page Task 5); `checker_seen`, `suite_seen` and their rules
  (Task 1); the nine targets, each required by Tasks 2 to 5.
- Produces: `accept_wave3` with four more steps after the page's own, in the same world: the checker with no goal
  tree (C1 (a)); the three suites, each exit 0 or 4 with its NOT RUN names (C3 (a) to (c)). A case that
  `WAVE3_REQUIRED` holds all nine targets beside the page's (C4 (e)), and that `WAVE3_CUTS` holds cut L's script and
  cut N's three: a merge that dropped one is red nowhere else.

The four steps add no check the targets do not make; they make them in the one world a new reader would have, in
the order they would (the page plan's sentence for its own steps). Each step passes `accept_wave3`'s own `world`, `tree`
and `run` to `checker_seen` or `suite_seen`, and gives what it saw to the target's rule. No step calls a target's fetch,
which would build a second world: a broken acceptance world would then pass.

| Case | Input | Expected |
|---|---|---|
| A6 | the page's stand-ins, and stand-ins that meet the four new steps | accepted; each of the four named in the output after the page's |
| A7 | one stand-in per new step that fails it | not accepted; the output names that step and no later one |
| A8 | `WAVE3_REQUIRED` with any one of the nine targets taken out; then `WAVE3_CUTS` with cut L's one script or any one of cut N's three taken out, the four written out in the case | the case fails and names it, each time |
| A9 | the page's stand-ins, with a runner that records its world and tree, and `wave3_world` made to raise | all four new steps ran over the acceptance run's own world, first tree and runner; no second world was built |

- [ ] **Step 1.** Write A6 to A9; see them fail. The stand-in runner `_standin_w3_gen` answers every call as a page
  generator would; it learns to answer the checker and the three `--self-test` calls. The existing acceptance cases that
  list the steps gain the four names.
- [ ] **Step 2.** Add the four steps over `checker_seen` and `suite_seen`; no second copy of a rule. Remove
  `W3_NOT_YET_REQUIRED`, empty since the last of Tasks 2 to 5; the case that counts the targets says again that every
  one is required, and an entry that names it moves with it.
- [ ] **Step 3.** Suite green; one mutation per new step; pins and counts; the growth line. W3-2 gains no target here,
  so its cap does not move.
- [ ] **Step 4.** Commit: `Explain wave 3 checkers Task 6: one command accepts the page and the checkers in an
  empty folder`.

**FAILS IF** the command accepts with any one new step's stand-in failing; or a target of C1 to C4 is not on W3-2's
list when this task merges; or a script of cut L or cut N is not in `WAVE3_CUTS` then.

### Task 7: The second acceptance run and its record

**Files:**
- Modify: `docs/marketplace/wave-3-acceptance.md` (page Task 6 created it), `docs/marketplace/spend-log.md`,
  `docs/roadmap-to-launch.md`, `docs/backlog.md` (then `python3 scripts/gen-backlog-page.py --self-test`)

**Interfaces:**
- Consumes: `accept_wave3` (Task 6), through the command line only.
- Produces: nothing a later task reads.

- [ ] **Step 1.** On `master`, after Task 6's merge: `python3 scripts/check-explain-waves.py --wave 3 --acceptance
  --world <a new empty temporary folder>`. This is the one local run of the instrument this plan asks for.
- [ ] **Step 2.** Add a second section to the record: the commit, the command, the whole output, the names each
  suite reported NOT RUN, and who read it and when. The first run's section is not edited.
- [ ] **Step 3.** C3 (f): quote the CI run of Task 5's pull request whose mutation sweep passed, by its run id, and
  the three lists' lengths beside the base's.
- [ ] **Step 4.** Spend log, section *Wave 3*: the run rows; two calibration rows, cuts L and N against 6.5 h
  priced and component work against 2.5 h priced, each with its ratio and grade, beside the 2.11 used here.
- [ ] **Step 5.** Tick the roadmap step; mark points (2) and (4) of backlog #1047 answered and, if page Task 6
  marked (1) and (3), close the row; run the checks of *Before every push*.
- [ ] **Step 6.** Commit: `Explain wave 3 checkers Task 7: second acceptance record at <commit>, calibration rows,
  ticks`.

**FAILS IF** the record's second section names no commit; or its quoted output does not end in the accepted line;
or it quotes no passing sweep run for C3 (f).

---

## Every done item, and what shows it

| Done item | Task that makes it true | Shown by |
|---|---|---|
| C1 (a) exit 0, one `feature map: ` line, the tree's count, `no goal tree` | 2 | `w3-no-goal-tree`; case L1; S1, S2. Not a done item, and held by L9 and L10: a faulting run with neither file says it too |
| C1 (b) one more node, the count one higher | 2 | `w3-no-goal-tree`; S1, S2, S11 |
| C2 rows 1 to 44 | 2 | `w3-checker-situations`, one result per row; S3, S4; rows 7, 8, 9 and the fault-and-refusal order also as L3, L4, L5, which hold before and after; row 2's world also as L9 |
| C3 (a) printed NOT RUN names are the list | 3, 4, 5 | the three `…-suite-world` targets; S7, S8 |
| C3 (b) ran plus NOT RUN is the written number; all that ran passed; must-run names ran | 3, 4, 5 | the same targets; S7, S8 |
| C3 (c) exit 4 or 0 by the list; no traceback | 3, 4, 5 | the same targets; S8; `fixture_git.suite_rc` |
| C3 (d) every case on exactly one list; at most one in ten NOT RUN | 3, 4, 5 | the three `…-suite-here` targets; S9, S10 |
| C3 (e) the world's file list unchanged | 3, 4, 5 | the `…-suite-world` targets; S8 |
| C3 (f) CI's sweep passes; the lists no shorter than the base's; each `expect` a case that runs here | 3, 4, 5 | CI's sweep on each pull request (CI's observation); the lengths and the `expect` names by the `…-suite-here` targets; quoted in Task 7 |
| C4 (a) here, three suites exit 0, no fewer cases than the base's | 3, 4, 5 | the `…-suite-here` targets against `WAVE3_CHECKERS_BASE_COUNTS` |
| C4 (b) here, both checkers exit 0 | holds; kept by every task | `w3-checkers-here` (the page plan's, required) |
| C4 (c) a new CI step refuses a missing goal-tree file | 2 | pin W3-3; `w3-goal-tree-step`; L7, L8; S5, S6 |
| C4 (d) the acceptance command passes, and the record holds the second run | 6, 7 | a person's reading; the record's second section |
| C4 (e) W3-2 requires C1 to C4 | 2 to 5; held by 6 | the literal set of Task 1, then case A8; `pin_red` over W3-2 |

## The three points spec §4 carried to the plan

1. **Which mutation entries cut L re-binds.** One, named in Task 2 Step 3. Measured with the prototype: every
   anchor still resolves once (`--anchors .`), because anchors match as text; that entry's edit would leave an
   empty `if`, so it is rewritten. The entry on the `done_problems` call is untouched: the cut does not change that
   line. No `--mutate` was run.
2. **Which real files each suite reads.** Tasks 3, 4 and 5 hold the lists: 1 of 38, 15 sites of 113, 7 sites of 121.
   Only `check-features.py` is over one in ten, and its excess is cases about `main`, which are converted. **So
   C3 (d) stands as written and the spec needs no correction for it.**
3. **A tree fault and a refusal in one world.** The refusal is printed alone, exit 2, today and with the
   prototype (neither file, an area claimed twice and a well-formed `done:` line; and threads only with a fault).
   Case L5 holds it.

## Backlog #1047, the two points left for this plan

- **(2) A situation for the warning about a row with no kind.** Rows 45 and 46 of `W3_SITUATIONS` (Task 1).
- **(4) A fact row for the sentence about today's CI step.** The sentence under *Wiring pins*, which names the step
  `Feature map` of job `verify-1` by its command.

## Points that would change the spec

1. **The plan was written before the page build merged.** Settled: the coordinator changed the spec's §2 on 2026-12-27
   to ask for the re-run before the first task is dispatched, not before the plan's first commit.
2. **C4 (a)'s base commit.** Settled: page Task 6 merged as `3c9ac043d`, and the coordinator named `14e28cef8`, one
   merge later, in G0 Step 3. No task here merged before it, so C4 (a) stands as written.
3. **C1 names "the template tree".** Settled: the template is on this branch, the recipes take its names (Task 1), and
   all 44 rows were run over it; neither the template nor a demand of the spec changes.
4. **F70 has moved.** Settled: the spec's F70 and C4 (e)'s "Before" now say that W3-2 exists and requires none of C1 to
   C4; the demand is unchanged.

## Human steps

None before Task 7. In Task 7 a person reads the acceptance output and the NOT RUN names (C4 (d)), and the record
says who and when. C3 (f) is CI's observation, quoted by run id.

## Before every push

As the page plan: every `python3 scripts/check-*` step of `ci.yml`, taken from the file, except two kinds that only CI
runs: the mutation sweep (`check-plan-code.py --mutate .` and its `--plan-shards` job) and the instrument's `--wave
<n> --run` steps; `check-review-recorded` for the branch; `python3 scripts/check-plan-code.py --anchors .`; then,
after the commit, `python3 scripts/check-ask-store.py --base origin/master`, whose message must begin `ok — `.

## Post-Plan Gate

The checklist's steps (`docs/process-checklists.md` → *Post-Plan Gate Checklist*), review ids
`explain-w3-checkers-plan-r<N>-claude`, `-codex`, `-coordinator`. Reviewers are asked to REFUTE:

1. Every lettered observation of C1 to C4 has a target or a named person's reading that fails when it is false,
   required by the end of Task 6, and a case in a named task.
2. No task consumes a name a later task produces (`python3 scripts/check-plan-task-order.py <this file>`).
3. With cut L, no world that holds exactly one goal-tree file, or an unreadable one, exits 0.
4. In this repository, with both goal-tree files present, no command prints or exits differently after Task 2.
5. No case is on a NOT-RUN list whose point is not one of this repository's real files, and each list is at most
   one case in ten.
6. Every target is required by the task whose code first makes it pass, and by no earlier one.
7. The prices sum to 9.0 h and no task is unpriced; G0 is stated as outside them.
8. No task adds a mutation target, a second NOT RUN mechanism, or a script.

## Choices the spec left open, and what this plan chose

| Choice | Chosen | Why | Kind |
|---|---|---|---|
| C4 (c)'s "one command" | `python3 scripts/check-features.py --goal-tree` | The rule "is a goal tree kept" then lives in one function with one suite and one mutation list; a new script would be a new mutation target and a new shipped-or-not question. Probed: 0, 2, 2, 2 over the four states, naming each missing file. | structural |
| What "a file there" means | `os.path.lexists` at either path | A dangling link or a folder at the path is something the project put there; it is refused as today, not read as "no goal tree". Probed with a dangling link. | structural |
| The order of a fault and a refusal | as today: the refusal alone | Changing it is not asked by any done item, and row 7 depends on it. | structural |
| How a suite reports NOT RUN | `fixture_git.not_run` and `suite_rc` | Wave 2 built them for this, and the instrument's rule for exit 4 already reads their lines. | structural |
| Where the lists live | `W3_SUITE_LISTS`, literals in the instrument, one entry per suite | The spec says the instrument holds them, written out. One entry per suite lets Tasks 3, 4 and 5 not overlap. | structural |
| One target or many for the suites | two rules, three suites, six targets | Each suite's targets are required by the task that makes them pass; one target for all three would stay unrequired until Task 5. | structural |
| Cut N in one pull request or three | three, one per suite | They share no script; the smallest (`check-anchors.py`) goes first and fixes the pattern. | transitional |
| Backlog #1047 point (2) | two more situations, 45 and 46, in the same target | The spec's review left it to the plan; it adds two rows and no done item. | structural |
| The base commit of C4 (a) | `14e28cef8`, the last commit of `master` before this plan's first change, held as `WAVE3_CHECKERS_BASE` | It meets the spec's words, and it counts the case PR #812 added after page Task 6; with that task's own merge as the base, the case could be dropped unseen. `WAVE3_BASE` stays the page's own. | structural |
| The cap for the tree's node count | counted by the instrument from the tree text | A count asked of the checker would agree with the checker by construction. | structural |

## What was run for this plan, and what was not

All in a scratch folder: a `git archive` copy of this branch with its own `git init`, a scratch `HOME`, and a world
staged by the instrument's own `wave3_world` data. Two runs: 2026-12-26 at `4d0947b61`, before the template existed,
and 2026-12-27 at `789b5359f` (gate G0), where the world has 19 files and its tree is the shipped template.

**Run at `14e28cef8`** (gate G0 again, 2026-12-27): every row of the spec's §3; the three suites there and at
`3c9ac043d`, each in a copy; the three lists' lengths; the 44 situations and row 45 over the shipped template, today
and with the prototype of cut L. Everything else below was not run again there.

**Run at `789b5359f`:**
- The 42 rows of the spec's §3, each by its own command.
- All 44 situations and rows 45 and 46 over the shipped template, today and with a prototype of cut L in `main` of a
  copy of `scripts/check-features.py`, with the fact rows' names and with the template's (Task 1 holds the results).
- One more node, two recipes: `built` with no area (exit 1), `absent` with `expected-because:` (exit 0, 5 nodes).
- The three suites in the world today, with their output and the world's file list before and after.
- The three suites here, with a passed-line print added to a copy of `check-features.py`: every name distinct; every
  `expect` of the three mutation lists is a printed name.
- Which cases of `gen-features-page.py` reach a real file, two ways that agree: an audit hook recording each opened
  path with its call chain, and a static pass over the `check(` calls.
- `check-plan-code.py --anchors .` resolves every anchor. Timings on the build machine.

**Run at `4d0947b61` only** (both checkers are byte for byte the same at `789b5359f`):
- The fault-and-refusal order, three extra worlds (neither file with a fault and a `done:` line; threads only with
  a fault; a dangling link); one more node that is `absent` with no reason (a fault).
- The prototype of cut L here: the suite 132 of 132; the plain run unchanged; every anchor resolves.
- `--goal-tree` in a second prototype, four states, plain and flagged.
- Which cases of `check-features.py` (15 sites) and `check-anchors.py` (1) reach a real file, the same two ways. Not
  measured again: the scripts have not changed, but the data files they read may have.

**Not run:**
- The faulting run's sentence (cases L9 and L10). Round 3's Codex half ran a prototype of cut L with neither file and
  an area claimed twice: exit 1, the fault, and no word of the skipped checks. That `main` returns before its summary
  line was read in the script; no prototype of the new line was run.
- Any mutation (`--mutate`), so "re-bind one entry" is read from the anchors, not from a kill.
- `check-explain-waves.py --run` or `--acceptance`, and any fetch of the new targets: none is written.
- A prototype of cut N: no suite was made to exit 4 in the world. The NOT-RUN lists are this plan's reading of the
  probe, and the builder confirms each by reading the case.
- Today's `check-features.py --goal-tree`: read from the script's last line (an unknown flag runs `main`) and the
  plain runs, not run. Cut L's flag was not run again at `789b5359f`.
- Any CI timing, W3-2's duration with the new targets included.

**Bounds of the real-file probe.** The audit saw only the paths the suites took in this repository; the static
pass follows names, so a real file reached through a name it did not follow is missed. A missed one shows up as a
failing case in Task 3, 4 or 5's world run, which is why each of those tasks runs the suite in a world before it
writes its lists.

## Self-review notes

- Every done item of the spec's §1 has a row in *Every done item, and what shows it*; C3 (f) and C4 (d) are marked
  as CI's and a person's, as the spec marks them.
- No task repeats page-plan work: `w3-checkers-here`, `w3-suites-fresh`, the subset, the closure and W3-1 are used,
  not rebuilt.
- Backlog #1077: every task that adds a case names the docstring count and the per-file list, the instrument's
  included. Backlog #1083: whole
  values, a clear end, an adjacent negative (S2's `14 nodes`, L2, S8's exit 0 with a NOT RUN line).
- The prices are the spec's 9.0 h; only the split of 4.5 h and of 1.0 h is this plan's, and it says how.
- Weakest part: Task 4's conversion list. It is a reading by name, and a `main` case may turn out to need a real
  file for a reason the name does not say.
