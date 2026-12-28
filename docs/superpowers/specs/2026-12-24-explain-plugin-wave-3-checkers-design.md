# Explain-plugin wave 3, the checkers — the tree checker and three suites answer in a new project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** 🟢 APPROVED by the owner 2026-12-25, with every recommended answer. Nothing is implemented. Review id `spec-explain-wave-3-checkers`.
Wave 3 is two specs. The other, [the page spec](2026-12-24-explain-plugin-wave-3-design.md), ships the features
page and declares the `explain-wave-3` subset. **This spec waits for the page spec's build** where §2 says.
Open decisions are the questions of §5.

**What the figures rest on.** A statement about how the code behaves today is a row of §3, cited as `[F19]`,
run on 2026-12-24 and again on 2026-12-27, at the commits §3 names. All else says what a person will observe
after the work, what is decided, or what it costs. The hours are argued, not run.

## In plain words

The page spec puts three components into a new project: the features page generator, and the two checkers its
closure reaches, `check-features` and `check-anchors` [F3]. It claims only the page. This spec makes two more
things true there.

| # | In a new project today | After this spec is built | Files | Hours |
|---|---|---|---|---|
| L | `check-features` refuses unless two goal-tree files exist, whatever the tree holds [F19] [F20] [F21] [F22] | a project with neither file keeps no goal tree: the checker says so, and checks the tree | `check-features.py`, its mutation list `scripts/mutations/check-features.json`, the pin file `scripts/mutations/expected_mutations.py`, one line of `scripts/sweep-growth.jsonl` [F72], the new CI step of C4 (c) | 2.0 |
| N | each of the three suites exits 1 [F31] [F32] [F33] | each suite builds its own fixtures and exits 0, or exits 4 naming the cases that need one of this repository's real files; each prints every case that ran by name, in the form the instrument reads, which one of the three does today [F84]; none has fewer cases here | the three scripts, their mutation lists, the pin file, one line of `scripts/sweep-growth.jsonl` [F72] | 4.5 |

The cases C1 to C4 are added to the wave instrument, and entries for them to its own mutation list,
`scripts/mutations/check-explain-waves.json`, with the pin file. The cut that makes a case true also adds it to
the required cases of the page spec's CI step (its P1 (e)), and to the instrument where it repeats that list.

- **Subset**: the named list of components a wave ships, declared in `docs/marketplace/components.json`.
- **Goal-tree files**: `docs/goal-threads.md` and `docs/goal-tree-answers.json`. The goal tree is wave 4.
- **Fixture**: an input a suite makes for itself in a scratch folder.
- **NOT RUN**: a case that was skipped and says so by name; a suite with any such case exits 4, not 0.
- **Mutation**: a deliberate fault a suite must catch. Each script has a list of them, each naming its case; the
  **pin file** holds each list's count, and CI's **mutation sweep** applies the entries and runs the suites.

`check-anchors` stays a library (Q1): its suite is claimed, its plain run in another project is not.

## 1. Goal, and what "done" means

**Goal.** In a repository that has only the wave-3 subset installed and keeps no goal tree, a person runs
`check-features` and is told the faults it finds in their feature tree, and runs any of the three suites and learns
which cases ran.

**Done** is four items, written for the recommended answers of §5. Each is a named case of the wave instrument
(`scripts/check-explain-waves.py --wave 3`) run on the merged tree; C3 (f) and C4 (d) alone are read by a
person. **An item FAILS IF any of its lettered observations is false.** "Before" is what the same
check gives today; a part no row ran says NOT RUN. "The world" is the page spec's: an empty git repository
holding only the files of the subset, its own `HOME`, and `docs/backlog.md` and `docs/features.md` copied from
the two shipped templates.

- **C1. The tree checker runs with no goal tree.** The world holds neither goal-tree file.
  (a) `python3 scripts/check-features.py` exits 0 and prints one line that begins `feature map: ` with the
  template tree's node count and holds the words `no goal tree`.
  (b) With one more node added to the tree, it exits 0 and the count is one higher.
  Before: (a) red, exit 2 [F19]. (b) NOT RUN.
- **C2. With "no goal tree" said, each place the checker reports from still reports.** `main` collects faults
  from ten functions and has six refusals [F86]. Each has a situation below with neither goal-tree file and one
  with both, except the reports about those two files, which need a file there. One fault stands for its
  function; the function's other messages are left to the suite, run here (C4 (a)). Each number is one run of
  `check-features.py` in a fresh copy of the world. FAILS IF a run's exit code is not the one in column A, or its
  output lacks words column A says it must hold, or holds words column A says it must not. Before: the Today
  column; red: 1 to 6, 27, 29, 31 and 33. B and C are Q2's options.

| # | The goal-tree files, and the tree | Today | A (recommended): exit code; words the output must hold; after MUST NOT, words it must not hold | B — ship two empty files | C — stays a library |
|---|---|---|---|---|---|
| 1 | neither file; a sound tree | Exit 2 [F19]. | 0; `feature map: ` and `no goal tree` | Exit 2, naming the two shipped files. Once both are copied: exit 0 [F78]. | As today. |
| 2 | neither; an area claimed by two nodes | Exit 2 [F20]. | 1; `onboarding` | Exit 2, as row 1. Once both are copied: exit 1, naming it [F79]. | As today. |
| 3 | neither; a backlog row whose area no node claims | Exit 2 [F21]. | 1; `billing` | As row 2 [F79]. | As today. |
| 4 | neither; a `state:` value outside the grammar | Exit 2 [F74]. | 1; `state 'weird'` | As row 2 [F79]. | As today. |
| 5 | neither; a node with no `for:` line | Exit 2 [F74]. | 1; ``no `for:` line`` | As row 2 [F79]. | As today. |
| 6 | neither; a malformed `done:` line | Exit 2 [F22]. | 1; ``malformed `done:` line`` | As row 2 [F79]. | As today. |
| 7 | neither; a well-formed `done:` line | Exit 2, naming the threads file [F56]. | 2; `goal-threads.md`. A `done:` line cites a request recorded in the threads file, so it cannot be checked without one: the one case where a project with no goal tree is refused. | Exit 2, as row 1. Once both are copied: still exit 2, the empty threads file holding no `## GOAL` heading [F78]; with a heading, exit 1 until the file records the request [F56]. | As today. |
| 8 | the threads file only | Exit 2, naming the answers file [F23]. | 2; `goal-tree-answers.json` | As today. | As today. |
| 9 | the answers file only | Exit 2, naming the threads file [F24]. | 2; `goal-threads.md` | As today. | As today. |
| 10 | both, sound | Exit 0; the line says nothing of a goal tree [F25]. | 0; `feature map: `; MUST NOT: `no goal tree` | As today. | As today. |
| 11 | both; the threads file names a node the tree lacks | Exit 1 [F26]. | 1; `omega-node` | As today. | As today. |
| 12 | both; the answers file names a node the tree lacks | Exit 1 [F27]. | 1; `omega-node` | As today. | As today. |
| 13 | both; the answers file is not JSON | Exit 2 [F28]. | 2; `is not JSON` | As today. | As today. |
| 14 | both; the answers file is JSON with no `answers` list | Exit 2 [F75]. | 2; ``holds no `answers` list`` | As today. | As today. |
| 15 | both; the answers file is not UTF-8 text | Exit 2 [F76]. | 2; `goal-tree-answers.json UnicodeDecodeError` | As today. | As today. |
| 16 | the threads file, and a folder where the answers file belongs | Exit 2 [F76]. | 2; `goal-tree-answers.json IsADirectoryError` | As today. | As today. |
| 17 | both; the threads file is not UTF-8 text | Exit 2 [F77]. | 2; `goal-threads.md cannot be read (UnicodeDecodeError)` | As today. | As today. |
| 18 | the answers file, and a folder where the threads file belongs | Exit 2 [F77]. | 2; `goal-threads.md cannot be read (IsADirectoryError)` | As today. | As today. |
| 19 | both, the threads file empty; a sound tree | Exit 0 [F78]. | 0; `feature map: `; MUST NOT: `no goal tree` | As today. | As today. |
| 20 | both, the threads file empty; a well-formed `done:` line | Exit 2 [F78]. | 2; ``holds no `## GOAL` heading`` | As today. | As today. |
| 21 | both; an area claimed by two nodes | Exit 1 [F52]. | 1; `onboarding` | As today. | As today. |
| 22 | both; a backlog row whose area no node claims | Exit 1 [F51]. | 1; `billing` | As today. | As today. |
| 23 | both; a `state:` value outside the grammar | Exit 1 [F53]. | 1; `state 'weird'` | As today. | As today. |
| 24 | both; a node with no `for:` line | Exit 1 [F54]. | 1; ``no `for:` line`` | As today. | As today. |
| 25 | both; a malformed `done:` line | Exit 1 [F55]. | 1; ``malformed `done:` line`` | As today. | As today. |
| 26 | both; a well-formed `done:` line the threads file does not record | Exit 1 [F56]. | 1; `records no such request` | As today. | As today. |
| 27, 28 | neither file; then both; a backlog row that cannot be read | Neither: exit 2. Both: exit 1 [F87]. | 1; `cannot read as a row`. Both runs. | Neither: as row 2 [F87]. Both: as today. | As today. |
| 29, 30 | neither file; then both; a backlog row whose parent row does not exist | Neither: exit 2. Both: exit 1 [F87]. | 1; `` `part of: backlog #99` names a row that does not exist ``. Both runs. | Neither: as row 2 [F87]. Both: as today. | As today. |
| 31, 32 | neither file; then both; two nodes with one name | Neither: exit 2. Both: exit 1 [F87]. | 1; `is a duplicate of the node`. Both runs. | Neither: as row 2 [F87]. Both: as today. | As today. |
| 33, 34 | neither file; then both; an ADR number with no file, another ADR being there | Neither: exit 2. Both: exit 1 [F87]. | 1; `` holds no `0001-*.md` ``. Both runs. | Neither: as row 2 [F87]. Both: as today. | As today. |
| 35, 36 | neither file; then both; no `docs/features.md` | Exit 2, both runs [F88]. | 2; `features.md is missing`. Both runs. | As today. | As today. |
| 37, 38 | neither file; then both; no `docs/backlog.md` | Exit 2, both runs [F88]. | 2; `backlog.md is missing`. Both runs. | As today. | As today. |
| 39, 40 | neither file; then both; a feature tree with no node | Exit 2, both runs [F88]. | 2; `declares no nodes`. Both runs. | As today. | As today. |
| 41, 42 | neither file; then both; a backlog with no area | Exit 2, both runs [F88]. | 2; ``no `(area)` tags parsed``. Both runs. | As today. | As today. |
| 43, 44 | neither file; then both; an `adrs:` line, and no ADR file at all | Exit 2, both runs [F88]. | 2; `so no ADR number can be checked`. Both runs. | As today. | As today. |
| — | not a run of C2 (C4 (c) observes it): this repository, if both files were deleted | NOT RUN. | The checker alone exits 0; the CI step of C4 (c) fails, naming both files. | Exit 2. | Exit 2. |

- **C3. Each suite answers for itself.** In the world, each of `gen-features-page.py`, `check-features.py` and
  `check-anchors.py` is run with `--self-test`. The instrument holds, written out for each suite: its number of
  cases; the exact names of the cases that do not run in the world (its NOT-RUN list), which may only be cases
  whose point is one of this repository's real files; and the exact names of the cases that must run, as it
  does for one wave-2 suite today [F81].
  (a) The names a suite prints as NOT RUN are exactly the names on its NOT-RUN list.
  (b) The cases that ran plus those NOT RUN are its written number; all that ran passed; every must-run name ran.
  (c) It exits 4 if its NOT-RUN list is not empty and 0 if it is empty, and prints no traceback; the
  instrument's rule for exit 4 is that of waves 1 and 2 [F50].
  (d) Every case is on exactly one of the two lists, and a NOT-RUN list holds at most one case in ten.
  (e) The list of files in the world, `__pycache__` folders set aside, is the same before and after each suite.
  (f) On the pull request, CI's mutation sweep passes with the three lists holding no fewer entries than at
  C4's base commit, each still naming a case that runs here. This is CI's observation [F72]; the instrument runs
  no mutation.
  Before: (a) no suite names a case as NOT RUN [F83]. (b) and (c) red for all three, exit 1 [F31] [F32] [F33].
  (d) NOT RUN: neither list is written yet. (e) holds [F80]. (f) NOT RUN; the lists hold 129, 81 and 17 entries
  [F44].
- **C4. Here, the suites and both checkers still pass, and the page is still met.**
  (a) Here, the three suites exit 0, none with fewer cases than at this spec's base commit: one commit of
  `master` from after the page spec's build merged and before this build's first change. The plan chooses it, the
  instrument holds it, and every later run compares with the same one; the page spec's P7 keeps its own.
  (b) Here, `check-features.py` and `check-anchors.py` exit 0.
  (c) A new CI step runs one command, which the instrument also runs on scratch copies of this repository's
  `docs`: it exits 0 with both goal-tree files there; with either one removed, and with both removed at once, it
  exits non-zero and names each file that is gone. It is not today's step that runs `check-features.py`: after
  cut L that command exits 0 with both gone.
  (d) `check-explain-waves.py --wave 3 --acceptance --world <empty dir>` passes on the merged tree, the page
  spec's eight items included, and `docs/marketplace/wave-3-acceptance.md` records this second run, with its
  commit. This is a person's observation of the instrument's run, and no case of the instrument.
  (e) The page spec's CI step (its P1 (e)) requires C1 to C4 as well.
  Before: (b) holds [F7]; the three suites exit 0 [F6]. (e) red: CI has a step for wave 3, and it requires none of
  C1 to C4 [F70]. NOT RUN: the case counts, (c) and (d).

**Not claimed by these items:** that `check-anchors` run plainly works in another project (Q1); that a case
reported NOT RUN is evidence about the new project; anything about the goal tree itself.

## 2. Scope, hours, and where this waits for the page

| Part | What | Argued hours |
|---|---|---|
| Set | the cases C1 to C4 in the instrument, red where §1 says red; the 44 situations and the written lists | 1.5 |
| Cuts L, N | the table above, with the instrument's entries and the required cases | 6.5 |
| Run | the acceptance run a second time, and its record | 1.0 |
| | **Total, this spec** | **9.0** |
| | the page spec | 14.5 |
| | **Both** | **23.5** |

All hours are **argued**, in the inventory's unit (agent-run hours, review to the round cap included); nothing
was run to price them. Before their first review the two specs were argued at 18.5 h; the review's fixes add
5.0 h, 2.5 h of it here: the situations and the written lists, 1.0 h; the mutation work of cut N, 0.5 h; the
instrument's own entries and the required cases, 0.5 h, in cut L; the printed case names, 0.5 h, in cut N.

**Out of scope.** The page (the page spec). The goal tree and its pages (wave 4). Making the `check-anchors`
audit configurable (Q1). Any other reader of the goal-tree files: in the world only `check-features.py` reads
the project's; `gen-features-page.py` names them in a fixture of its self-test only [F64].
The public bar (owner, 2026-11-23, 2026-12-18, 2026-12-19: next project first).

**Staging.** Slices, in order: the red cases; L; N; the acceptance run; the record.

- **The red cases and cut L wait.** The cases are cases of wave 3 of the instrument, which the page spec adds;
  building L before them would need a plan of its own for 2.0 h of work.
- **Cut N waits.** It edits `gen-features-page.py`, which the page spec's three cuts edit, and its world is
  staged from the subset and the template the page spec declares.
- **The acceptance run waits.** It is the page's run with four more cases (C4 (d)).

The rows of §3 are run again on `master` after the page spec's build merges and before the first task is
dispatched, and a row that moves is corrected here first. FAILS IF §3 names a commit older than that merge when
the first task is dispatched. (The coordinator's decision, 2026-12-27: this was tied to the plan's first commit;
the purpose of the re-run is unchanged.) Runs are logged in `docs/marketplace/spend-log.md` under wave 2's rules
(Q10-C, Q11-A).

## 3. Facts

On 2026-12-27, with the page spec's build merged, every row was run on `14e28cef8`, a commit of `master`: F84 had
moved by one case and holds that commit's value here, and the other 41 rows held. Earlier that day they were run
on `789b5359f`, a branch commit that holds the page spec's build but for its last task: F44, F52 to F56, F64, F70,
F72, F80, F81 and F84 had moved from the first run, and were corrected here. One held row,
F51, looks for a page in `home/explainers`, where the generator no longer writes in these worlds; `docs/explainers`
was looked at too and held no features page.

The first run was on 2026-12-24: F83 and F84 on commit `d248a7b5e`; F86 to F88 on `33feee4f6`; F7, F70, F72 and
F74 to F81 on `30f7f8801`; the rest on `8f77bff09`. `git diff --stat ab5a8ba71 33feee4f6 -- scripts .claude .github
docs/marketplace` printed nothing; `ab5a8ba71` was `master` then. Both runs had a scratch `HOME`, and each output
is pasted as it came. `[…]` marks whole lines cut. `<repo>` is the checkout, `<world>` the scratch world,
`<scratch>` an empty scratch folder. A row both specs use has one number.

- **R** rows run in `<repo>` with `HOME` set to an empty scratch folder and `EXPLAINER_SERVE_ROOT` unset.
- **W** rows start a new world. **+** rows continue in the world of the row above in this table, as that row
  left it. World rows run with `HOME=<world>/home` (an empty folder) and
  `EXPLAINER_SERVE_ROOT=<world>/docs/explainers` (not created).
- The world is built by `python3 mkworld.py <repo> <world> tree.md`. Both files are printed in §3 of the page
  spec and are not repeated here. The builder adds the three components to wave 2's subset, and the tree is a
  stand-in of four nodes and 20 lines; a `features.md:N` in an output is a line of it, or one the row added.
- `<scratch>/both.sh` is one line: `printf '## GOAL alpha-node\n- fix · backlog #1 · the welcome screen\n' >
  docs/goal-threads.md; echo '{"answers": []}' > docs/goal-tree-answers.json; python3 scripts/check-features.py;
  echo "exit $?"; rm docs/goal-threads.md docs/goal-tree-answers.json`
- `<scratch>/empty.sh` is one line, option B's two files: `: > docs/goal-threads.md; echo '{"answers": []}' >
  docs/goal-tree-answers.json; python3 scripts/check-features.py > out.txt 2>&1; echo "exit $?"; head -2 out.txt
  | cut -c1-75; rm docs/goal-threads.md docs/goal-tree-answers.json out.txt; git checkout -q docs`

| Id | In | What is true on this commit | Command | Output |
|---|---|---|---|---|
| F3 | R | each of the three reaches 10 or 11 components, and only the three lie outside wave 2 | `for c in gen-features-page check-features check-anchors; do python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json $c --subset explain-wave-2 \| grep -E '^outside\|components,'; done` | `outside: check-anchors`<br>`outside: check-features`<br>`outside: gen-features-page`<br>`gen-features-page: 11 components, 7.5 h next-project, 34 h public`<br>`outside: check-anchors`<br>`outside: check-features`<br>`check-features: 10 components, 6.5 h next-project, 29 h public`<br>`outside: check-anchors`<br>`outside: check-features`<br>`check-anchors: 10 components, 6.5 h next-project, 29 h public` |
| F6 | R | five suites pass in this repository | `for s in gen-features-page check-features check-anchors brief-compose page_markup; do python3 scripts/$s.py --self-test > /dev/null 2>&1; echo "$s exit $?"; done` | `gen-features-page exit 0`<br>`check-features exit 0`<br>`check-anchors exit 0`<br>`brief-compose exit 0`<br>`page_markup exit 0` |
| F7 | R | both checkers pass in this repository | `python3 scripts/check-features.py > /dev/null; echo "exit $?"; python3 scripts/check-anchors.py > /dev/null; echo "exit $?"` | `exit 0`<br>`exit 0` |
| F19 | W | the tree checker refuses a project with neither goal-tree file | `python3 scripts/check-features.py` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>exit 2 |
| F20 | + | an area claimed by two nodes gets the same refusal | `sed -i '' 's/^areas: (docs)/areas: (docs), (onboarding)/' docs/features.md; python3 scripts/check-features.py` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>exit 2 |
| F21 | + | so does a row whose area no node claims | `git checkout -q docs/features.md; sed -i '' 's/(site\/print)/(billing)/' docs/backlog.md; python3 scripts/check-features.py` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>exit 2 |
| F22 | + | so does a node with a `done:` line | `git checkout -q docs/backlog.md; printf 'done: the welcome screen ships\n' >> docs/features.md; python3 scripts/check-features.py` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>exit 2 |
| F23 | + | the threads file alone: refused for the answers file | `git checkout -q docs/features.md; printf '## GOAL alpha-node\n- fix · backlog #1 · the welcome screen\n' > docs/goal-threads.md; python3 scripts/check-features.py` | `` CANNOT RUN — <world>/docs/goal-tree-answers.json FileNotFoundError, so G2 cannot check its `goal:` keys. Treat this as NOT RUN. ``<br>exit 2 |
| F24 | + | the answers file alone: refused for the threads file | `rm docs/goal-threads.md; echo '{"answers": []}' > docs/goal-tree-answers.json; python3 scripts/check-features.py` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>exit 2 |
| F25 | + | both files: passes | `printf '## GOAL alpha-node\n- fix · backlog #1 · the welcome screen\n' > docs/goal-threads.md; python3 scripts/check-features.py` | `feature map: 4 nodes (3 built, 0 absent, 1 stateless); 4 backlog areas all claimed exactly once`<br>exit 0 |
| F26 | + | the threads file names a node the tree lacks | `printf '## GOAL omega-node\n' >> docs/goal-threads.md; python3 scripts/check-features.py` | `FAILED — 1 feature-map problem(s):`<br>``   ✗ goal-threads.md:3: the heading `omega-node` names no node of docs/features.md — a name is born as a node there (a `proposed:` line marks one awaiting the owner's pick) ``<br>exit 1 |
| F27 | + | the answers file names a node the tree lacks | `printf '## GOAL alpha-node\n- fix · backlog #1 · the welcome screen\n' > docs/goal-threads.md; echo '{"answers": [{"key": "goal:omega-node", "asked": "12-24 09:00", "q": "q", "a": "a"}]}' > docs/goal-tree-answers.json; python3 scripts/check-features.py` | `FAILED — 1 feature-map problem(s):`<br>``   ✗ goal-tree-answers.json answer 1: the key's goal `omega-node` names no node of docs/features.md — a name is born as a node there (a `proposed:` line marks one awaiting the owner's pick) ``<br>exit 1 |
| F28 | + | the answers file is not JSON | `echo '{' > docs/goal-tree-answers.json; python3 scripts/check-features.py` | `` CANNOT RUN — <world>/docs/goal-tree-answers.json is not JSON (Expecting property name enclosed in double quotes), so G2 cannot check its `goal:` keys. Treat this as NOT RUN. ``<br>exit 2 |
| F29 | W | the anchors audit refuses without the data file | `python3 scripts/check-anchors.py` | `CANNOT RUN — <world>/docs/backlog-page.json is missing, so G3 cannot be checked. Treat this as NOT RUN.`<br>exit 2 |
| F30 | + | given the data file, it fails on a floor of 22 documents | `echo '{"roots": {}, "depends": {}}' > docs/backlog-page.json; python3 scripts/check-anchors.py` | `FAILED — 3 anchor problem(s):`<br>[…]<br>`  ✗ CANNOT RUN — no directory at docs/superpowers/specs`<br>`  ✗ CANNOT RUN — no directory at docs/superpowers/plans`<br>`  ✗ only 0 documents carry a valid anchor header, below the floor of 22 — a header was deleted, or FLOOR is wrong`<br>[…]<br>exit 1 |
| F31 | W | the `gen-features-page` suite does not pass in the world | `python3 scripts/gen-features-page.py --self-test > out.txt 2>&1; echo "exit $?"; grep -E 'FAIL\|passed$' out.txt \| cut -c1-110` | `exit 1`<br>`  [FAIL] every REAL tagged row lands under a node, and only under tags the backlog filter gives it: got (False`<br>`  [FAIL] over the REAL tree, every index line's count is the card's own open-row count, by severity: got (Fals`<br>`  [FAIL] over the REAL tree, the nodes that claim no area are exactly these: got ['site'] want ['cloud-sync', `<br>`  [FAIL] the suite ended early: a raise outside any case: got RAISED KeyError: '0010' at gen-features-page.py:` |
| F32 | + | the `check-features` suite does not pass in the world | `python3 scripts/check-features.py --self-test > out.txt 2>&1; echo "exit $?"; grep -E 'FAIL\|passed$' out.txt \| cut -c1-110` | `exit 1`<br>`  [FAIL] the suite ended early: a raise outside any case: got RAISED StopIteration:  at check-features.py:925 ` |
| F33 | + | the `check-anchors` suite does not pass in the world | `python3 scripts/check-anchors.py --self-test > out.txt 2>&1; echo "exit $?"; grep -E 'FAIL\|passed$' out.txt \| cut -c1-110` | `exit 1`<br>`  [FAIL] G3 reads the shipped data file at docs/backlog-page.json, and it holds roots and depends: got 'RAISED`<br>`37/38 self-test cases passed` |
| F44 | R | mutations that name a case of each of the three suites | `grep -c '"expect"' scripts/mutations/gen-features-page.json scripts/mutations/check-features.json scripts/mutations/check-anchors.json` | `scripts/mutations/gen-features-page.json:129`<br>`scripts/mutations/check-features.json:81`<br>`scripts/mutations/check-anchors.json:17` |
| F50 | R | the instrument's rule for a suite in a staged world: exit 4 must name its NOT RUN cases, and any exit other than 0 or 4 is bad | `sed -n '/^def suites_fresh_rule/,/_said_out/p' scripts/check-explain-waves.py \| grep -E 'rc == 4\|rc != 0\|NOT RUN cases"'` | `        if rc == 4:`<br>`                bad.append(f"{rel} rc 4 without naming its NOT RUN cases")`<br>`        elif rc != 0:` |
| F51 | W | a backlog row whose area no node claims: the generator refuses, names neither the area nor the row, and writes no page; the checker, given both goal-tree files, names the area | `python3 scripts/gen-backlog-page.py > /dev/null; sed -i '' 's/(site\/print)/(billing)/' docs/backlog.md; python3 scripts/gen-features-page.py; echo "exit $?"; ls home/explainers; sh <scratch>/both.sh` | `REFUSED — G7: the cards' primary open-gap counts sum to 3, but the backlog has 4 distinct open rows. A row is counted under ONE node (its primary); the others show it as shared.`<br>`exit 1`<br>`ls: home/explainers: No such file or directory`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ backlog area `billing` is claimed by no node — its rows cannot appear ``<br>`exit 1` |
| F52 | + | an area claimed by two nodes: the page is built and holds no band about the tree; the checker names the area | `git checkout -q docs/backlog.md; sed -i '' 's/^areas: (docs)/areas: (docs), (onboarding)/' docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' docs/explainers/features.html; sh <scratch>/both.sh` | `exit 0`<br>`0`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ area `onboarding` is claimed 2 times, by: alpha-node, beta-node — two spellings of one tag are one tag; keep a single entry ``<br>`exit 1` |
| F53 | + | a `state:` value outside the grammar, on three nodes: the same | `git checkout -q docs/features.md; sed -i '' 's/^state: built/state: weird/' docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' docs/explainers/features.html; sh <scratch>/both.sh` | `exit 0`<br>`0`<br>`FAILED — 3 feature-map problem(s):`<br>``   ✗ features.md:7: `alpha-node` has state 'weird'; expected `built`, `absent`, or no `state:` line ``<br>[…]<br>`exit 1` |
| F54 | + | a node with no `for:` line: the same | `git checkout -q docs/features.md; sed -i '' '/^for: Welcomes/d' docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' docs/explainers/features.html; sh <scratch>/both.sh` | `exit 0`<br>`0`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ features.md:7: `alpha-node` has no `for:` line — every node says what it is for ``<br>`exit 1` |
| F55 | + | a malformed `done:` line: the page is built, the run prints a warning naming the line, and the page holds a band; the checker names the line | `git checkout -q docs/features.md; printf 'done: the welcome screen ships\n' >> docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' docs/explainers/features.html; sh <scratch>/both.sh` | `⚠ docs/features.md has 1 problem(s) — run scripts/check-features.py:`<br>``   ✗ features.md:21: `gamma-node` has a malformed `done:` line — the form is `done: YYYY-MM-DD HH:MM "<the owner's words>"`: a date, a time, and the owner's words in double quotes ``<br>`exit 0`<br>`1`<br>`FAILED — 1 feature-map problem(s):`<br>[…]<br>`exit 1` |
| F56 | + | a well-formed `done:` line: with neither goal-tree file the checker refuses; the page is built with no band; with both files, the threads file not recording the request, the checker fails | `git checkout -q docs/features.md; printf 'done: 2026-12-24 10:00 "yes"\n' >> docs/features.md; python3 scripts/check-features.py; echo "exit $?"; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' docs/explainers/features.html; sh <scratch>/both.sh` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>`exit 2`<br>`exit 0`<br>`0`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ features.md:17: `gamma-node` is marked done at 2026-12-24 10:00 citing "yes", but docs/goal-threads.md records no such request under a `## GOAL` heading naming this node — copy the request line exactly, time and words ``<br>`exit 1` |
| F64 | W | in the world, two files name either goal-tree file; `gen-features-page.py` does so only in `_goal_files`, a fixture of its self-test | `grep -rlE --exclude='*.pyc' 'goal-threads\.md\|goal-tree-answers\.json' . \| sort; grep -nE 'goal-threads\.md\|goal-tree-answers\.json' scripts/gen-features-page.py` | `./scripts/check-features.py`<br>`./scripts/gen-features-page.py`<br>`1859:    (box / "tree/docs/goal-threads.md").write_text("")`<br>`1860:    (box / "tree/docs/goal-tree-answers.json").write_text('{"answers": []}')` |
| F70 | R | CI runs the instrument's cases for waves 1 and 2, and has one step for wave 3, whose 18 required cases are all the page spec's | `grep -cE -- '--wave [12] --run --require' .github/workflows/ci.yml; grep -c -- '--wave 3' .github/workflows/ci.yml; grep -oE -- '--require w3-.*' .github/workflows/ci.yml` | `2`<br>`1`<br>`--require w3-closure,w3-closure-generator,w3-print-out,w3-suites-fresh,w3-checkers-here,w3-home-page-unchanged,w3-template-shipped,w3-root-settings,w3-page-under-project-root,w3-out-flags,w3-no-tree-refusal,w3-tray-on-first-page,w3-no-runner-refresh,w3-own-words,w3-keeps-tray-page,w3-links-present-only,w3-held-words,w3-mutations-grew` |
| F72 | R | the pin file and the growth file exist, each of eight scripts has a mutation list, and CI has one step that runs the lists, one before it that only plans their shards (`--plan-shards`), and one that checks the growth file | `ls scripts/mutations/expected_mutations.py scripts/sweep-growth.jsonl; for s in gen-features-page gen-backlog-page brief-compose page_markup explainer-serve regen-pages check-features check-anchors; do ls scripts/mutations/$s.json; done; grep -c 'check-plan-code.py --mutate \.' .github/workflows/ci.yml; grep -c 'check-sweep-growth.py --base' .github/workflows/ci.yml` | `scripts/mutations/expected_mutations.py`<br>`scripts/sweep-growth.jsonl`<br>`scripts/mutations/gen-features-page.json`<br>`scripts/mutations/gen-backlog-page.json`<br>`scripts/mutations/brief-compose.json`<br>`scripts/mutations/page_markup.json`<br>`scripts/mutations/explainer-serve.json`<br>`scripts/mutations/regen-pages.json`<br>`scripts/mutations/check-features.json`<br>`scripts/mutations/check-anchors.json`<br>`2`<br>`1` |
| F74 | W | neither goal-tree file: a `state:` value outside the grammar, and then a node with no `for:` line, get the same refusal | `sed -i '' 's/^state: built/state: weird/' docs/features.md; python3 scripts/check-features.py; echo "exit $?"; git checkout -q docs/features.md; sed -i '' '/^for: Welcomes/d' docs/features.md; python3 scripts/check-features.py; echo "exit $?"` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>`exit 2`<br>`CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>`exit 2` |
| F75 | + | both files, the answers file JSON with no `answers` list: refused | `git checkout -q docs/features.md; printf '## GOAL alpha-node\n' > docs/goal-threads.md; echo '{"answers": {}}' > docs/goal-tree-answers.json; python3 scripts/check-features.py; echo "exit $?"` | ``CANNOT RUN — <world>/docs/goal-tree-answers.json holds no `answers` list, so G2 cannot check its `goal:` keys. Treat this as NOT RUN.``<br>`exit 2` |
| F76 | + | the answers file not UTF-8 text, and then a folder: refused | `printf '\377' > docs/goal-tree-answers.json; python3 scripts/check-features.py; echo "exit $?"; rm docs/goal-tree-answers.json; mkdir docs/goal-tree-answers.json; python3 scripts/check-features.py; echo "exit $?"` | ``CANNOT RUN — <world>/docs/goal-tree-answers.json UnicodeDecodeError, so G2 cannot check its `goal:` keys. Treat this as NOT RUN.``<br>`exit 2`<br>``CANNOT RUN — <world>/docs/goal-tree-answers.json IsADirectoryError, so G2 cannot check its `goal:` keys. Treat this as NOT RUN.``<br>`exit 2` |
| F77 | + | the threads file not UTF-8 text, and then a folder: refused | `rmdir docs/goal-tree-answers.json; echo '{"answers": []}' > docs/goal-tree-answers.json; printf '\377' > docs/goal-threads.md; python3 scripts/check-features.py; echo "exit $?"; rm docs/goal-threads.md; mkdir docs/goal-threads.md; python3 scripts/check-features.py; echo "exit $?"` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (UnicodeDecodeError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>`exit 2`<br>`CANNOT RUN — <world>/docs/goal-threads.md cannot be read (IsADirectoryError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>`exit 2` |
| F78 | + | an empty threads file and an answers file with an empty list: a sound tree passes; with a well-formed `done:` line the checker refuses for want of a heading | `rmdir docs/goal-threads.md; : > docs/goal-threads.md; python3 scripts/check-features.py; echo "exit $?"; printf 'done: 2026-12-24 10:00 "yes"\n' >> docs/features.md; python3 scripts/check-features.py; echo "exit $?"` | `feature map: 4 nodes (3 built, 0 absent, 1 stateless); 4 backlog areas all claimed exactly once`<br>`exit 0`<br>``CANNOT RUN — <world>/docs/goal-threads.md holds no `## GOAL` heading, so a parse of it found nothing, so G2 and G9 cannot be checked. Treat this as NOT RUN.``<br>`exit 2` |
| F79 | + | with those two files, each of five faults is named, exit 1 | `git checkout -q docs; sed -i '' 's/^areas: (docs)/areas: (docs), (onboarding)/' docs/features.md; sh <scratch>/empty.sh; sed -i '' 's/(site\/print)/(billing)/' docs/backlog.md; sh <scratch>/empty.sh; sed -i '' 's/^state: built/state: weird/' docs/features.md; sh <scratch>/empty.sh; sed -i '' '/^for: Welcomes/d' docs/features.md; sh <scratch>/empty.sh; printf 'done: the welcome screen ships\n' >> docs/features.md; sh <scratch>/empty.sh` | `exit 1`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ area `onboarding` is claimed 2 times, by: alpha-node, beta-node — two s``<br>`exit 1`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ backlog area `billing` is claimed by no node — its rows cannot appear``<br>`exit 1`<br>`FAILED — 3 feature-map problem(s):`<br>``   ✗ features.md:7: `alpha-node` has state 'weird'; expected `built`, `absen``<br>`exit 1`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ features.md:7: `alpha-node` has no `for:` line — every node says what i``<br>`exit 1`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ features.md:21: `gamma-node` has a malformed `done:` line — the form is`` |
| F80 | W | each of the three suites leaves the world's list of files as it found it | `find . -path ./.git -prune -o -type f -print \| grep -v __pycache__ \| sort > <scratch>/before.txt; for s in gen-features-page check-features check-anchors; do python3 scripts/$s.py --self-test > /dev/null 2>&1; find . -path ./.git -prune -o -type f -print \| grep -v __pycache__ \| sort \| diff <scratch>/before.txt - > /dev/null && echo "$s: same files"; done; wc -l < <scratch>/before.txt` | `gen-features-page: same files`<br>`check-features: same files`<br>`check-anchors: same files`<br>`      19` |
| F81 | R | the instrument holds a written table of cases that must run, for one wave-2 suite, and reports one that did not | `grep -nE '^MUST_RUN = \|did not RUN' scripts/check-explain-waves.py \| cut -c1-150` | `1751:MUST_RUN = {"scripts/gen-backlog-page.py": (`<br>`1777:            bad += [f"{rel} did not RUN {n!r}" for n in MUST_RUN.get(rel, ()) if n not in ran]` |
| F83 | W | none of the three suites names a case as NOT RUN | `for s in gen-features-page check-features check-anchors; do python3 scripts/$s.py --self-test 2>&1 \| grep -c '^NOT RUN: '; done` | `0`<br>`0`<br>`0` |
| F84 | R | the instrument reads a case that ran from a line `  ok     <name>`; of the three suites, only the page generator's prints such lines | `grep -n 'ran = set(re.findall' scripts/check-explain-waves.py; for s in gen-features-page check-features check-anchors; do python3 scripts/$s.py --self-test > <scratch>/o.txt 2>&1; echo "$s: $(grep -c '^  ok     ' <scratch>/o.txt) lines; $(grep passed <scratch>/o.txt \| tail -1)"; done` | `1776:            ran = set(re.findall(r"^  ok     (.+)$", out, re.M))`<br>`gen-features-page: 127 lines; 127/127 self-test cases passed`<br>`check-features: 0 lines; 132/132 self-test cases passed`<br>`check-anchors: 0 lines; 38/38 self-test cases passed` |
| F86 | R | `main` of the tree checker collects faults from ten functions and has six refusals; four more texts, raised below it, fill in the last two | `python3 -c 'import ast; m = next(n for n in ast.parse(open("scripts/check-features.py").read()).body if getattr(n, "name", "") == "main"); w = list(ast.walk(m)); f = [n.value.func.id for n in w if isinstance(n, (ast.Assign, ast.AugAssign)) and isinstance(n.value, ast.Call) and "problems" in ast.unparse(getattr(n, "target", None) or n.targets[0])]; print(len(f), *f); [print(ast.unparse(n.args[0])[:88]) for n in w if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "print" and "CANNOT RUN" in ast.unparse(n)]'; grep -oE 'raise [A-Za-z]+Unreadable\(f?"[^"({]*' scripts/check-features.py` | `10 parse_features backlog_areas kind_problems check_nodes slug_problems adr_problems check_cross done_problems thread_name_problems answer_key_problems`<br>`'CANNOT RUN — docs/features.md declares no nodes. Treat this as NOT RUN.'`<br>`` 'CANNOT RUN — no `(area)` tags parsed from docs/backlog.md. Treat this as NOT RUN.' ``<br>`` f'CANNOT RUN — a node carries `adrs:` and {ADR_DIR} holds no `NNNN-*.md` file, so no ADR ``<br>`f'CANNOT RUN — {path} is missing. Treat this as NOT RUN.'`<br>`f'CANNOT RUN — {GOAL_THREADS} {e}, so G2 and G9 cannot be checked. Treat this as NOT RUN`<br>`f'CANNOT RUN — {ANSWERS} {(e if isinstance(e, AnswersUnreadable) else type(e).__name__)}`<br>`raise AnswersUnreadable(f"is not JSON `<br>`` raise AnswersUnreadable("holds no `answers` list ``<br>`raise ThreadsUnreadable(f"cannot be read `<br>`raise ThreadsUnreadable(f"cannot be read `<br>`` raise ThreadsUnreadable("holds no `## GOAL` heading, so a parse of it found nothing `` |
| F87 | W | four faults no row above holds: a backlog row that cannot be read, a parent row that does not exist, two nodes with one name, an ADR number with no file. Each, in turn: with neither goal-tree file refused for the threads file; with both files, and with option B's two, named, exit 1 | `go() { python3 scripts/check-features.py > o.txt 2>&1; echo "exit $?"; grep -o 'goal-threads.md cannot be read' o.txt; sh <scratch>/both.sh 2>&1 \| grep -v '^FAILED' \| cut -c1-90; sh <scratch>/empty.sh \| grep -v '^FAILED'; }; sed -i '' 's/^\| 4 \|/\| 4a \|/' docs/backlog.md; go; sed -i '' 's/part of: backlog #1/part of: backlog #99/' docs/backlog.md; go; sed -i '' 's/^### beta-node/### alpha-node/' docs/features.md; go; mkdir docs/adr; touch docs/adr/0002-other.md; printf 'adrs: 0001\n' >> docs/features.md; go` | `exit 2`<br>`goal-threads.md cannot be read`<br>`  ✗ docs/backlog.md has a line inside an item table that the parser cannot read as a row, `<br>`exit 1`<br>`exit 1`<br>`  ✗ docs/backlog.md has a line inside an item table that the parser cannot `<br>`exit 2`<br>`goal-threads.md cannot be read`<br>``   ✗ backlog.md row 2: `part of: backlog #99` names a row that does not exist ``<br>`exit 1`<br>`exit 1`<br>``   ✗ backlog.md row 2: `part of: backlog #99` names a row that does not exis ``<br>`exit 2`<br>`goal-threads.md cannot be read`<br>``   ✗ features.md:12: `alpha-node` is a duplicate of the node on line 7 — two nodes share on ``<br>`exit 1`<br>`exit 1`<br>``   ✗ features.md:12: `alpha-node` is a duplicate of the node on line 7 — two ``<br>`exit 2`<br>`goal-threads.md cannot be read`<br>``   ✗ features.md:17: `gamma-node` names ADR 0001 in `adrs:`, but docs/adr/ holds no `0001-* ``<br>`exit 1`<br>`exit 1`<br>``   ✗ features.md:17: `gamma-node` names ADR 0001 in `adrs:`, but docs/adr/ h `` |
| F88 | + | five refusals come before either goal-tree file is read, so each answers the same with neither file and with both: no feature tree, no backlog, a tree with no node, a backlog with no area, and an `adrs:` line in a project with no ADR file | `rm -r docs/adr; go() { python3 scripts/check-features.py; echo "exit $?"; sh <scratch>/both.sh; git checkout -q docs; }; rm docs/features.md; go; rm docs/backlog.md; go; echo '# Feature map' > docs/features.md; go; sed -i '' -E '/^\\| [0-9]/s/\((onboarding\|docs\|site.[a-z]+)\)//g' docs/backlog.md; go; printf 'adrs: 0001\n' >> docs/features.md; go` | `CANNOT RUN — <world>/docs/features.md is missing. Treat this as NOT RUN.`<br>`exit 2`<br>`CANNOT RUN — <world>/docs/features.md is missing. Treat this as NOT RUN.`<br>`exit 2`<br>`CANNOT RUN — <world>/docs/backlog.md is missing. Treat this as NOT RUN.`<br>`exit 2`<br>`CANNOT RUN — <world>/docs/backlog.md is missing. Treat this as NOT RUN.`<br>`exit 2`<br>`CANNOT RUN — docs/features.md declares no nodes. Treat this as NOT RUN.`<br>`exit 2`<br>`CANNOT RUN — docs/features.md declares no nodes. Treat this as NOT RUN.`<br>`exit 2`<br>`` CANNOT RUN — no `(area)` tags parsed from docs/backlog.md. Treat this as NOT RUN. ``<br>`exit 2`<br>`` CANNOT RUN — no `(area)` tags parsed from docs/backlog.md. Treat this as NOT RUN. ``<br>`exit 2`<br>`` CANNOT RUN — a node carries `adrs:` and <world>/docs/adr holds no `NNNN-*.md` file, so no ADR number can be checked. Treat this as NOT RUN. ``<br>`exit 2`<br>`` CANNOT RUN — a node carries `adrs:` and <world>/docs/adr holds no `NNNN-*.md` file, so no ADR number can be checked. Treat this as NOT RUN. ``<br>`exit 2` |

## 4. Risks

1. **Cut L could hide two deleted files here.** If both goal-tree files vanished from this repository, the
   checker alone would pass. Answer: the CI step of C4 (c), which is run with both gone.
2. **Library-only `check-anchors` (Q1) means a new project gets no anchors audit.** That is the cut, stated.
3. **A long NOT RUN list would make exit 4 mean little.** Answer: every case is on one of two lists written
   in the instrument, and a NOT-RUN list is capped at one case in ten (C3 (d)).
4. **The price is argued.**

Carried to the plan, which confirms each by building: which entries of the mutation list of `check-features.py`
cut L re-binds; which files of this repository each suite reads, the first step of cut N, which fixes the two
lists of C3, and if more than one case in ten reads a real file, C3 (d) is corrected here first; the order in
which the checker reports a tree fault and a refusal when a world has both.

## 5. Questions for the owner

Each table has a row for each situation considered. "Today" holds what a row observed, or NOT RUN; the
option columns hold the outcome proposed. The page spec holds Q3, Q4 and Q5a.

### Q1 — What is `check-anchors` to a new project?

| Situation | Today | A (recommended) — library only | B — the audit reads the project's own settings |
|---|---|---|---|
| a new project runs `python3 scripts/check-anchors.py` | Exit 2 for want of a data file; exit 1 once it is there, on a floor of 22 documents [F29] [F30]. | As today. Not claimed to work. | Floor, cut-off date and folders come from `docs/backlog-page.json`; a project that sets none has no floor. Exit 0 where the project's document headers are sound. |
| a new project runs its suite | Exit 1 [F33]. | Exit 0, or exit 4 naming the cases NOT RUN (C3). | As A. |
| a new project builds the features page | NOT RUN here; see the page spec. | The file is on disk because the page's closure reaches it [F3]. The page is the page spec's. | As A. |
| this repository | Exit 0 [F7]. | Exit 0 (C4 (b)). | Exit 0; the three values move from the script into the data file. |

Recommended: **A**, 0 h. B is about 3 h (total 12.0 h) and brings a second structural question: does a new
project want a floor at all. Transitional: revisit when a second project wants to audit its own document
headers. A is the shape `check-docs` has in wave 2 (wave-2 Q7-A). Moving the component out of the wave is not an
option: the closure of `check-features` reaches it [F3].

### Q2 — What does `check-features` do with no goal tree?

The table is C2's, in §1: 44 situations, with today's outcome and each option's. A: both files missing means no
goal tree is kept. B: the project is shipped two files to copy, an empty `docs/goal-threads.md` and a
`docs/goal-tree-answers.json` holding `{"answers": []}`, and the refusal names them. C: `check-features` stays a
library and nothing about it is claimed. The last row is this repository.

Recommended: **A** (cut L), 2.0 h. B is about 1 h in its place (total 8.0 h); a new project then carries two
files for a feature it does not have, and a `done:` line is refused until the threads file has a heading
(row 7). C drops cut L, C1 and C2 (total about 6.0 h); the new project has no check to put in its CI, and a
fault in its tree is named only as the page spec's table says: mostly not at all. Structural: A changes what
this repository's own check answers when both files are gone.

### Q5b — Do the three suites build their own fixtures?

Wave 1 answered this for its own files (wave-1 Q7-A; exit 4 for NOT RUN, wave-1 Q8-A), so it is asked.

| Situation | Today | A (recommended) — own fixtures | B — the suites are not claimed outside this repository |
|---|---|---|---|
| a new project runs one of the three suites | Exit 1 [F31] [F32] [F33]. | Exit 0, or exit 4 naming the cases NOT RUN. No file is added to the project or removed from it (C3 (e)). | Exit 1. |
| this repository runs them | Exit 0 [F6]. | Exit 0, with no fewer cases. | Exit 0. |

Recommended: **A** (cut N), 4.5 h; B drops cut N and C3 (total about 4.0 h). A suite that reads the installer's
files tests those files, not the tool. Structural.
