# Explain-plugin wave 3, the checkers — the tree checker and three suites answer in a new project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** 🟡 DRAFT, for the owner to approve. Nothing is implemented. Review id `spec-explain-wave-3-checkers`.
Wave 3 is two specs. The other, [the page spec](2026-12-24-explain-plugin-wave-3-design.md), ships the features
page and declares the `explain-wave-3` subset. **This spec waits for the page spec's build** where §2 says.
Open decisions are the questions of §5.

**What the figures rest on.** A statement about how the code behaves today is a row of §3, cited as `[F19]`,
run on 2026-12-24 at commit `8f77bff09`. All else says what a person will observe after the work, what is
decided, or what it costs. The hours are argued, not run.

## In plain words

The page spec puts three components into a new project: the features page generator, and the two checkers its
closure reaches, `check-features` and `check-anchors` [F3]. It claims only the page. This spec makes two more
things true there.

| # | In a new project today | After this spec is built | Files | Hours |
|---|---|---|---|---|
| L | `check-features` refuses unless two goal-tree files exist, whatever the tree holds [F19] [F20] [F21] [F22] | a project with neither file keeps no goal tree: the checker says so, and checks the tree | `check-features.py`, its mutation list, one CI step | 1.5 |
| N | each of the three suites exits 1 [F31] [F32] [F33] | each suite builds its own fixtures and exits 0, or exits 4 naming the cases that need one of this repository's real files; no case is deleted | the three scripts and their mutation lists | 3.5 |

- **Subset**: the named list of components a wave ships, declared in `docs/marketplace/components.json`.
- **Goal-tree files**: `docs/goal-threads.md` and `docs/goal-tree-answers.json`. The goal tree is wave 4.
- **Fixture**: an input a suite makes for itself in a scratch folder.
- **NOT RUN**: a case that was skipped and says so by name; a suite with any such case exits 4, not 0.
- **Mutation**: a deliberate fault a suite must catch; each script has a list of them, each naming its case.

`check-anchors` stays a library (Q1): its suite is claimed, its plain run in another project is not.

## 1. Goal, and what "done" means

**Goal.** In a repository that has only the wave-3 subset installed and keeps no goal tree, a person runs
`check-features` and learns whether their feature tree is sound, and runs any of the three suites and learns
which cases ran.

**Done** is four items, written for the recommended answers of §5. Each is a named case of the wave instrument
(`scripts/check-explain-waves.py --wave 3`) run on the merged tree. **An item FAILS IF any of its lettered
observations is false.** "Before" is what the same check gives today; a part no row ran says NOT RUN. "The
world" is the page spec's: an empty git repository holding only the files of the subset, its own `HOME`, and
`docs/backlog.md` and `docs/features.md` copied from the two shipped templates.

- **C1. The tree checker runs with no goal tree.** The world holds neither goal-tree file.
  (a) `python3 scripts/check-features.py` exits 0 and prints one line that begins `feature map: ` with the
  template tree's node count and ends by saying no goal tree is kept.
  (b) With one more node added to the tree, it exits 0 and the count is one higher.
  Before: (a) red, exit 2 [F19]. (b) NOT RUN.
- **C2. Saying "no goal tree" loosened nothing else.** For each situation named in a row of Q2's table, one run
  of `check-features.py` in a fresh copy of the world gives the exit code of column A, and where the cell says
  "naming", the output holds that name. A row that names two situations is two runs.
  Before: the table's "Today" column. Red: the rows with neither file and a fault in the tree.
- **C3. Each suite answers for itself.** In the world, each of `gen-features-page.py`, `check-features.py` and
  `check-anchors.py` is run with `--self-test`. The instrument holds, for each suite, how many cases it has and
  the names of the cases that do not run in the world. Only a case whose point is one of this repository's real
  files may be on that list.
  (a) The names a suite prints as NOT RUN are exactly the names on its list.
  (b) The cases that ran plus the cases NOT RUN are exactly its written number, and every case that ran passed.
  (c) It exits 4 if its list is not empty and 0 if it is empty, and prints no traceback; the instrument's rule
  for exit 4 is that of waves 1 and 2 [F50].
  (d) Every mutation in the three suites' lists still goes red through the case it names.
  Before: (a) to (c) red for all three, exit 1 [F31] [F32] [F33]. (d) NOT RUN; the lists hold 101, 81 and 17
  entries [F44].
- **C4. This repository is unchanged, and the page is still met.**
  (a) Here, the three suites exit 0, none with fewer cases than at the merge base.
  (b) Here, `check-features.py` and `check-anchors.py` exit 0.
  (c) A CI step FAILS IF either goal-tree file is missing from this repository.
  (d) `check-explain-waves.py --wave 3 --acceptance --world <empty dir>` passes on the merged tree, the page
  spec's eight items included, and `docs/marketplace/wave-3-acceptance.md` records this second run with its
  commit.
  Before: (b) holds [F7]; the three suites exit 0 [F6]. NOT RUN: the case counts, (c) and (d).

**Not claimed by these items:** that `check-anchors` run plainly works in another project (Q1); that a case
reported NOT RUN is evidence about the new project; anything about the goal tree itself.

## 2. Scope, hours, and where this waits for the page

| Part | What | Argued hours |
|---|---|---|
| Set | the cases C1 to C4 in the instrument, red where §1 says red | 0.5 |
| Cuts L, N | the table above | 5.0 |
| Run | the acceptance run a second time, and its record | 1.0 |
| | **Total, this spec** | **6.5** |
| | the page spec | 12.0 |
| | **Both** | **18.5** |

All hours are **argued**, in the inventory's unit (agent-run hours, review to the round cap included); nothing
was run to price them. As one document the wave was argued at 17.5 h; the 1.0 h more is this spec's own
acceptance run.

**Out of scope.** The page (the page spec). The goal tree and its pages (wave 4). Making the `check-anchors`
audit configurable (Q1). Any other reader of the goal-tree files: in the world only `check-features.py` names
them [F64]. The public bar (owner, 2026-11-23, 2026-12-18, 2026-12-19: next project first).

**Staging.** Slices, in order: the red cases; L; N; the acceptance run; the record.

- **Cut L's code may be built beside the page.** It edits `check-features.py`, which the page spec does not.
- **The red cases wait.** They are cases of wave 3 of the instrument, which the page spec adds.
- **Cut N waits.** It edits `gen-features-page.py`, which the page spec's three cuts edit, and its world is
  staged from the subset and the template the page spec declares.
- **The acceptance run waits.** It is the page's run with four more cases (C4 (d)).

The rows of §3 are run again on `master` after the page spec's build merges, and a row that moves is corrected
here first; then this spec's plan is written. FAILS IF §3 names a commit older than that merge when the plan's
first commit is made. Runs are logged in `docs/marketplace/spend-log.md` under wave 2's rules (wave-2 Q10-C,
Q11-A).

## 3. Facts

Every row was run on 2026-12-24 on commit `8f77bff09`, with a scratch `HOME`, and its output is pasted as it
came. `git diff --stat ab5a8ba71 8f77bff09 -- scripts .claude .github docs/marketplace` printed nothing;
`ab5a8ba71` is `master`. `[…]` marks whole lines cut. `<repo>` is the checkout, `<world>` the scratch world,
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

| Id | In | What is true on this commit | Command | Output |
|---|---|---|---|---|
| F3 | R | each of the three reaches 10 or 11 components, and only the three lie outside wave 2 | `for c in gen-features-page check-features check-anchors; do python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json $c --subset explain-wave-2 \| grep -E '^outside\|components,'; done` | `outside: check-anchors`<br>`outside: check-features`<br>`outside: gen-features-page`<br>`gen-features-page: 11 components, 7.5 h next-project, 34 h public`<br>`outside: check-anchors`<br>`outside: check-features`<br>`check-features: 10 components, 6.5 h next-project, 29 h public`<br>`outside: check-anchors`<br>`outside: check-features`<br>`check-anchors: 10 components, 6.5 h next-project, 29 h public` |
| F6 | R | five suites pass in this repository | `for s in gen-features-page check-features check-anchors brief-compose page_markup; do python3 scripts/$s.py --self-test > /dev/null 2>&1; echo "$s exit $?"; done` | `gen-features-page exit 0`<br>`check-features exit 0`<br>`check-anchors exit 0`<br>`brief-compose exit 0`<br>`page_markup exit 0` |
| F7 | R | both checkers pass in this repository | `python3 scripts/check-features.py; echo "exit $?"; python3 scripts/check-anchors.py \| tail -1; echo "exit $?"` | `feature map: 45 nodes (30 built, 4 absent, 11 stateless); 33 backlog areas all claimed exactly once`<br>`exit 0`<br>`anchors: 89 headers name 18 nodes of docs/features.md; 6 ADR headers read; every spec/plan dated >= 2026-08-25 declares one; floor 22 held`<br>`exit 0` |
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
| F44 | R | mutations that name a case of each of the three suites | `grep -c '"expect"' scripts/mutations/gen-features-page.json scripts/mutations/check-features.json scripts/mutations/check-anchors.json` | `scripts/mutations/gen-features-page.json:101`<br>`scripts/mutations/check-features.json:81`<br>`scripts/mutations/check-anchors.json:17` |
| F50 | R | the instrument's rule for a suite in a staged world: exit 4 must name its NOT RUN cases, and any exit other than 0 or 4 is bad | `sed -n '/^def suites_fresh_rule/,/_said_out/p' scripts/check-explain-waves.py \| grep -E 'rc == 4\|rc != 0\|NOT RUN cases"'` | `        if rc == 4:`<br>`                bad.append(f"{rel} rc 4 without naming its NOT RUN cases")`<br>`        elif rc != 0:` |
| F51 | W | a backlog row whose area no node claims: the generator refuses, names neither the area nor the row, and writes no page; the checker, given both goal-tree files, names the area | `python3 scripts/gen-backlog-page.py > /dev/null; sed -i '' 's/(site\/print)/(billing)/' docs/backlog.md; python3 scripts/gen-features-page.py; echo "exit $?"; ls home/explainers; sh <scratch>/both.sh` | `REFUSED — G7: the cards' primary open-gap counts sum to 3, but the backlog has 4 distinct open rows. A row is counted under ONE node (its primary); the others show it as shared.`<br>`exit 1`<br>`ls: home/explainers: No such file or directory`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ backlog area `billing` is claimed by no node — its rows cannot appear ``<br>`exit 1` |
| F52 | + | an area claimed by two nodes: the page is built and holds no band about the tree; the checker names the area | `git checkout -q docs/backlog.md; sed -i '' 's/^areas: (docs)/areas: (docs), (onboarding)/' docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' home/explainers/features.html; sh <scratch>/both.sh` | `exit 0`<br>`0`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ area `onboarding` is claimed 2 times, by: alpha-node, beta-node — two spellings of one tag are one tag; keep a single entry ``<br>`exit 1` |
| F53 | + | a `state:` value outside the grammar, on three nodes: the same | `git checkout -q docs/features.md; sed -i '' 's/^state: built/state: weird/' docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' home/explainers/features.html; sh <scratch>/both.sh` | `exit 0`<br>`0`<br>`FAILED — 3 feature-map problem(s):`<br>``   ✗ features.md:7: `alpha-node` has state 'weird'; expected `built`, `absent`, or no `state:` line ``<br>[…]<br>`exit 1` |
| F54 | + | a node with no `for:` line: the same | `git checkout -q docs/features.md; sed -i '' '/^for: Welcomes/d' docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' home/explainers/features.html; sh <scratch>/both.sh` | `exit 0`<br>`0`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ features.md:7: `alpha-node` has no `for:` line — every node says what it is for ``<br>`exit 1` |
| F55 | + | a malformed `done:` line: the page is built, the run prints a warning naming the line, and the page holds a band; the checker names the line | `git checkout -q docs/features.md; printf 'done: the welcome screen ships\n' >> docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' home/explainers/features.html; sh <scratch>/both.sh` | `⚠ docs/features.md has 1 problem(s) — run scripts/check-features.py:`<br>``   ✗ features.md:21: `gamma-node` has a malformed `done:` line — the form is `done: YYYY-MM-DD HH:MM "<the owner's words>"`: a date, a time, and the owner's words in double quotes ``<br>`exit 0`<br>`1`<br>`FAILED — 1 feature-map problem(s):`<br>[…]<br>`exit 1` |
| F56 | + | a well-formed `done:` line: with neither goal-tree file the checker refuses; the page is built with no band; with both files, the threads file not recording the request, the checker fails | `git checkout -q docs/features.md; printf 'done: 2026-12-24 10:00 "yes"\n' >> docs/features.md; python3 scripts/check-features.py; echo "exit $?"; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' home/explainers/features.html; sh <scratch>/both.sh` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>`exit 2`<br>`exit 0`<br>`0`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ features.md:17: `gamma-node` is marked done at 2026-12-24 10:00 citing "yes", but docs/goal-threads.md records no such request under a `## GOAL` heading naming this node — copy the request line exactly, time and words ``<br>`exit 1` |
| F64 | W | in the world, one file names either goal-tree file | `grep -rlE --exclude='*.pyc' 'goal-threads\.md\|goal-tree-answers\.json' . \| sort` | `./scripts/check-features.py` |

## 4. Risks

1. **Cut L could hide two deleted files here.** If both goal-tree files vanished from this repository, the
   checker alone would pass. Answer: the CI step of C4 (c).
2. **Library-only `check-anchors` (Q1) means a new project gets no anchors audit.** That is the cut, stated.
3. **A long NOT RUN list would make exit 4 mean little.** Answer: only a case whose point is a real file of
   this repository may be on it, and the instrument holds the list by name (C3).
4. **The price is argued.**

Carried to the plan, which confirms each by building: which entries of the mutation list of `check-features.py`
cut L re-binds; which files of this repository each suite reads, the first step of cut N, which fixes the two
lists of C3; the order in which the checker reports a tree fault and a refusal when a world has both.

## 5. Questions for the owner

Each table has a row for each situation a person can be in. "Today" holds what a row observed, or NOT RUN; the
option columns hold the outcome proposed. The page spec holds Q3, Q4 and Q5a.

### Q1 — What is `check-anchors` to a new project?

| Situation | Today | A (recommended) — library only | B — the audit reads the project's own settings |
|---|---|---|---|
| a new project runs `python3 scripts/check-anchors.py` | Exit 2 for want of a data file; exit 1 once it is there, on a floor of 22 documents [F29] [F30]. | As today. Not claimed to work. | Floor, cut-off date and folders come from `docs/backlog-page.json`; a project that sets none has no floor. Exit 0 where the project's document headers are sound. |
| a new project runs its suite | Exit 1 [F33]. | Exit 0, or exit 4 naming the cases NOT RUN (C3). | As A. |
| a new project builds the features page | NOT RUN here; see the page spec. | The file is on disk because the page's closure reaches it [F3]. The page is the page spec's. | As A. |
| this repository | Exit 0 [F7]. | Exit 0, no change. | Exit 0; the three values move from the script into the data file. |

Recommended: **A**, 0 h. B is about 3 h (total 9.5 h) and brings a second structural question: does a new
project want a floor at all. Transitional: revisit when a second project wants to audit its own document
headers. A is the shape `check-docs` has in wave 2 (wave-2 Q7-A). Moving the component out of the wave is not an
option: the closure of `check-features` reaches it [F3].

### Q2 — What does `check-features` do with no goal tree?

| Situation | Today | A (recommended) — both files missing means no goal tree is kept | B — ship two empty files, named by the refusal | C — `check-features` stays a library |
|---|---|---|---|---|
| neither file; a sound tree | Exit 2 [F19]. | Exit 0; the summary line says no goal tree is kept. | Exit 2, the message naming the two shipped files. After the person copies both, exit 0. | Exit 2; not claimed. |
| neither file; an area claimed by two nodes, or a backlog row whose area no node claims | Exit 2 [F20] [F21]. | Exit 1, naming the area. | Exit 2 until both files are copied, then exit 1 naming it. | Exit 2; not claimed. |
| neither file; a `state:` value outside the grammar, or a node with no `for:` line | NOT RUN. | Exit 1, naming the line. | As the row above. | Exit 2; not claimed. |
| neither file; a malformed `done:` line | Exit 2 [F22]. | Exit 1, naming the line: the fault is in the tree itself. | As the row above. | Exit 2; not claimed. |
| neither file; a well-formed `done:` line | Exit 2, naming the threads file [F56]. | As today. A `done:` line cites a request recorded in the threads file, so it cannot be checked without one: the one case where a project with no goal tree is refused. | Exit 2 until both files are copied, then exit 1 until the threads file records the request. | Exit 2; not claimed. |
| `docs/goal-threads.md` only | Exit 2, naming the answers file [F23]. | As today. | As today. | As today; not claimed. |
| `docs/goal-tree-answers.json` only | Exit 2, naming the threads file [F24]. | As today. | As today. | As today; not claimed. |
| both files, sound | Exit 0; the summary line says nothing of a goal tree [F25]. | As today. | As today. | As today; not claimed. |
| both files, the threads file or the answers file naming a node the tree lacks | Exit 1, naming the node [F26] [F27]. | As today. | As today. | As today; not claimed. |
| both files, the answers file not valid JSON | Exit 2, naming the answers file [F28]. | As today. | As today. | As today; not claimed. |
| both files, and one of the five faults above, or a `done:` line the threads file does not record | Exit 1, naming it [F51] to [F56]. | As today. | As today. | As today; not claimed. |
| this repository, if both files were deleted | NOT RUN. | The checker alone exits 0; the CI step of C4 (c) fails. | Exit 2. | Exit 2. |

Recommended: **A** (cut L), 1.5 h. B is about 1 h in its place (total 6.0 h), and a new project then carries two
files for a feature it does not have. C drops cut L, C1 and C2 (total 5.0 h); the new project has no check to
put in its CI, and a fault in its tree is named only as the page spec's table says: mostly not at all.
Structural: A changes what this repository's own check answers when both files are gone.

### Q5b — Do the three suites build their own fixtures?

Wave 1 answered this for its own files (wave-1 Q7-A; exit 4 for NOT RUN, wave-1 Q8-A), so it is asked.

| Situation | Today | A (recommended) — own fixtures | B — the suites are not claimed outside this repository |
|---|---|---|---|
| a new project runs one of the three suites | Exit 1 [F31] [F32] [F33]. | Exit 0, or exit 4 naming the cases NOT RUN. Nothing is written outside the suite's own scratch folder. | Exit 1. |
| this repository runs them | Exit 0 [F6]. | Exit 0, with no fewer cases. | Exit 0. |

Recommended: **A** (cut N), 3.5 h; B drops cut N and C3 (total 3.0 h). A suite that reads the installer's files
tests those files, not the tool. Structural.
