# Explain-plugin wave 3, the page — the features page, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** 🟢 APPROVED by the owner 2026-12-25, with every recommended answer. Nothing is implemented. Review id `spec-explain-wave-3-page`.
Wave 3 is two specs. This one ships the page. The other,
[the checkers spec](2026-12-24-explain-plugin-wave-3-checkers-design.md), makes the page's two checkers and
three suites answer in a new project, and is built after this one. Open decisions are the questions of §6.

**What the figures rest on.** A statement about how the code behaves today is a row of §3, cited as `[F9]`, run
on 2026-12-24 at the commit §3 names, and again on 2026-12-25 at `c25ec618e`. All else says what a person will observe after the wave, what is decided,
or what it costs. The hours are argued, not run.

## In plain words

Wave 1 shipped the explainer page and its Ask tray, wave 2 the backlog page. This spec ships the **features
page**: a project's feature tree, and under each feature its open backlog rows, decisions, specs and changes.

- **Subset**: the named list of components a wave ships, declared in `docs/marketplace/components.json`.
- **Page root**: after this wave, the one folder the backlog and features pages are written to and the
  server serves from: `~/explainers`, or the folder named by the variable `EXPLAINER_SERVE_ROOT`, which a project
  sets to its own `docs/explainers`. Today: see F62, F11, F12; for the goals and goal-tree generators, F71.
- **Other pages**: the three pages the features page links to: the backlog page (`/backlog-table`, wave 2), the
  goals page (`/goals`) and the goal-tree page (`/goal-tree`), both wave 4.
- **Composer**: `scripts/brief-compose.py`, the step that gives a page its Ask tray. Today: see the messages of
  F9, F11 and F37.

**The work is three cuts**, and declaring the subset.

| # | In a new project today | After this spec is built | Files | Hours |
|---|---|---|---|---|
| J | the page is written under `HOME` though the project has set its page root [F12] | it goes where the backlog page goes, and `--print-out` says where without building. Refresh is not changed there: the button is on the page, and the server answers that no page runner is registered [F67] (P4 (d), Q5a). Here, where the runner is installed, a failed rebuild is marked beside the page where it now goes | `gen-features-page.py`; `explainer-serve.py`, whose list of pages written under the page root holds only the backlog page, and `regen-pages.py`, a case of whose suite expects this page under `HOME` [F82] | 2.0 |
| K | with no feature tree, the refusal names nothing to copy [F18]; with one, the first build is exit 1 and no page [F9] | the refusal names a shipped template; the first page is built with its Ask tray; a page that has its tray is replaced only by one that has it, in each failure of the composer P8 lists; the page's own words are not about this repository (P6) | `gen-features-page.py`, `brief-compose.py`, `gen-backlog-page.py`, a new `scripts/features-template.md` declared in the map and in `shipping-sets.json` as the backlog template is [F59] | 3.5 |
| M | the page links to the goals and goal-tree pages though neither exists [F13] | a link to another page is drawn only when that page's file is in the page root at build time; otherwise the same words are plain text and the run names the pages it did not link to | `page_markup.py`, `gen-features-page.py` | 2.5 |

Each cut also adds entries to the mutation list of every script it edits (`scripts/mutations/<script>.json`; a
mutation is a deliberate fault a suite must catch), brings the pin file `scripts/mutations/expected_mutations.py`
into step with the lists, and adds one line to `scripts/sweep-growth.jsonl` [F72]. The wave instrument gains the
cases of §1, so its own list, `scripts/mutations/check-explain-waves.json`, gains entries for them. §2 prices
all this as one line; P7 (d) observes it. The cut that makes a case true also adds it to the required cases of
the CI step of P1 (e), and to the instrument where it repeats that list.

Bounds. J: with `--out` or `--fragment-only` the person chooses the place and the page root is not asked. K: a
warning about a missing tray is printed by the run, not shown on the page. M: a page added or deleted later is
picked up by the next build; a build with `--out` or `--fragment-only` draws every link.

**The three components, until the checkers spec is built.** The subset gains three components. The page is one.
The other two are on disk because the page's closure reaches them [F3]: here they are libraries the page loads.

| Component | Claimed by this spec | Not claimed, and what a person gets today |
|---|---|---|
| `gen-features-page` | its build: P2 to P6 and P8 | its suite: exit 1 [F31] |
| `check-features` | it is on disk and the page builds with it | its plain run: exit 2 [F19]; its suite: exit 1 [F32] |
| `check-anchors` | the same | its plain run: exit 2, and exit 1 once the data file is there [F29] [F30]; its suite: exit 1 [F33] |

**A faulty feature tree, in that world.** This spec does not change the cells below; the checkers spec does.
The goal-tree files are `docs/goal-threads.md` and `docs/goal-tree-answers.json` (wave 4); with both present the
checker names each fault [F51] to [F56].

| The person's tree has | The features build today | What names the fault, with neither goal-tree file |
|---|---|---|
| a backlog row whose area no node claims | no page, exit 1; the message names neither the area nor the row [F51] | nothing: the checker exits 2 [F21] |
| an area claimed by two nodes | page built, exit 0, no word of it [F52] | nothing: the checker exits 2 [F20] |
| a `state:` value outside the grammar | page built, exit 0, no word of it [F53] | nothing: the checker exits 2 [F74] |
| a node with no `for:` line | page built, exit 0, no word of it [F54] | nothing: the checker exits 2 [F74] |
| a malformed `done:` line | page built, exit 0; the run prints the line and says to run `check-features.py`; the page holds a band [F55] | that checker exits 2 [F22] |
| a well-formed `done:` line | page built, exit 0, no word of it [F56] | nothing: the checker exits 2 [F56] |

## 1. Goal, and what "done" means

**Goal.** In a repository that has only the wave-3 subset installed, a person sets `EXPLAINER_SERVE_ROOT` to the
project's `docs/explainers`, writes a feature tree from the shipped template, runs one command, and gets the
features page with a working Ask tray, served by the wave-1 server. The page's own words are not about this
repository (P6), and no link it draws to another page leads to one that is not there (P5).

**Done** is eight items, written for the recommended answers of §6. Each is a named case of the one wave
instrument, `scripts/check-explain-waves.py --wave 3` (today it has waves 1 and 2 [F5]), run on the merged tree;
the last sentence of P7 (d) alone is read on the pull request, and that of P6 (g) by a person.
**An item FAILS IF any of its lettered observations is false.** "Before" is what the same check gives today; a
part no row ran says NOT RUN.

"The world" is a folder the instrument stages: an empty git repository holding only the files the map lists for
the subset, its own `HOME`, `EXPLAINER_SERVE_ROOT` set to its `docs/explainers`, and `docs/backlog.md` and
`docs/features.md` copied unedited from `scripts/backlog-template.md` and `scripts/features-template.md`.

- **P1. The subset is closed, and the world is built from it.**
  (a) `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json
  --subset explain-wave-3` exits 0 and prints `0 gaps`, with no `gap:` or `REFUSED:` line.
  (b) The subset is wave 2's components plus `gen-features-page`, `check-features` and `check-anchors`.
  (c) A CI step runs that command, and its job fails when the command exits non-zero.
  (d) The map lists `scripts/features-template.md` among the files of `gen-features-page`, and
  `shipping-sets.json` names it as many times as it names the backlog template.
  (e) A CI step runs `check-explain-waves.py --wave 3 --run --require` naming every case of P1 to P8.
  Before: (a) and (c) red [F1] [F45] [F60]; a copy of the map with the subset added closes [F2]; (d) red [F59]
  [F47]; (e) red: CI has such a step for waves 1 and 2 only [F70].
- **P2. The first page builds, and it goes where the backlog page goes.**
  (a) In the world, with the page root empty, `python3 scripts/gen-features-page.py` exits 0 and prints a line
  beginning `wrote <world>/docs/explainers/features.html`.
  (b) That file holds one node heading for each node of the template tree, and no other.
  (c) Nothing exists under `<HOME>/explainers`.
  (d) At each of nine settings of the variable, the features and backlog generators, each run with `--print-out`
  and then to build, agree on the printed path (the file name exchanged), both exit codes and the folders
  created. The settings: unset; blank; the project's `docs/explainers`, present; the same, missing, from the top
  folder; the same, missing, from a subfolder; a file; a missing folder elsewhere; the project's `docs` a
  symlink (a name that points to another folder); a symlink elsewhere. `--print-out` creates no file or folder.
  (e) With `--out <scratch>/x.html`, and again with `--fragment-only <scratch>/y.html`, the file is written
  there and the page root stays empty.
  Before: (a) red [F9]; (e) NOT RUN; (d) red, since the features generator refuses `--print-out` [F10]. The backlog generator
  was run at two of the nine: unset [F62], and missing from the top folder [F10] [F11]. The other seven: NOT RUN.
- **P3. No feature tree is a named refusal that leads to a page.**
  (a) In the world with `docs/features.md` removed, the generator exits 2 and leaves no file in the page root.
  (b) It prints `CANNOT RUN — <world>/docs/features.md is missing.` and exactly one copy command, which names
  `scripts/features-template.md`.
  (c) The instrument runs that printed command unchanged and builds again: the result meets P2 (a) to (c).
  Before: (a) holds, (b) red [F18] [F47]. (c) NOT RUN: there is no command to run.
- **P4. The tray works on that first page, and Refresh says what it cannot do.** The page of P2 is fetched from the wave-1 server started in the
  world and loaded by the wave-2 tray driver, `scripts/explain-tray-drive.mjs`. The driver loads jsdom [F63], a
  library that stands in for a browser; nothing here is a claim about a real browser.
  (a) The driver types a marker made fresh for the run into `#qbox`, clicks `#sendbtn`, and `#sentnote` comes to
  read `✓ Sent`.
  (b) The marker is then in the world's `questions.md` exactly once, under a heading that names the page.
  (c) A driver that did not start is CANNOT RUN, exit 2, never a pass.
  (d) A POST to `/regenerate` naming the features page, which is what the page's Refresh button sends, answers
  400 with the words `no page runner is registered`; afterwards the page file is byte for byte the same and no
  file ending `.regen-failed` is beside it.
  Before: (a) to (c) are **NOT RUN**: there is no first page [F9], and the library is not installed in the
  worktree the rows ran in [F8]. A later build's page holds the tray's markup [F12]. (d): the answer and the
  absent mark hold for a page built under `HOME` [F67]; the byte comparison is NOT RUN.
- **P5. A link to another page is drawn when that page is there, and not before.**
  (a) *First build, only the features page in the page root.* The page holds no link to `/backlog-table`,
  `/goals` or `/goal-tree`. Each node heading shows the words `goals` and `goal-tree`, and each backlog row its
  text, all as plain text. No row is marked "no such backlog row".
  (b) That build prints one line naming the three pages it did not link to.
  (c) *Second build, after the backlog page is built and stand-in files `goals.html` and `goal-tree.html` are in
  the page root.* Every node heading holds one link to `/goals` and one to `/goal-tree`, each ending in that
  node's id. Every backlog row shown links to that row on the backlog page. The line of (b) is not printed.
  (d) *After each of the first three builds, every link is followed.* One that starts with `/` answers 200 from
  the server of P4, and if it points into the features or backlog page, that page holds the id after the `#`.
  One that starts with `#` points to an id on the page, and each node has at least one. An outside link is a
  full `https://` address and is not fetched. Any other form, an empty one or the word `None` included, is dead.
  (e) *Third build, after `goals.html` is removed.* The page holds no link to `/goals`, and the line of (b)
  names that page alone. A fourth build with `--out`, and a fifth with `--fragment-only`, hold links to all three.
  Before: (a) cannot be reached, since with no other page there is no features page [F9]; with the backlog page
  built, the page holds four links each to `/goals` and `/goal-tree` [F13]. (b) to (e): NOT RUN.
  **Not claimed:** that a link into the goals or goal-tree page reaches its node: the stand-ins hold no node
  ids, so (d) checks only that those two pages answer. Nothing here observes a link the tree's author wrote out
  in full.
- **P6. The page's own words are not about this repository.** Read on the page of P5's first build.
  (a) The page shows every node name and every open row's title of its own input.
  (b) No slug of this repository's `docs/features.md` is on the page as a whole word, the page's own link words
  `goals` and `goal-tree` left out by name.
  (c) No hook is installed in the world (installed: the project's `.claude/settings.json` names the hook script,
  and it exists), so the paragraph of class `built` gives the build time and the command that rebuilds the page,
  and says nothing of a hook or of which section can lag.
  (d) The page holds no sentence about a self-test.
  (e) The line of class `legend` that names the tree does not say `Enforced by` and does not name
  `check-features.py`, whose run is not claimed in this world.
  (f) A second world, with other counts of nodes and open rows, and no node name, row title or area of the
  first, shows all of its own names and none of the first's.
  (g) The page's own words, from the first pages of both worlds taken together, are exactly those the instrument
  holds: each piece of text shown, once, less the text of that world's tree and backlog in either case of
  letter, every number, the build's date and time, the commit and the mark for uncommitted changes. At the
  acceptance run a person reads the held words, finds none about this repository, and the record says so.
  Before: (c), (d), (e) red [F14] [F15] [F61]; (b) holds, the one slug found being the link word [F16]. (a), (f)
  and (g): NOT RUN, there being no template tree [F47] and no held words.
  **Not claimed:** words in an attribute or put in by a script, and words shown only for what neither world
  holds, such as a faulty tree, an absent node, a decision or a spec.
- **P7. Here, the suites, the two checkers and one fixed page are as they were, except as named.**
  "The base commit" is one commit of `master` from before this build's first change. The plan chooses it, the
  instrument holds it, and every later run compares with the same one; a tree whose history lacks it is NOT RUN. Here:
  (a) The suites of the six scripts of the cuts table exit 0, none with fewer cases than at the base commit; a
  case about the tray on a first page may move between `gen-backlog-page.py` and the file cut K shares it
  through, which are counted together.
  (b) `check-features.py` and `check-anchors.py` exit 0.
  (c) The base commit's generator and the tree's own, run over one fixed input (the same commit, documents and
  history, a scratch `HOME`, the variable unset, no `--out`, the three other pages present), give equal pages
  once these are set aside: in the bar, the date, the commit and the mark for uncommitted changes; in the
  `built` paragraph, the `Built` time and the count of PR subjects; the self-test sentence; the legend line; the legend paragraph on keyword matches
  (agreed by the owner 2026-12-30, backlog #1089).
  (d) The mutation list of each of the six holds at least one entry more than at the base commit for each cut
  that edits the script, each naming a case that cut added; the lists of the two scripts (a) counts together are
  counted together here too. The instrument's own list holds at least one entry for each of P1 to P8. The pin
  file agrees with every list. On the pull request, CI's mutation sweep and `check-sweep-growth.py` pass: that
  is CI's observation [F72], and the instrument runs neither.
  Before: (b) holds [F7]; four of the six suites exit 0 [F6] [F48]. **NOT RUN:** the suites of
  `explainer-serve.py` and `regen-pages.py`; the case counts; (c); and (d). Two builds of today's generator
  differed in the date, the commit, the `Built` time and the PR count [F17].
- **P8. A page that has its tray is replaced only by one that has it.** In (a) to (c), in the world, the
  composer finds no tray to lift: the seed page and every other page that has a tray are removed.
  (a) No page at the output: a page without the tray is written, a printed line beginning `⚠` says the tray is
  missing, exit 0.
  (b) A page without the tray at the output: it is replaced, with the same printed line, exit 0.
  (c) A page with the tray at the output: the file is byte for byte the same afterwards, exit 1, with the reason.
  (d) *The other failures.* The generator can see the composer's exit code and the file at the output [F90], so
  there are three more, each run once: a code other than 0, whatever was written (in the run, a page without the
  tray, and 3); 0 and no file written; 0 and a file without the tray. A features page with the tray is at the
  output, the seed page and a backlog page with its tray are in place, and `scripts/brief-compose.py` is a
  stand-in that loads and answers for the page root as the real one does, and leaves a marker when run. Each
  time the marker is there, the features page is byte for byte the same, and the build exits 1 with the reason.
  Before: (c) holds [F37]; (a) and (b) red, exit 1 with nothing written [F66] [F38]; (d) red: the first and
  third take the tray away, and the second is reported as written [F89]. **Not claimed:** a composer that never
  ends; no time limit is set on it today [F90].

**Not claimed by these items:** that `check-features` or `check-anchors` runs, or that any of the three suites
passes, outside this repository; that a faulty tree is named to the person (the table above); a real browser.

## 2. Scope and hours

| Part | What | Argued hours |
|---|---|---|
| Set | the subset and its two CI steps; the cases P1 to P8 in the instrument, red where §1 says red | 2.5 |
| Cuts J, K, M | the table above | 8.0 |
| Mutations | the entries for the three cuts and for the instrument's cases, the pin file, the growth line | 1.5 |
| Run | `--wave 3 --acceptance`, the tray round trip, the record, the calibration rows | 2.5 |
| | **Total, this spec** | **14.5** |
| | the checkers spec | 9.0 |
| | **Both** | **23.5** |

All hours are **argued**, in the inventory's unit (agent-run hours, review to the round cap included); nothing
was run to price them. Before their first review the two specs were argued at 18.5 h. The review's fixes add 5.0
h: 2.5 h in the checkers spec, itemized in its §2, and 2.5 h here: the wave's CI step and the Refresh case, 0.5
h; the page's own words and the composer's three other failures, 0.5 h; the mutation work, 1.5 h. The owner's H4
answer says waves 3 to 7 are re-priced once waves 1 and 2 are measured; the plan applies that ratio when it
lands.

**Out of scope.** The checkers and the suites (the checkers spec). The hook that rebuilds the page (wave 6; today: see F4, F58).
The goals page and the goal tree (wave 4). The public bar (owner, 2026-11-23, 2026-12-18, 2026-12-19: next
project first). What the page shows, except: links to absent pages become plain text (M), and three texts that
describe this repository change (K; P6 (c) to (e)).

**Staging.** Slices, in order: the subset and red cases; J; K; M; the acceptance run; the record. J and K both
edit `gen-features-page.py` and go one after the other; M waits for J. The acceptance run is
`check-explain-waves.py --wave 3 --acceptance --world <empty dir>`, recorded in
`docs/marketplace/wave-3-acceptance.md` with its commit and the reading of P6 (g). Runs are logged in
`docs/marketplace/spend-log.md` under wave 2's rules (wave-2 Q10-C, Q11-A).

**Order against wave 2.** Wave-2 spec §7 fails if the wave-3 plan is written while either wave-2 calibration row
is absent, and wave 2's Task 16 writes both. So this spec may be approved now; the rows of §3 are run again on
`master` after Task 16, and a row that moves is corrected here first; then the plan is written. FAILS IF the
plan's first commit predates those rows, or §3 names a commit older than Task 16's merge.

## 3. Facts

Every row was run on 2026-12-24 with a scratch `HOME`, and its output is pasted as it came: F69, F82 and F85 on
commit `d248a7b5e`; F89 and F90 on `33feee4f6`; F7, F67, F68 and F70 to F74 on `30f7f8801`; the rest on
`8f77bff09`. `git diff --stat ab5a8ba71 33feee4f6 -- scripts .claude .github docs/marketplace` printed nothing;
`ab5a8ba71` is `master`, wave 2 built through its Task 15.
**Run again on 2026-12-25** (§2, *Order against wave 2*), every row, on a clean checkout of `c25ec618e`: `master` with
wave 2's Task 16 merged (PR #801). One row moved, F60: its two line numbers were 1050 and 1054, and the row now
holds that commit's. Every other row printed what is pasted here, a date, a time, a commit and a `cksum` apart. A server row sets the port to 7423 and stops its
server. `[…]` marks whole lines cut. `<repo>` is the checkout, `<world>` the scratch world, `<scratch>` an empty
scratch folder. A row both specs use has one number.

- **R** rows run in `<repo>` with `HOME` set to an empty scratch folder and `EXPLAINER_SERVE_ROOT` unset.
- **W** rows start a new world. **+** rows continue in the world of the row above in this table, as that row
  left it; **+F17** continues from the row named. World rows run with `HOME=<world>/home` (an empty folder) and
  `EXPLAINER_SERVE_ROOT=<world>/docs/explainers` (not created).
- A page holds the time it was built, so a `cksum` is new in each run [F17]. A row that prints two is about
  whether the two are equal.
- The world is built by `python3 mkworld.py <repo> <world> tree.md`, both below. The tree is a stand-in for the
  template of cut K [F47].
- `<scratch>/both.sh` is one line: `printf '## GOAL alpha-node\n- fix · backlog #1 · the welcome screen\n' >
  docs/goal-threads.md; echo '{"answers": []}' > docs/goal-tree-answers.json; python3 scripts/check-features.py;
  echo "exit $?"; rm docs/goal-threads.md docs/goal-tree-answers.json`

```python
import importlib.util, os, shutil, subprocess, sys
from pathlib import Path
src, dst = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
spec = importlib.util.spec_from_file_location("css", src / "scripts/check-shipping-sets.py")
css = importlib.util.module_from_spec(spec); sys.modules["css"] = css; spec.loader.exec_module(css)
m = css.load_map(src / "docs/marketplace/components.json", src)
by_id = {c["id"]: c for c in m.components}
ids = list(m.subsets["explain-wave-2"]["components"]) + ["gen-features-page", "check-features", "check-anchors"]
rels = set().union(*(css.component_files(m, by_id[i], src) for i in ids))
dst.mkdir(parents=True)
for rel in sorted(rels):
    if (src / rel).is_file() and not (src / rel).is_symlink():
        (dst / rel).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src / rel, dst / rel)
(dst / "docs").mkdir(exist_ok=True); (dst / "home").mkdir()
shutil.copy2(dst / "scripts/backlog-template.md", dst / "docs/backlog.md")
shutil.copy2(sys.argv[3], dst / "docs/features.md")
who = {"GIT_AUTHOR_NAME": "w", "GIT_AUTHOR_EMAIL": "w@example.invalid", "GIT_COMMITTER_NAME": "w",
       "GIT_COMMITTER_EMAIL": "w@example.invalid", "HOME": str(dst)}
for a in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "commit", "-qm", "world"]):
    subprocess.run(a, cwd=dst, env={**os.environ, **who}, check=True)
```

```markdown
# Feature map

## SITE
slug: site
for: A small site that welcomes a reader and lets them search.

### alpha-node
state: built
for: Welcomes a new reader and tells them where to start.
areas: (onboarding)

### beta-node
state: built
for: Holds the written notes a reader follows.
areas: (docs)

### gamma-node
state: built
for: Everything the site itself does, search and print included.
areas: (site)
```

| Id | In | What is true on this commit | Command | Output |
|---|---|---|---|---|
| F1 | R | the wave-3 subset is not declared | `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-3` | `CANNOT RUN: 'explain-wave-3' is no subset of docs/marketplace/components.json`<br>exit 2 |
| F2 | R | a map with the subset added (wave 2's components and the three) closes | `python3 -c "import json; m = json.load(open('docs/marketplace/components.json')); s = m['subsets']; s['explain-wave-3'] = dict(s['explain-wave-2'], components=s['explain-wave-2']['components'] + ['gen-features-page', 'check-features', 'check-anchors']); json.dump(m, open('<scratch>/map.json', 'w'))"; python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json <scratch>/map.json --subset explain-wave-3` | […]<br>`explain-wave-3: 3 cwd-relative hand-off(s), 3 external read(s)`<br>`0 gaps`<br>exit 0 |
| F3 | R | each of the three reaches 10 or 11 components, and only the three lie outside wave 2 | `for c in gen-features-page check-features check-anchors; do python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json $c --subset explain-wave-2 \| grep -E '^outside\|components,'; done` | `outside: check-anchors`<br>`outside: check-features`<br>`outside: gen-features-page`<br>`gen-features-page: 11 components, 7.5 h next-project, 34 h public`<br>`outside: check-anchors`<br>`outside: check-features`<br>`check-features: 10 components, 6.5 h next-project, 29 h public`<br>`outside: check-anchors`<br>`outside: check-features`<br>`check-anchors: 10 components, 6.5 h next-project, 29 h public` |
| F4 | R | the hook that rebuilds the page reaches 27 components | `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json hook-regen-features-page --expect hook-regen-features-page \| tail -1` | `hook-regen-features-page: 27 components, 17.25 h next-project, 79.5 h public` |
| F5 | R | the instrument's waves are 1 and 2 | `python3 -c "import importlib.util as u, sys; s = u.spec_from_file_location('cew', 'scripts/check-explain-waves.py'); m = u.module_from_spec(s); sys.modules['cew'] = m; s.loader.exec_module(m); print(sorted(m.WAVES))"` | `[1, 2]` |
| F6 | R | five suites pass in this repository | `for s in gen-features-page check-features check-anchors brief-compose page_markup; do python3 scripts/$s.py --self-test > /dev/null 2>&1; echo "$s exit $?"; done` | `gen-features-page exit 0`<br>`check-features exit 0`<br>`check-anchors exit 0`<br>`brief-compose exit 0`<br>`page_markup exit 0` |
| F7 | R | both checkers pass in this repository | `python3 scripts/check-features.py > /dev/null; echo "exit $?"; python3 scripts/check-anchors.py > /dev/null; echo "exit $?"` | `exit 0`<br>`exit 0` |
| F8 | R | the tray driver is in the tree; the library it needs is not installed in this worktree | `ls scripts/explain-tray-drive.mjs node_modules` | `ls: node_modules: No such file or directory`<br>`scripts/explain-tray-drive.mjs` |
| F9 | W | the first features build fails and writes nothing | `python3 scripts/gen-features-page.py; echo "exit $?"; ls docs/explainers home/explainers` | `FAILED — brief-compose did not write <world>/home/explainers/features.html:`<br>`brief-compose: no explainer directory at <world>/docs/explainers. For a project's first page, re-run with`<br>`  --source .agents/skills/explain-topic/seed-page.html`<br>`exit 1`<br>`ls: docs/explainers: No such file or directory`<br>`ls: home/explainers: No such file or directory` |
| F10 | + | the `--print-out` option exists on the backlog generator only | `python3 scripts/gen-backlog-page.py --print-out; echo "exit $?"; python3 scripts/gen-features-page.py --print-out; echo "exit $?"` | `<world>/docs/explainers/backlog-table.html`<br>`exit 0`<br>[…]<br>`gen-features-page.py: error: unrecognized arguments: --print-out`<br>`exit 2` |
| F11 | + | the backlog generator builds its first page, with the tray, in the page root | `python3 scripts/gen-backlog-page.py; echo "exit $?"; grep -c 'id="qbox"' docs/explainers/backlog-table.html` | `no docs/backlog-page.json — the page was built without its groups and dependencies (absent means empty)`<br>`wrote <world>/docs/explainers/backlog-table.html  (5 rows, 4 open, Ask tray lifted)`<br>[…]<br>`exit 0`<br>`1` |
| F12 | + | with a page to lift the tray from, the features build passes and writes under `HOME`, not the page root | `python3 scripts/gen-features-page.py; echo "exit $?"; ls docs/explainers home/explainers; grep -c 'id="qbox"' home/explainers/features.html` | `wrote <world>/home/explainers/features.html  (4 nodes, 3 built, 0 declared absences, 5 fragments)`<br>[…]<br>`exit 0`<br>`docs/explainers:`<br>`backlog-table.fragment.html`<br>`backlog-table.html`<br>`home/explainers:`<br>`features.fragment.html`<br>`features.html`<br>`1` |
| F13 | + | links to other pages are drawn though only the backlog page exists | `grep -oE 'href="/[a-z-]+' home/explainers/features.html \| sort \| uniq -c` | `   5 href="/backlog-table`<br>`   1 href="/features`<br>`   4 href="/goal-tree`<br>`   4 href="/goals` |
| F14 | + | what the page says about its own rebuilding | `sed -n '/<p class="built">/,/<\/p>/p' home/explainers/features.html` | `<p class="built"><strong>Built 2026-12-24T10:43.</strong> Five of this page's six sources are`<br>`    files, and the regen hook rebuilds it when one changes. The sixth is <code>git log</code>,`<br>`    which no file-watcher can see: merging a PR changes what <em>Recent changes</em> should say and`<br>`    fires no hook. That section — and only that one — can lag; this timestamp is how you tell.`<br>`    0 PR subjects were read at that moment.</p>` |
| F15 | + | the page's one sentence about a self-test | `grep 'self-test' home/explainers/features.html` | `    one. ⚠ The capitalisation here is load-bearing: the self-test asserts the lower-case marker on` |
| F16 | + | one slug of this repository's feature tree is on the page: `goal-tree`, the link word | `for s in $(grep -E '^slug: \|^#{3,} ' <repo>/docs/features.md \| sed -E 's/^(slug: \|#+ )//'); do n=$(grep -o -- "\b$s\b" home/explainers/features.html \| wc -l); [ $n -gt 0 ] && echo "$s $n"; done; true` | `goal-tree        8` |
| F17 | + | two builds, a minute and one commit apart, differ in three values only | `cp home/explainers/features.html one.html; sleep 61; git -c user.name=w -c user.email=w@example.invalid commit -q --allow-empty -m 'second (#7)'; python3 scripts/gen-features-page.py > /dev/null; diff one.html home/explainers/features.html \| grep -oE '^[<>-]\|^[0-9]+c[0-9]+\|generated <time>[^<]*\|Built [^<]*\|[0-9]+ PR subjects.*'` | `239c239`<br>`<`<br>`generated <time>2026-12-24 10:43 · 6b8c907 · uncommitted changes`<br>`-`<br>`>`<br>`generated <time>2026-12-24 10:44 · 59f6235 · uncommitted changes`<br>`259c259`<br>`<`<br>`Built 2026-12-24T10:43.`<br>`-`<br>`>`<br>`Built 2026-12-24T10:44.`<br>`263c263`<br>`<`<br>`0 PR subjects were read at that moment.</p>`<br>`-`<br>`>`<br>`1 PR subjects were read at that moment.</p>` |
| F18 | W | a missing feature tree is refused; the message names no template | `rm docs/features.md; python3 scripts/gen-features-page.py; echo "exit $?"; ls docs/explainers home/explainers` | `CANNOT RUN — <world>/docs/features.md is missing. Treat this as NOT RUN.`<br>`exit 2`<br>`ls: docs/explainers: No such file or directory`<br>`ls: home/explainers: No such file or directory` |
| F19 | W | the tree checker refuses a project with neither goal-tree file | `python3 scripts/check-features.py` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>exit 2 |
| F20 | + | an area claimed by two nodes gets the same refusal | `sed -i '' 's/^areas: (docs)/areas: (docs), (onboarding)/' docs/features.md; python3 scripts/check-features.py` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>exit 2 |
| F21 | + | so does a row whose area no node claims | `git checkout -q docs/features.md; sed -i '' 's/(site\/print)/(billing)/' docs/backlog.md; python3 scripts/check-features.py` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>exit 2 |
| F22 | + | so does a node with a `done:` line | `git checkout -q docs/backlog.md; printf 'done: the welcome screen ships\n' >> docs/features.md; python3 scripts/check-features.py` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>exit 2 |
| F29 | W | the anchors audit refuses without the data file | `python3 scripts/check-anchors.py` | `CANNOT RUN — <world>/docs/backlog-page.json is missing, so G3 cannot be checked. Treat this as NOT RUN.`<br>exit 2 |
| F30 | + | given the data file, it fails on a floor of 22 documents | `echo '{"roots": {}, "depends": {}}' > docs/backlog-page.json; python3 scripts/check-anchors.py` | `FAILED — 3 anchor problem(s):`<br>[…]<br>`  ✗ CANNOT RUN — no directory at docs/superpowers/specs`<br>`  ✗ CANNOT RUN — no directory at docs/superpowers/plans`<br>`  ✗ only 0 documents carry a valid anchor header, below the floor of 22 — a header was deleted, or FLOOR is wrong`<br>[…]<br>exit 1 |
| F31 | W | the `gen-features-page` suite does not pass in the world | `python3 scripts/gen-features-page.py --self-test > out.txt 2>&1; echo "exit $?"; grep -E 'FAIL\|passed$' out.txt \| cut -c1-110` | `exit 1`<br>`  [FAIL] every REAL tagged row lands under a node, and only under tags the backlog filter gives it: got (False`<br>`  [FAIL] over the REAL tree, every index line's count is the card's own open-row count, by severity: got (Fals`<br>`  [FAIL] over the REAL tree, the nodes that claim no area are exactly these: got ['site'] want ['cloud-sync', `<br>`  [FAIL] the suite ended early: a raise outside any case: got RAISED KeyError: '0010' at gen-features-page.py:` |
| F32 | + | the `check-features` suite does not pass in the world | `python3 scripts/check-features.py --self-test > out.txt 2>&1; echo "exit $?"; grep -E 'FAIL\|passed$' out.txt \| cut -c1-110` | `exit 1`<br>`  [FAIL] the suite ended early: a raise outside any case: got RAISED StopIteration:  at check-features.py:925 ` |
| F33 | + | the `check-anchors` suite does not pass in the world | `python3 scripts/check-anchors.py --self-test > out.txt 2>&1; echo "exit $?"; grep -E 'FAIL\|passed$' out.txt \| cut -c1-110` | `exit 1`<br>`  [FAIL] G3 reads the shipped data file at docs/backlog-page.json, and it holds roots and depends: got 'RAISED`<br>`37/38 self-test cases passed` |
| F36 | W | backlog generator, a page with the tray exists, the composer fails: replaced by one without, exit 0 | `python3 scripts/gen-backlog-page.py > /dev/null; grep -c 'id="qbox"' docs/explainers/backlog-table.html; rm .agents/skills/explain-topic/seed-page.html; python3 scripts/gen-backlog-page.py; echo "exit $?"; grep -c 'id="qbox"' docs/explainers/backlog-table.html` | `1`<br>[…]<br>`wrote <world>/docs/explainers/backlog-table.html  (5 rows, 4 open)`<br>`⚠  WITHOUT the Ask tray — brief-compose.py could not lift one:`<br>[…]<br>`exit 0`<br>`0` |
| F37 | W | features generator, a page with the tray exists, the composer fails: the page is kept, exit 1 | `python3 scripts/gen-backlog-page.py > /dev/null; python3 scripts/gen-features-page.py > /dev/null; cksum < home/explainers/features.html; rm docs/explainers/backlog-table.html; python3 scripts/gen-features-page.py; echo "exit $?"; cksum < home/explainers/features.html; grep -c 'id="qbox"' home/explainers/features.html` | `1084320602 37289`<br>`FAILED — brief-compose did not write <world>/home/explainers/features.html:`<br>[…]<br>`exit 1`<br>`1084320602 37289`<br>`1` |
| F38 | + | features generator, a page without the tray exists, the composer fails: the page is kept, exit 1 | `echo '<p>old page, no tray</p>' > home/explainers/features.html; python3 scripts/gen-features-page.py; echo "exit $?"; cat home/explainers/features.html` | `FAILED — brief-compose did not write <world>/home/explainers/features.html:`<br>[…]<br>`exit 1`<br>`<p>old page, no tray</p>` |
| F39 | R | the rebuild script marks a page as failed for exit 1 and removes the mark for exit 0 | `mkdir -p <scratch>/pages; EXPLAINER_SERVE_ROOT=<scratch>/pages python3 -c "import importlib.util as u, pathlib, sys; s = u.spec_from_file_location('rp', 'scripts/regen-pages.py'); m = u.module_from_spec(s); sys.modules['rp'] = m; s.loader.exec_module(m); d = pathlib.Path('<scratch>/pages'); [print(rc, m.mark_pages([{'page': 'features', 'rc': rc, 'tail': 'FAILED'}], d), sorted(p.name for p in d.iterdir())) for rc in (1, 0)]"` | `1 ['⚠  FAILED banner raised on: features (it stays until the page rebuilds)'] ['features.html.regen-failed']`<br>`0 [] []` |
| F45 | R | CI has no step that names the wave-3 subset | `grep -c 'explain-wave-3' .github/workflows/ci.yml` | `0`<br>exit 1 |
| F47 | R | the backlog template is in the tree; a feature-tree template is not | `ls scripts/backlog-template.md scripts/features-template.md` | `ls: scripts/features-template.md: No such file or directory`<br>`scripts/backlog-template.md`<br>exit 1 |
| F48 | R | the backlog generator's suite passes in this repository | `python3 scripts/gen-backlog-page.py --self-test \| tail -1` | `342/342 passed` |
| F49 | R | the features generator's closure leaves out three of wave 2's components; the wave-1 server is one | `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json gen-features-page --subset explain-wave-2` | `outside: check-anchors`<br>`outside: check-features`<br>`outside: gen-features-page`<br>`missing: contract-explainer-delivery`<br>`missing: explainer-serve`<br>`missing: skill-explain-topic`<br>`gen-features-page: 11 components, 7.5 h next-project, 34 h public`<br>exit 1 |
| F51 | W | a backlog row whose area no node claims: the generator refuses, names neither the area nor the row, and writes no page; the checker, given both goal-tree files, names the area | `python3 scripts/gen-backlog-page.py > /dev/null; sed -i '' 's/(site\/print)/(billing)/' docs/backlog.md; python3 scripts/gen-features-page.py; echo "exit $?"; ls home/explainers; sh <scratch>/both.sh` | `REFUSED — G7: the cards' primary open-gap counts sum to 3, but the backlog has 4 distinct open rows. A row is counted under ONE node (its primary); the others show it as shared.`<br>`exit 1`<br>`ls: home/explainers: No such file or directory`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ backlog area `billing` is claimed by no node — its rows cannot appear ``<br>`exit 1` |
| F52 | + | an area claimed by two nodes: the page is built and holds no band about the tree; the checker names the area | `git checkout -q docs/backlog.md; sed -i '' 's/^areas: (docs)/areas: (docs), (onboarding)/' docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' home/explainers/features.html; sh <scratch>/both.sh` | `exit 0`<br>`0`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ area `onboarding` is claimed 2 times, by: alpha-node, beta-node — two spellings of one tag are one tag; keep a single entry ``<br>`exit 1` |
| F53 | + | a `state:` value outside the grammar, on three nodes: the same | `git checkout -q docs/features.md; sed -i '' 's/^state: built/state: weird/' docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' home/explainers/features.html; sh <scratch>/both.sh` | `exit 0`<br>`0`<br>`FAILED — 3 feature-map problem(s):`<br>``   ✗ features.md:7: `alpha-node` has state 'weird'; expected `built`, `absent`, or no `state:` line ``<br>[…]<br>`exit 1` |
| F54 | + | a node with no `for:` line: the same | `git checkout -q docs/features.md; sed -i '' '/^for: Welcomes/d' docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' home/explainers/features.html; sh <scratch>/both.sh` | `exit 0`<br>`0`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ features.md:7: `alpha-node` has no `for:` line — every node says what it is for ``<br>`exit 1` |
| F55 | + | a malformed `done:` line: the page is built, the run prints a warning naming the line, and the page holds a band; the checker names the line | `git checkout -q docs/features.md; printf 'done: the welcome screen ships\n' >> docs/features.md; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' home/explainers/features.html; sh <scratch>/both.sh` | `⚠ docs/features.md has 1 problem(s) — run scripts/check-features.py:`<br>``   ✗ features.md:21: `gamma-node` has a malformed `done:` line — the form is `done: YYYY-MM-DD HH:MM "<the owner's words>"`: a date, a time, and the owner's words in double quotes ``<br>`exit 0`<br>`1`<br>`FAILED — 1 feature-map problem(s):`<br>[…]<br>`exit 1` |
| F56 | + | a well-formed `done:` line: with neither goal-tree file the checker refuses; the page is built with no band; with both files, the threads file not recording the request, the checker fails | `git checkout -q docs/features.md; printf 'done: 2026-12-24 10:00 "yes"\n' >> docs/features.md; python3 scripts/check-features.py; echo "exit $?"; python3 scripts/gen-features-page.py > /dev/null; echo "exit $?"; grep -c 'does not validate' home/explainers/features.html; sh <scratch>/both.sh` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>`exit 2`<br>`exit 0`<br>`0`<br>`FAILED — 1 feature-map problem(s):`<br>``   ✗ features.md:17: `gamma-node` is marked done at 2026-12-24 10:00 citing "yes", but docs/goal-threads.md records no such request under a `## GOAL` heading naming this node — copy the request line exactly, time and words ``<br>`exit 1` |
| F58 | R | the hook that rebuilds this repository's features page exits without building unless the edited file is in one of six path families; otherwise it calls the rebuild script | `grep -nE '^  \*/docs\|^  \*\) exit\|regen-pages\.py" ' .claude/hooks/regen-features-page.sh` | `67:  */docs/features.md\|docs/features.md) ;;`<br>`68:  */docs/backlog.md\|docs/backlog.md) ;;`<br>`69:  */docs/adr/*.md\|docs/adr/*.md) ;;`<br>`70:  */docs/superpowers/specs/*.md\|docs/superpowers/specs/*.md) ;;`<br>`71:  */docs/superpowers/plans/*.md\|docs/superpowers/plans/*.md) ;;`<br>`72:  */docs/reviews/*\|docs/reviews/*) ;;`<br>`73:  *) exit 0 ;;`<br>`78:OUT=$(python3 "$REPO/scripts/regen-pages.py" --page features --after-edit 2>&1)` |
| F59 | R | the map lists the backlog template among the backlog generator's files, and only the script for the features generator; the shipping sets name the backlog template twice | `python3 -c "import json; [print(c['id'], c['files']) for c in json.load(open('docs/marketplace/components.json'))['components'] if c['id'] in ('gen-backlog-page', 'gen-features-page')]"; grep -c 'backlog-template.md' docs/marketplace/shipping-sets.json` | `gen-features-page ['scripts/gen-features-page.py']`<br>`gen-backlog-page ['scripts/gen-backlog-page.py', 'scripts/backlog-template.md']`<br>`2` |
| F60 | R | CI has one closure step for each of waves 1 and 2 | `grep -n 'name: shipping subset' .github/workflows/ci.yml` | `1052:      - name: shipping subset explain-wave-1 is closed`<br>`1056:      - name: shipping subset explain-wave-2 is closed (W-7)` |
| F61 | +F17 | the page's line about its tree names a checker as enforcing it | `sed -n '/class="legend">Tree/,/<\/p>/p' home/explainers/features.html` | `  <p class="legend">Tree: <code>docs/features.md</code> · Enforced by`<br>`    <code>scripts/check-features.py</code> · Rendered by`<br>`    <code>scripts/gen-features-page.py</code>.</p>` |
| F62 | W | with the variable unset, the backlog generator's page goes under `HOME` | `env -u EXPLAINER_SERVE_ROOT python3 scripts/gen-backlog-page.py --print-out; echo "exit $?"` | `<world>/home/explainers/backlog-table.html`<br>`exit 0` |
| F63 | R | the tray driver loads the library jsdom | `grep -n 'await import(' scripts/explain-tray-drive.mjs` | `44:  const mod = await import("jsdom");` |
| F65 | R | the rebuild script marks a page as failed for exits 2, 75 and 4 as well, and removes the mark at 0 | `mkdir -p <scratch>/pages2; EXPLAINER_SERVE_ROOT=<scratch>/pages2 python3 -c "import importlib.util as u, pathlib, sys; s = u.spec_from_file_location('rp', 'scripts/regen-pages.py'); m = u.module_from_spec(s); sys.modules['rp'] = m; s.loader.exec_module(m); d = pathlib.Path('<scratch>/pages2'); [print(rc, m.mark_pages([{'page': 'features', 'rc': rc, 'tail': 'FAILED'}], d), sorted(p.name for p in d.iterdir())) for rc in (2, 0, 75, 0, 4, 0)]"` | `2 ['⚠  FAILED banner raised on: features (it stays until the page rebuilds)'] ['features.html.regen-failed']`<br>`0 [] []`<br>`75 ['⚠  FAILED banner raised on: features (it stays until the page rebuilds)'] ['features.html.regen-failed']`<br>`0 [] []`<br>`4 ['⚠  FAILED banner raised on: features (it stays until the page rebuilds)'] ['features.html.regen-failed']`<br>`0 [] []` |
| F66 | W | with no page and the seed page removed, the first features build fails the same way and writes nothing | `rm .agents/skills/explain-topic/seed-page.html; python3 scripts/gen-features-page.py; echo "exit $?"; ls docs/explainers home/explainers` | `FAILED — brief-compose did not write <world>/home/explainers/features.html:`<br>`brief-compose: no explainer directory at <world>/docs/explainers. For a project's first page, re-run with`<br>`  --source .agents/skills/explain-topic/seed-page.html`<br>`exit 1`<br>`ls: docs/explainers: No such file or directory`<br>`ls: home/explainers: No such file or directory` |
| F67 | W | the built page holds a Refresh button; the wave-1 server answers its request with 400 and marks nothing | `python3 scripts/gen-backlog-page.py > /dev/null; python3 scripts/gen-features-page.py > /dev/null; grep -c 'chrome-lbl">Refresh' home/explainers/features.html; EXPLAINER_SERVE_PORT=7423 python3 scripts/explainer-serve.py > /dev/null 2>&1; curl -s -w '\n%{http_code}\n' -X POST -H 'Origin: http://127.0.0.1:7423' -H 'Content-Type: application/json' -d '{"page": "features"}' http://127.0.0.1:7423/regenerate; EXPLAINER_SERVE_PORT=7423 python3 scripts/explainer-serve.py --stop > /dev/null 2>&1; ls home/explainers` | `1`<br>`no page runner is registered — nothing is rebuildable in this install.`<br>`400`<br>`features.fragment.html`<br>`features.html` |
| F68 | + | with the two files of the runner copied in and nothing else of its closure, the same request answers 500: the generator exits 2 after a failed `git fetch`, and the page is marked failed | `cp <repo>/scripts/regen-pages.py <repo>/scripts/explainer-pages.json scripts/; EXPLAINER_SERVE_PORT=7423 python3 scripts/explainer-serve.py > /dev/null 2>&1; curl -s -w '\n%{http_code}\n' -X POST -H 'Origin: http://127.0.0.1:7423' -H 'Content-Type: application/json' -d '{"page": "features"}' http://127.0.0.1:7423/regenerate \| cut -c1-120; EXPLAINER_SERVE_PORT=7423 python3 scripts/explainer-serve.py --stop > /dev/null 2>&1; ls home/explainers` | `gen-features-page.py exited 2. NOT REBUILT.`<br>``es NOT rebuilt: `git fetch origin master` failed (exit 128: fatal: 'origin' does not appear to be a git repository fatal``<br>`⚠  FAILED banner raised on: features (it stays until the page rebuilds)`<br>`500`<br>`features.fragment.html`<br>`features.html`<br>`features.html.regen-failed` |
| F69 | W | features generator, a page with the tray exists, the seed page and the backlog page are in place, and the composer loads but exits 3 when run: it was reached, and the page is kept with its tray, exit 1 | `python3 scripts/gen-backlog-page.py > /dev/null; python3 scripts/gen-features-page.py > /dev/null; cksum < home/explainers/features.html; sed -i '' '/^if __name__ == "__main__":/,$d' scripts/brief-compose.py; printf 'if __name__ == "__main__":\n    open("composer-ran", "w").close()\n    sys.exit(3)\n' >> scripts/brief-compose.py; python3 scripts/gen-features-page.py; echo "exit $?"; cksum < home/explainers/features.html; grep -c 'id="qbox"' home/explainers/features.html; ls composer-ran .agents/skills/explain-topic/seed-page.html docs/explainers/backlog-table.html` | `3575386588 37289`<br>`FAILED — brief-compose did not write <world>/home/explainers/features.html:`<br>[…]<br>`exit 1`<br>`3575386588 37289`<br>`1`<br>`.agents/skills/explain-topic/seed-page.html`<br>`composer-ran`<br>`docs/explainers/backlog-table.html` |
| F70 | R | CI runs the instrument's cases for waves 1 and 2, and has no step for wave 3 | `grep -cE -- '--wave [12] --run --require' .github/workflows/ci.yml; grep -c -- '--wave 3' .github/workflows/ci.yml` | `2`<br>`0` |
| F71 | R | the goals and goal-tree generators write under `HOME` by default | `grep -n '^DEFAULT_OUT' scripts/gen-goals-page.py scripts/goal-tree.py` | `scripts/gen-goals-page.py:111:DEFAULT_OUT = pathlib.Path.home() / "explainers" / "goals.html"`<br>`scripts/goal-tree.py:152:DEFAULT_OUT = pathlib.Path.home() / "explainers" / "goal-tree.html"` |
| F72 | R | the pin file and the growth file exist, each of eight scripts has a mutation list, and CI has one step that runs the lists and one that checks the growth file | `ls scripts/mutations/expected_mutations.py scripts/sweep-growth.jsonl; for s in gen-features-page gen-backlog-page brief-compose page_markup explainer-serve regen-pages check-features check-anchors; do ls scripts/mutations/$s.json; done; grep -c 'check-plan-code.py --mutate \.' .github/workflows/ci.yml; grep -c 'check-sweep-growth.py --base' .github/workflows/ci.yml` | `scripts/mutations/expected_mutations.py`<br>`scripts/sweep-growth.jsonl`<br>`scripts/mutations/gen-features-page.json`<br>`scripts/mutations/gen-backlog-page.json`<br>`scripts/mutations/brief-compose.json`<br>`scripts/mutations/page_markup.json`<br>`scripts/mutations/explainer-serve.json`<br>`scripts/mutations/regen-pages.json`<br>`scripts/mutations/check-features.json`<br>`scripts/mutations/check-anchors.json`<br>`1`<br>`1` |
| F73 | R | the page runner reaches 26 components, 17 of them outside wave 2 | `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json regen-pages --subset explain-wave-2 > <scratch>/o.txt; echo "exit $?"; grep -c '^outside' <scratch>/o.txt; tail -1 <scratch>/o.txt` | `exit 1`<br>`17`<br>`regen-pages: 26 components, 16.75 h next-project, 79 h public` |
| F74 | W | neither goal-tree file: a `state:` value outside the grammar, and then a node with no `for:` line, get the same refusal | `sed -i '' 's/^state: built/state: weird/' docs/features.md; python3 scripts/check-features.py; echo "exit $?"; git checkout -q docs/features.md; sed -i '' '/^for: Welcomes/d' docs/features.md; python3 scripts/check-features.py; echo "exit $?"` | `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>`exit 2`<br>`CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be checked. Treat this as NOT RUN.`<br>`exit 2` |
| F82 | R | the server's list of pages written under the page root holds only the backlog page; the server and the rebuild script are the two scripts that read it; a case of the rebuild script's suite expects every other page under `HOME` | `grep -lE '^[^#]*SERVED_ROOT_PAGES' scripts/*.py; grep -n '^SERVED_ROOT_PAGES' scripts/explainer-serve.py; grep -n 'if pg == "backlog-table" else' scripts/regen-pages.py` | `scripts/explainer-serve.py`<br>`scripts/regen-pages.py`<br>`545:SERVED_ROOT_PAGES = frozenset({"backlog-table"})`<br>`1146:         ({pg: [_home_lit] if pg == "backlog-table" else [f"pathlib.Path.home() / 'explainers' / '{pg}.html'"]` |
| F85 | R | of the 17, the three of this wave set aside, 14 are left, 8.75 h at the next-project bar | `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json regen-pages --subset explain-wave-2 \| grep '^outside' \| python3 -c 'import json,re,sys; h={r["id"]:r["cost"]["next_project_hours"] for r in json.load(open("docs/marketplace/inventory.json"))["rows"]}; a={"gen-features-page","check-features","check-anchors"}; n=[i for i in re.findall(r"^outside\W+([\w-]+)",sys.stdin.read(),re.M) if i not in a]; print(len(n), sum(h[i] for i in n))'` | `14 8.75` |
| F89 | W | features generator, a page with the tray exists, and the composer is a stand-in that is reached each time: it writes a page without the tray and exits 3, and the tray is lost, exit 1; it writes nothing and exits 0, and the old page stays, reported as written, exit 0; it writes a page without the tray and exits 0, and the tray is lost, exit 0 | `python3 scripts/gen-backlog-page.py > /dev/null; python3 scripts/gen-features-page.py > /dev/null; cp home/explainers/features.html old.html; cp scripts/brief-compose.py real.py; for s in 'w(); sys.exit(3)' 'pass' 'w()'; do cp old.html home/explainers/features.html; sed '/^if __name__ == "__main__":/,$d' real.py > scripts/brief-compose.py; printf 'def w(): open(sys.argv[sys.argv.index("--out") + 1], "w").write("<p>no tray</p>")\nif __name__ == "__main__":\n    open("ran", "a").write("x"); %s\n' "$s" >> scripts/brief-compose.py; python3 scripts/gen-features-page.py > o.txt 2>&1; echo "exit $?"; head -1 o.txt \| cut -c1-6; grep -c 'id="qbox"' home/explainers/features.html; done; cat ran` | `exit 1`<br>`FAILED`<br>`0`<br>`exit 0`<br>`wrote `<br>`1`<br>`exit 0`<br>`wrote `<br>`0`<br>`xxx` |
| F90 | R | what the features generator sees of the composer: its exit code, and whether a file is at the output. It starts it with the Python already running, and sets no time limit | `sed -n '/ r = subprocess.run($/,/is_file()/p' scripts/gen-features-page.py \| grep -E 'sys.executable\|cwd=\|returncode'` | `            [sys.executable, str(ROOT / "scripts" / "brief-compose.py"),`<br>`            cwd=ROOT, capture_output=True, text=True)`<br>`    if r.returncode != 0 or not args.out.is_file():` |

## 4. Risks

1. **A template is a second copy of the tree's grammar** and can rot. Answer: the instrument builds from the
   templates on every run (P2), and a CI step runs it (P1 (e)).
2. **Cut M makes a missing page quiet** until the features page is built again. Answer: the run names each page
   it did not link to (P5 (b)). Transitional: wave 4 ships those pages.
3. **A first page can come without its tray, and only the run says so.** Under Q3's recommended answer this
   happens only where there was no tray to lose (P8).
4. **Until the checkers spec is built, a faulty tree is mostly not named** (the table in *In plain words*). If
   that spec is not built, this stands.
5. **The legend line changes in this repository too** (P6 (e), P7 (c)), where the checker does enforce the tree.

## 5. Carried to the plan

Not decided here; the plan confirms each by building: every caller of the link function and every reader of the
seed page's name; when the tray is retried from the seed page, and how the features generator reaches the
composer; how the server's Refresh reaches the failure mark ([F39] calls the marking step alone).

## 6. Questions for the owner

Each table has a row for each situation considered. "Today" holds what a row observed, or NOT RUN; the
option columns hold the outcome proposed. The checkers spec holds Q1, Q2 and Q5b.

### Q3 — What does a build do when the Ask tray cannot be made?

| Situation | Today | A — write the page without the tray | A′ — exit 1 whenever the tray cannot be made | A″ (recommended) — replace a page that has its tray only by one that has it |
|---|---|---|---|---|
| no feature tree | No page. Exit 2; the message names nothing to copy [F18]. | No page. Exit 2; the message names the shipped template and the copy command. | As A. | As A. |
| no page yet; the seed page gives a tray | No page. Exit 1 [F9]. | A page with the tray. Exit 0. | As A. | As A. |
| no page yet; the seed page is gone | No page. Exit 1 [F66]. | A page without the tray. Exit 0, and a printed warning. The reader sees no Ask button and no word about it. | No page. Exit 1 and the reason. | As A. |
| a page **with** the tray exists; the composer finds no tray to lift, or fails in one of the three ways of P8 (d) | No tray to lift: the old page is kept, exit 1 [F37]. A code other than 0: kept, exit 1 [F69], unless the composer had already written over it [F89]. 0 and no file: kept, but reported as written, exit 0 [F89]. 0 and a file without the tray: the tray is gone, exit 0 [F89]. | The page is replaced by one without the tray. Exit 0, and a printed warning. The reader loses the Ask button. | The old page is kept. Exit 1. | As A′: the reader keeps the Ask button on an older page. |
| a page **without** the tray exists; the composer finds no tray to lift | The old page is kept. Exit 1 [F38]. | The page is replaced, without a tray as before. Exit 0, and a printed warning. | The old page is kept. Exit 1. The reader never gets a newer page. | As A. |

Recommended: **A″**. Cost: cut K is 3.5 h; under A or A′ it is 3.0 h, total 14.0 h. Structural: it fixes what a
rebuild may do to a page a reader is using.

- Where a build that exits 1 was started through `regen-pages.py`, that script marks the page as failed, and
  removes the mark at exit 0 [F39] [F65]. Whether the served page then shows a banner: NOT RUN.
- The backlog generator replaces a page that has its tray, as column A describes [F36]. Whether it should
  follow A″ is not wave 3's to change; it is filed as its own question when this spec is approved.
- Wave 2 answered the refusal, the template and the first page's tray for the backlog page only (wave-2 Q3-A,
  Q4-A), so they are asked again here.

### Q4 — Links to pages that do not exist

| Situation | Today | A (recommended) — a link only when its page exists | B — leave the links until wave 4 | C — remove the goals and goal-tree links |
|---|---|---|---|---|
| the backlog page is not built yet | No features page at all: exit 1 [F9]. | Each backlog row shows its text, not a link. The run names the page it did not link to. | Each backlog row links to a page that is not there. | As B. |
| the goals and goal-tree pages are absent (every project until wave 4) | Links to both are on the page [F13]. | The two words show as plain text. The run names both pages. | Two links under each node lead nowhere until wave 4. | Neither word is on the page. |
| all three pages are present, each holding the ids linked to | NOT RUN. | Every backlog link leads to its row. The other links are drawn and their pages answer; that one reaches its node is not claimed until wave 4. | As A. | The backlog links lead to their rows; the other two are gone until wave 4. |
| all three files are present, but the goals or goal-tree page lacks a node's id (the stand-ins of P5; a page older than the tree) | NOT RUN. | The link is drawn and the page answers, at its top and not at the node. Not claimed until wave 4. | As A. | No such link. |

Recommended: **A** (cut M), 2.5 h. B is 0 h, total 12.0 h, and P5 cannot be met. C is about 1 h, total
about 13.0 h. Transitional for the goals and goal-tree pages; lasting for the backlog page, which a project may not
have built yet.

### Q5a — Is the wave-3 subset cumulative?

Wave 2 answered this for its own subset (wave-2 Q5), so it is asked, not assumed.

| Situation | A (recommended) — wave 2's components and the three | B — only the three and what they reach | C — A, and the page runner `regen-pages` |
|---|---|---|---|
| what a new project has on disk | Everything wave 2 shipped, and the three. | The three and their closure, which leaves out three of wave 2's components, the wave-1 server among them [F49]. | As A, and 14 more components: the 17 of [F73] less the three already in A. |
| the reader of the page | The page of P2, served, with its tray. Its backlog rows are plain text on the first build, and links once the backlog page is built (P5 (a), (c)). | A file to open by hand, with no server to send a question to. | As A. |
| the reader presses Refresh | The server answers that no page runner is registered, and the page is unchanged [F67] (P4 (d)). The page is rebuilt by the command it names (P6 (c)). | There is no server to answer. | NOT RUN with all 14 installed. With only the runner's two files copied in: the page is not rebuilt and is marked failed [F68]. |

Recommended: **A**, at no cost beyond §2. B would also be a second way to state a wave. C is 8.75 h more at
the next-project bar, the inventory's own figures for the 14 added up [F85]; the hook that calls the runner is
wave 6. Structural.

Decided earlier for every wave, so cited and not asked: the page root is per project (wave-1 Q4-A); one
instrument, by wave (wave-2 Q8-A); the bar is the owner's next project (H4).
