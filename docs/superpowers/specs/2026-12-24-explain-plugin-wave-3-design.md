# Explain-plugin wave 3 — the features page, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** 🟡 DRAFT — rewritten 2026-12-24 in a new form, for the owner to approve. Nothing is implemented. The
first review round of this form is owed (review ids `spec-explain-wave-3-redesign-r1-*`). Every open decision is a
question in §8, with a recommended answer, its cost, and whether it is structural or transitional.

**What the figures rest on.** Every statement about how the code behaves is a row of §4, run on 2026-12-24 at
commit `1a0e793c5`, whose `scripts/` folder equals `master` at `ab5a8ba71` (wave 2 built through its Task 15,
PR #795). A sentence elsewhere that says how the code behaves ends with the row it rests on, as `[F9]`. The hours
are argued, not run (§3).

## In plain words

Wave 1 shipped the explainer page and its Ask tray. Wave 2 shipped the backlog page. Wave 3 ships the
**features page**: one page that shows a project's feature tree, and under each feature its open backlog rows,
decisions, specs and recent changes. It also ships the two checkers the page is built from, `check-features` and
`check-anchors`.

Three terms are used throughout:

- **Subset**: the named list of components a wave ships, declared in `docs/marketplace/components.json`.
- **Page root**: the one folder pages are written to and served from. It is `~/explainers` unless the variable
  `EXPLAINER_SERVE_ROOT` is set. A project keeps its own pages by setting that variable to its own
  `docs/explainers` folder; that is a step the person takes, and the goal below names it.
- **Other pages**: the pages the features page links to. There are three: the backlog page (`/backlog-table`,
  wave 2), the goals page (`/goals`) and the goal-tree page (`/goal-tree`), both wave 4.

**The work is in five cuts.** Declaring the wave-3 subset is one line: the three components reach nothing outside
wave 2's subset but each other [F3]. Each cut is a place where one of the three assumes it runs in this repository:

| # | In a new project, before wave 3 | After wave 3 |
|---|---|---|
| J | the page is written under `HOME` though the project has set its page root [F12] | it goes where the backlog page goes |
| K | with no feature tree, the refusal names nothing to copy [F18]; with one, the first build is exit 1 and no page [F9] | the refusal names a shipped template, and the first page is built with its Ask tray |
| L | `check-features` refuses unless two goal-tree files exist [F19] (the goal tree is wave 4) | a project with neither file keeps no goal tree, and the check says so |
| M | the page links to the goals and goal-tree pages though neither exists [F13] | a link to another page is drawn only when that page exists |
| N | the three suites read this repository's own files, and fail or stop early without them [F31] [F32] [F33] | each suite builds its own fixtures; a case that needs a real file says NOT RUN by name |

**What is cut from the wave.** `check-anchors` ships as a library only (§8 Q1). Claimed: it loads, and its suite
passes. Not claimed: its plain run in another project. The hook that rebuilds the page on every edit stays in
wave 6.

**What could not be run.** Of the eleven observations that define done (§2), eight were run on this commit and
their output is in §4. Three have a part marked NOT RUN, with the reason in the item: 4, 9 and 10.

**There is a smaller wave.** The goal speaks only of the page. Leaving out cuts L and N ships the page and makes
all three components libraries: 12.5 h against 17.5 h (§3, §8 Q6).

## 1. Why this is a spec and not a plan

The steering page prices wave 3 at 1.5 hours for two components and treats it as packaging. Running the three in
a world that holds only what would ship found the five cuts above, and three of them are the owner's decisions:
what `check-anchors` is to a stranger (Q1), what `check-features` does with no goal tree (Q2), and how much of
the wave to ship (Q6).

## 2. Goal, and what "done" means

**Goal.** In a repository that has only the wave-3 subset installed, a person sets `EXPLAINER_SERVE_ROOT` to the
project's `docs/explainers`, writes a feature tree from the shipped template, runs one command, and gets the
features page with a working Ask tray, served by the wave-1 server. No sentence on the page describes this
repository, and no link on it is dead.

**Done** is the eleven items below, written for the recommended answers of §8. Each is a named case of the wave
instrument (`scripts/check-explain-waves.py --wave 3`, wave-2 Q8-A) run on the merged tree. **An item FAILS IF any
of its lettered observations is false.** Each item names one wrong build it catches, and says what the same check
gives on the commit of §4.

"The world" is a folder the instrument stages: an empty git repository holding only the files the map lists for
the `explain-wave-3` subset, its own `HOME`, `EXPLAINER_SERVE_ROOT` set to its `docs/explainers`,
`docs/backlog.md` copied from `scripts/backlog-template.md` and `docs/features.md` copied from
`scripts/features-template.md`, neither edited.

1. **The subset is closed, and it is what the world is built from.**
   - (a) `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json
     --subset explain-wave-3` exits 0 and prints `0 gaps`, with no `gap:` or `REFUSED:` line.
   - (b) The subset is wave 2's eleven components plus `gen-features-page`, `check-features` and `check-anchors`.
   - (c) A CI step runs that command.

   Catches: a subset that leaves a needed file out; items 2 to 9 are staged from its file list, so they go red
   too. Before: red on (a) and (c) [F1] [F45]; a copy of the map with the subset added closes [F2].
2. **The first page builds, and it goes where the backlog page goes.**
   - (a) In the world, with the page root empty, `python3 scripts/gen-features-page.py` exits 0 and prints a line
     beginning `wrote <world>/docs/explainers/features.html`.
   - (b) That file exists and holds one node heading for each node of the template tree, and no other.
   - (c) Nothing exists under `<HOME>/explainers`.
   - (d) For each setting below, the features generator and the backlog generator are each run twice from the
     same folder, once with `--print-out` and once to build. The two generators agree on the printed path (the
     file name exchanged), on both exit codes and on the folders created. The settings of the variable: unset;
     blank; the project's own `docs/explainers`, present; the same, missing, run from the top folder; the same,
     missing, run from a subfolder; a file; a missing folder elsewhere; the project's `docs` a symlink (a name
     that points to another folder); a symlink elsewhere.

   Catches: a generator that built nothing or an empty page (b); one with a page-root rule of its own (d).
   Before: red on (a) [F9], and on (d), since the features generator refuses `--print-out` [F10].
3. **No feature tree is a named refusal that leads to a page.**
   - (a) In the world with `docs/features.md` removed, the generator exits 2 and leaves no file in the page root.
   - (b) It prints `CANNOT RUN — <world>/docs/features.md is missing.` followed by exactly one copy command, which
     names `scripts/features-template.md`, a file of the subset.
   - (c) The instrument runs that printed command unchanged and builds again: the result meets item 2 (a) to (c).

   Catches: a message that names a file the project was never given. Before: (a) holds and (b) is red, since
   the message names no template [F18] and no such template exists [F47].
4. **The tray works on that first page.** The page of item 2 is fetched from the wave-1 server started in the
   world and loaded by the wave-2 tray driver (`scripts/explain-tray-drive.mjs`). The driver runs the page's own
   script in jsdom, a library that stands in for a browser; it is not a real browser, which is wave 2's bound.
   - (a) The driver types a marker made fresh for the run into `#qbox`, clicks `#sendbtn`, and `#sentnote` comes
     to read `✓ Sent`.
   - (b) The marker is then in the world's `questions.md` exactly once, in an entry whose heading names the
     features page.
   - (c) A driver that did not start is CANNOT RUN, exit 2, never a pass.

   Catches: a page that shows the tray and sends the question nowhere. Before: **NOT RUN.** There is no first
   page to drive [F9], and the library the driver needs is not installed in the worktree this was written in
   [F8]. On a later build the page does hold the tray's markup [F12].
5. **No link is dead, and links appear when their pages do.** Two builds in the world.
   - (a) *First build, only the features page in the page root.* The page holds no link to `/backlog-table`,
     `/goals` or `/goal-tree`. Each node heading shows the words `goals` and `goal-tree`, and each backlog row
     shows its text, all as plain text. No row is marked "no such backlog row".
   - (b) The first build prints one line naming the three pages it did not link to.
   - (c) *Second build, after the backlog page is built and stand-in files `goals.html` and `goal-tree.html` are
     placed in the page root.* Every node heading holds one link to `/goals` and one to `/goal-tree`, each ending
     in that node's own id. Every backlog row shown links to that row on the backlog page. The line of (b) is not
     printed.
   - (d) *After each build, every link on the page is followed.* A link that starts with `/` answers 200 from the
     server of item 4, and if it points into the features or backlog page, that page holds an element with the id
     after the `#`. A link that starts with `#` points to an id on the page itself, and there is at least one
     such link for each node. A link to an outside site is a full `https://` address and is not fetched. A link
     of any other form, an empty one or the word `None` included, is dead.

   Catches: a generator that drew no links (c); one that dropped the words along with the link (a). Before:
   red on (a): with only the backlog page built, the page holds four links each to `/goals` and `/goal-tree`
   [F13]. Not claimed: that the ids exist on the goals and goal-tree pages, which are stand-ins until wave 4.
6. **The tree checker runs with no goal tree.** The world holds neither `docs/goal-threads.md` nor
   `docs/goal-tree-answers.json`.
   - (a) `python3 scripts/check-features.py` exits 0 and prints one line that begins `feature map: ` with the
     template tree's node count and ends by saying no goal tree is kept.
   - (b) With one more node added to the tree, it exits 0 and the count is one higher.

   Catches: a checker that passes without reading the tree. Before: red, exit 2 [F19].
7. **Cut L loosened nothing else.** Nine runs of `check-features.py`, each in a fresh copy of the world plus:
   - (a) one backlog area claimed by two nodes: exit 1, `FAILED — 1 feature-map problem(s):`, naming the area;
   - (b) a backlog row whose area no node claims: exit 1, same heading, naming the area;
   - (c) `docs/goal-threads.md` only: exit 2, `CANNOT RUN`, naming `docs/goal-tree-answers.json`;
   - (d) `docs/goal-tree-answers.json` only: exit 2, `CANNOT RUN`, naming `docs/goal-threads.md`;
   - (e) both files, the answers file not valid JSON: exit 2, `CANNOT RUN`, naming the answers file;
   - (f) neither file, and a node carrying a `done:` line: exit 2, `CANNOT RUN`, naming `docs/goal-threads.md`;
   - (g) both files, well formed: exit 0, and the summary line does not say that no goal tree is kept;
   - (h) both files, the threads file naming a node the tree lacks: exit 1, naming that node;
   - (i) both files, the answers file naming a node the tree lacks: exit 1, naming that node.

   Catches: a cut that turned every missing file into "no goal tree". Before: (a) and (b) are red, refused at
   exit 2 before the tree is read [F20] [F21]; (c) to (i) hold [F23] [F24] [F28] [F22] [F25] [F26] [F27].
8. **Each suite answers for itself.** In the world, each of `gen-features-page.py`, `check-features.py` and
   `check-anchors.py` is run with `--self-test`. The instrument holds two written things for each suite: how many
   cases it has, and the names of the cases that do not run in the world. Only a case whose point is one of this
   repository's real files may be on that list; the plan fixes both once cut N's first step shows what the suites
   reach.
   - (a) The names a suite prints as NOT RUN are exactly the names on its list.
   - (b) The cases that ran plus the cases NOT RUN are exactly its written number, and every case that ran passed.
   - (c) It exits 4 if its list is not empty and 0 if it is empty (wave-1 Q8-A), and prints no traceback.

   Catches: a suite that runs nothing and reports success. Before: red for all three, exit 1 [F31] [F32] [F33].
9. **Nothing on the page describes this repository.** Read on the page of item 5's first build.
   - (a) The page shows every node name and every open row's title of its own input.
   - (b) No slug of this repository's `docs/features.md` is on the page as a whole word. The page's own link
     words, `goals` and `goal-tree`, are left out of the search by name.
   - (c) No hook is installed in the world, so the paragraph of class `built` gives the build time and the command
     that rebuilds the page, and says nothing of a hook or of which section can lag. Installed means: the
     project's `.claude/settings.json` names the hook script, and that script exists.
   - (d) The page holds no sentence about a self-test.
   - (e) A second world, built from a tree and a backlog that share no node name, row title or area with the
     first, shows all of its own names and none of the first world's.

   Catches: an empty page (a); a page that carries this repository's words (b) to (d). Before: red on (c) and
   (d) [F14] [F15]; (b) holds, the one slug found being the link word `goal-tree` [F16]. **(a) and (e) are NOT
   RUN** as rows of §4: no template tree exists to build them from [F47].
10. **This repository is unchanged, except as named.** Here:
    - (a) The suites of the three components, and of the other files the cuts edit (`explainer-serve.py`,
      `regen-pages.py`, `brief-compose.py`, `page_markup.py`, `gen-backlog-page.py`), exit 0, and none has fewer
      cases than at the merge base. One exception: a case about the seed-page retry may move with the shared
      function (cut K), so `gen-backlog-page.py` and the function's new home are counted together.
    - (b) `check-features.py` and `check-anchors.py` exit 0.
    - (c) The instrument runs the merge-base copy of the generator and the new one over one fixed input: the same
      commit, documents and git history, a scratch `HOME`, the variable unset, no `--out`, and the backlog, goals
      and goal-tree pages present. The two pages are equal once these are set aside: in the bar, the date, the
      commit and the mark for uncommitted changes; in the paragraph of class `built`, the `Built` time and the
      count of PR subjects, the rest of that paragraph being compared; and the self-test sentence cut K removes.

    Catches: a cut that changed what this repository's own page says. Before: (b) holds [F7]; (a) holds for six
    of the eight suites [F6] [F48]. **NOT RUN:** the suites of `explainer-serve.py` and `regen-pages.py`, because
    this spec's runs were kept away from anything that starts a server or rebuilds the owner's pages; and (c),
    because there is no new generator to compare. The values (c) sets aside are the ones two builds of one
    generator differ in [F17]; the mark for uncommitted changes did not vary in that run.
11. **A build never takes a tray away.** In the world, the composer is made to fail by removing the seed page and
    every other page that has a tray.
    - (a) No page at the output: a page without the tray is written, a printed line beginning `⚠` says the tray
      is missing, exit 0.
    - (b) A page without the tray at the output: it is replaced, with the same printed line, exit 0.
    - (c) A page with the tray at the output: the file is byte for byte the same afterwards, exit 1, and the
      message says why.

    Catches: a build that reports success after replacing a page that had its tray with one that has none.
    Before: (c) holds [F37]; (a) and (b) are red, exit 1 with nothing written [F9] [F38].

## 3. Scope and hours

| Part | What | Argued hours |
|---|---|---|
| Set | the `explain-wave-3` subset; the wave-3 cases in the instrument, red where §2 says red | 2.0 |
| Cut J | the page root | 2.0 |
| Cut K | named refusal, the template, the first page, the ending of item 11, two sentences of page text | 3.5 |
| Cut L | no goal tree kept | 1.5 |
| Cut M | one rule for links to other pages | 2.5 |
| Cut N | own fixtures for three suites | 3.5 |
| Run | `--wave 3 --acceptance`, the tray round trip, the record, the calibration rows | 2.5 |
| | **Total, recommended** | **17.5** |
| | **Total, page only** (no cut L, no cut N; §8 Q6-B) | **12.5** |

All hours are **argued**, in the inventory's unit (agent-run hours, review to the round cap included). Nothing was
run to price them. Cuts J, K and M each touch files that earlier waves shipped (§5), which is why they cost more
than their first reading. Wave 2 argued 1.0 h for the page root of one generator and 2.0 h for its refusal,
template and first-page tray. Cut K was 3.0 h; the ending recommended in Q3 adds one condition, two suite cases
and one mutation (a deliberate fault a suite must catch), argued at 0.5 h.

For scale: the inventory argues 2.0 h next-project for the three components and 11.0 h public, and the steering
page 1.5 h; wave 2's plan argued 22.5 h against the steering page's 3.0 h. The owner's H4 answer says waves 3 to 7
are re-priced once waves 1 and 2 are measured. That pooled ratio comes from wave 2's Task 16; the plan applies it
to these hours when it lands (§6).

**Out of scope.** The hook that rebuilds the page (`hook-regen-features-page`, wave 6: it reaches 27 components
[F4]). The goals page and the goal tree (wave 4). Making the `check-anchors` audit configurable (Q1). The public
bar for any of the three (owner answers of 2026-11-23, 2026-12-18 and 2026-12-19: next project first). Changing
what the features page shows, with two named exceptions: links to pages that do not exist become plain text (cut
M), and two sentences that describe this repository change (cut K).

## 4. Facts

Every row was run on 2026-12-24 on commit `1a0e793c5` (its `scripts/` folder equal to `master` at `ab5a8ba71`),
with a scratch `HOME`, and its output is pasted as it came. `[…]` marks whole lines cut. Three placeholders
replace private paths: `<repo>` is the checkout, `<world>` the scratch world, `<scratch>` an empty scratch folder.

- **R** rows run in `<repo>` with `HOME` set to an empty scratch folder and `EXPLAINER_SERVE_ROOT` unset.
- **W** rows start a new world. **+** rows continue in the world of the row above, in the state that row left.
  World rows run with `HOME=<world>/home` (an empty folder) and `EXPLAINER_SERVE_ROOT=<world>/docs/explainers`
  (not created).
- The world is built by `python3 mkworld.py <repo> <world> tree.md`. Both files are below. The tree is a stand-in:
  the template of cut K does not exist [F47]. The generator counts its root, so it reports four nodes.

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
| F2 | R | a map with the subset added (wave 2's eleven and the three) closes | `python3 -c "import json; m = json.load(open('docs/marketplace/components.json')); s = m['subsets']; s['explain-wave-3'] = dict(s['explain-wave-2'], components=s['explain-wave-2']['components'] + ['gen-features-page', 'check-features', 'check-anchors']); json.dump(m, open('<scratch>/map.json', 'w'))"; python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json <scratch>/map.json --subset explain-wave-3` | […]<br>`explain-wave-3: 3 cwd-relative hand-off(s), 3 external read(s)`<br>`0 gaps`<br>exit 0 |
| F3 | R | each of the three reaches 10 or 11 components, and only the three lie outside wave 2 | `for c in gen-features-page check-features check-anchors; do python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json $c --subset explain-wave-2 \| grep -E '^outside\|components,'; done` | `outside: check-anchors`<br>`outside: check-features`<br>`outside: gen-features-page`<br>`gen-features-page: 11 components, 7.5 h next-project, 34 h public`<br>`outside: check-anchors`<br>`outside: check-features`<br>`check-features: 10 components, 6.5 h next-project, 29 h public`<br>`outside: check-anchors`<br>`outside: check-features`<br>`check-anchors: 10 components, 6.5 h next-project, 29 h public` |
| F4 | R | the hook that rebuilds the page reaches 27 components | `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json hook-regen-features-page --expect hook-regen-features-page \| tail -1` | `hook-regen-features-page: 27 components, 17.25 h next-project, 79.5 h public` |
| F5 | R | the instrument has no wave 3 | `python3 scripts/check-explain-waves.py --wave 3 --run` | `CANNOT RUN: no wave 3 (the waves are 1, 2)`<br>exit 2 |
| F6 | R | five suites pass in this repository | `for s in gen-features-page check-features check-anchors brief-compose page_markup; do python3 scripts/$s.py --self-test > /dev/null 2>&1; echo "$s exit $?"; done` | `gen-features-page exit 0`<br>`check-features exit 0`<br>`check-anchors exit 0`<br>`brief-compose exit 0`<br>`page_markup exit 0` |
| F7 | R | both checkers pass in this repository | `python3 scripts/check-features.py; echo "exit $?"; python3 scripts/check-anchors.py \| tail -1; echo "exit $?"` | `feature map: 45 nodes (30 built, 4 absent, 11 stateless); 33 backlog areas all claimed exactly once`<br>`exit 0`<br>`anchors: 89 headers name 18 nodes of docs/features.md; 6 ADR headers read; every spec/plan dated >= 2026-08-25 declares one; floor 22 held`<br>`exit 0` |
| F8 | R | the tray driver is in the tree; the library it needs is not installed in this worktree | `ls scripts/explain-tray-drive.mjs node_modules` | `ls: node_modules: No such file or directory`<br>`scripts/explain-tray-drive.mjs` |
| F9 | W | the first features build fails and writes nothing | `python3 scripts/gen-features-page.py; echo "exit $?"; ls docs/explainers home/explainers` | `FAILED — brief-compose did not write <world>/home/explainers/features.html:`<br>`brief-compose: no explainer directory at <world>/docs/explainers. For a project's first page, re-run with`<br>`  --source .agents/skills/explain-topic/seed-page.html`<br>`exit 1`<br>`ls: docs/explainers: No such file or directory`<br>`ls: home/explainers: No such file or directory` |
| F10 | + | the `--print-out` option exists on the backlog generator only | `python3 scripts/gen-backlog-page.py --print-out; echo "exit $?"; python3 scripts/gen-features-page.py --print-out; echo "exit $?"` | `<world>/docs/explainers/backlog-table.html`<br>`exit 0`<br>[…]<br>`gen-features-page.py: error: unrecognized arguments: --print-out`<br>`exit 2` |
| F11 | + | the backlog generator builds its first page, with the tray, in the page root | `python3 scripts/gen-backlog-page.py; echo "exit $?"; grep -c 'id="qbox"' docs/explainers/backlog-table.html` | `no docs/backlog-page.json — the page was built without its groups and dependencies (absent means empty)`<br>`wrote <world>/docs/explainers/backlog-table.html  (5 rows, 4 open, Ask tray lifted)`<br>[…]<br>`exit 0`<br>`1` |
| F12 | + | with a page to lift the tray from, the features build passes and writes under `HOME`, not the page root | `python3 scripts/gen-features-page.py; echo "exit $?"; ls docs/explainers home/explainers; grep -c 'id="qbox"' home/explainers/features.html` | `wrote <world>/home/explainers/features.html  (4 nodes, 3 built, 0 declared absences, 5 fragments)`<br>[…]<br>`exit 0`<br>`docs/explainers:`<br>`backlog-table.fragment.html`<br>`backlog-table.html`<br>`home/explainers:`<br>`features.fragment.html`<br>`features.html`<br>`1` |
| F13 | + | links to other pages are drawn though only the backlog page exists | `grep -oE 'href="/[a-z-]+' home/explainers/features.html \| sort \| uniq -c` | `   5 href="/backlog-table`<br>`   1 href="/features`<br>`   4 href="/goal-tree`<br>`   4 href="/goals` |
| F14 | + | what the page says about its own rebuilding | `sed -n '/<p class="built">/,/<\/p>/p' home/explainers/features.html` | `<p class="built"><strong>Built 2026-12-24T09:42.</strong> Five of this page's six sources are`<br>`    files, and the regen hook rebuilds it when one changes. The sixth is <code>git log</code>,`<br>`    which no file-watcher can see: merging a PR changes what <em>Recent changes</em> should say and`<br>`    fires no hook. That section — and only that one — can lag; this timestamp is how you tell.`<br>`    0 PR subjects were read at that moment.</p>` |
| F15 | + | the page's one sentence about a self-test | `grep 'self-test' home/explainers/features.html` | `    one. ⚠ The capitalisation here is load-bearing: the self-test asserts the lower-case marker on` |
| F16 | + | one slug of this repository's feature tree is on the page: `goal-tree`, the link word | `for s in $(grep -E '^slug: \|^#{3,} ' <repo>/docs/features.md \| sed -E 's/^(slug: \|#+ )//'); do n=$(grep -o -- "\b$s\b" home/explainers/features.html \| wc -l); [ $n -gt 0 ] && echo "$s $n"; done; true` | `goal-tree        8` |
| F17 | + | two builds, a minute and one commit apart, differ in three values only | `cp home/explainers/features.html one.html; sleep 61; git -c user.name=w -c user.email=w@example.invalid commit -q --allow-empty -m 'second (#7)'; python3 scripts/gen-features-page.py > /dev/null; diff one.html home/explainers/features.html \| grep -oE '^[<>-]\|^[0-9]+c[0-9]+\|generated <time>[^<]*\|Built [^<]*\|[0-9]+ PR subjects.*'` | `239c239`<br>`<`<br>`generated <time>2026-12-24 09:42 · fe1f080 · uncommitted changes`<br>`-`<br>`>`<br>`generated <time>2026-12-24 09:43 · bb02f3f · uncommitted changes`<br>`259c259`<br>`<`<br>`Built 2026-12-24T09:42.`<br>`-`<br>`>`<br>`Built 2026-12-24T09:43.`<br>`263c263`<br>`<`<br>`0 PR subjects were read at that moment.</p>`<br>`-`<br>`>`<br>`1 PR subjects were read at that moment.</p>` |
| F18 | W | a missing feature tree is refused; the message names no template | `rm docs/features.md; python3 scripts/gen-features-page.py; echo "exit $?"; ls docs/explainers home/explainers` | `CANNOT RUN — <world>/docs/features.md is missing. Treat this as NOT RUN.`<br>`exit 2`<br>`ls: docs/explainers: No such file or directory`<br>`ls: home/explainers: No such file or directory` |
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
| F34 | W | backlog generator, no page, the seed page removed: a page without the tray, exit 0 | `rm .agents/skills/explain-topic/seed-page.html; python3 scripts/gen-backlog-page.py; echo "exit $?"; grep -c 'id="qbox"' docs/explainers/backlog-table.html` | […]<br>`wrote <world>/docs/explainers/backlog-table.html  (5 rows, 4 open)`<br>`⚠  WITHOUT the Ask tray — brief-compose.py could not lift one:`<br>[…]<br>`exit 0`<br>`0` |
| F35 | + | backlog generator, a page without the tray exists, the composer fails: replaced, exit 0 | `echo '<p>old page, no tray</p>' > docs/explainers/backlog-table.html; python3 scripts/gen-backlog-page.py; echo "exit $?"; grep -c 'old page' docs/explainers/backlog-table.html` | […]<br>`wrote <world>/docs/explainers/backlog-table.html  (5 rows, 4 open)`<br>`⚠  WITHOUT the Ask tray — brief-compose.py could not lift one:`<br>[…]<br>`exit 0`<br>`0` |
| F36 | W | backlog generator, a page with the tray exists, the composer fails: replaced by one without, exit 0 | `python3 scripts/gen-backlog-page.py > /dev/null; grep -c 'id="qbox"' docs/explainers/backlog-table.html; rm .agents/skills/explain-topic/seed-page.html; python3 scripts/gen-backlog-page.py; echo "exit $?"; grep -c 'id="qbox"' docs/explainers/backlog-table.html` | `1`<br>[…]<br>`wrote <world>/docs/explainers/backlog-table.html  (5 rows, 4 open)`<br>`⚠  WITHOUT the Ask tray — brief-compose.py could not lift one:`<br>[…]<br>`exit 0`<br>`0` |
| F37 | W | features generator, a page with the tray exists, the composer fails: the page is kept, exit 1 | `python3 scripts/gen-backlog-page.py > /dev/null; python3 scripts/gen-features-page.py > /dev/null; cksum < home/explainers/features.html; rm docs/explainers/backlog-table.html; python3 scripts/gen-features-page.py; echo "exit $?"; cksum < home/explainers/features.html; grep -c 'id="qbox"' home/explainers/features.html` | `1096994377 37289`<br>`FAILED — brief-compose did not write <world>/home/explainers/features.html:`<br>[…]<br>`exit 1`<br>`1096994377 37289`<br>`1` |
| F38 | + | features generator, a page without the tray exists, the composer fails: the page is kept, exit 1 | `echo '<p>old page, no tray</p>' > home/explainers/features.html; python3 scripts/gen-features-page.py; echo "exit $?"; cat home/explainers/features.html` | `FAILED — brief-compose did not write <world>/home/explainers/features.html:`<br>[…]<br>`exit 1`<br>`<p>old page, no tray</p>` |
| F39 | R | the rebuild script marks a page as failed for exit 1 and removes the mark for exit 0 | `mkdir -p <scratch>/pages; EXPLAINER_SERVE_ROOT=<scratch>/pages python3 -c "import importlib.util as u, pathlib, sys; s = u.spec_from_file_location('rp', 'scripts/regen-pages.py'); m = u.module_from_spec(s); sys.modules['rp'] = m; s.loader.exec_module(m); d = pathlib.Path('<scratch>/pages'); [print(rc, m.mark_pages([{'page': 'features', 'rc': rc, 'tail': 'FAILED'}], d), sorted(p.name for p in d.iterdir())) for rc in (1, 0)]"` | `1 ['⚠  FAILED banner raised on: features (it stays until the page rebuilds)'] ['features.html.regen-failed']`<br>`0 [] []` |
| F40 | R | files that hold the server's list of pages written under the page root | `grep -rl --exclude='*.pyc' 'SERVED_ROOT_PAGES' scripts .claude/hooks .github/workflows \| sort` | `scripts/explainer-serve.py`<br>`scripts/mutations/expected_mutations.py`<br>`scripts/mutations/explainer-serve.json`<br>`scripts/mutations/regen-pages.json`<br>`scripts/regen-pages.py` |
| F41 | R | files that hold the seed-page retry | `grep -rlE --exclude='*.pyc' '_seed_names\|seed-page\.html' scripts .claude/hooks .github/workflows \| sort` | `scripts/brief-compose.py`<br>`scripts/check-explain-waves.py`<br>`scripts/check-reference-namespace.py`<br>`scripts/gen-backlog-page.py`<br>`scripts/gen-status-ask-page.py`<br>`scripts/mutations/expected_mutations.py`<br>`scripts/mutations/gen-backlog-page.json`<br>`scripts/sweep-growth.jsonl` |
| F42 | R | files that name either goal-tree file | `grep -rlE --exclude='*.pyc' 'goal-threads\.md\|goal-tree-answers\.json' scripts .claude/hooks .github/workflows \| sort` | `.claude/hooks/regen-pages.sh`<br>`scripts/batch-ci.py`<br>`scripts/check-features.py`<br>`scripts/gen-goals-page.py`<br>`scripts/goal-tree.py`<br>`scripts/mutations/batch-ci.json`<br>`scripts/mutations/check-features.json`<br>`scripts/mutations/expected_mutations.py`<br>`scripts/mutations/regen-pages.json`<br>`scripts/regen-pages.py`<br>`scripts/session-state.py`<br>`scripts/sweep-growth.jsonl` |
| F43 | R | files that hold the link function | `grep -rl --exclude='*.pyc' 'key_link' scripts .claude/hooks .github/workflows \| sort` | `.github/workflows/ci.yml`<br>`scripts/brief-compose.py`<br>`scripts/check-fixture-variation.py`<br>`scripts/check-page-links.py`<br>`scripts/check-page-types.py`<br>`scripts/check-retired-references.py`<br>`scripts/gen-features-page.py`<br>`scripts/gen-goals-page.py`<br>`scripts/goal-tree.py`<br>`scripts/mutations/brief-compose.json`<br>`scripts/mutations/check-page-types.json`<br>`scripts/mutations/check-retired-references.json`<br>`scripts/mutations/expected_mutations.py`<br>`scripts/mutations/gen-features-page.json`<br>`scripts/mutations/gen-goals-page.json`<br>`scripts/mutations/goal-tree.json`<br>`scripts/mutations/page_markup.json`<br>`scripts/page_markup.py`<br>`scripts/sweep-growth.jsonl` |
| F44 | R | mutations that name a case of each of the three suites | `grep -c '"expect"' scripts/mutations/gen-features-page.json scripts/mutations/check-features.json scripts/mutations/check-anchors.json` | `scripts/mutations/gen-features-page.json:101`<br>`scripts/mutations/check-features.json:81`<br>`scripts/mutations/check-anchors.json:17` |
| F45 | R | CI has no step that names the wave-3 subset | `grep -c 'explain-wave-3' .github/workflows/ci.yml` | `0`<br>exit 1 |
| F46 | R | where three rules the cuts reuse are defined | `grep -nE '^def (served_root\|key_link\|_seed_names)' scripts/brief-compose.py scripts/page_markup.py scripts/gen-backlog-page.py \| cut -d'(' -f1` | `scripts/brief-compose.py:90:def served_root`<br>`scripts/page_markup.py:248:def key_link`<br>`scripts/gen-backlog-page.py:5547:def _seed_names` |
| F47 | R | the backlog template is in the tree; a feature-tree template is not | `ls scripts/backlog-template.md scripts/features-template.md` | `ls: scripts/features-template.md: No such file or directory`<br>`scripts/backlog-template.md`<br>exit 1 |
| F48 | R | the backlog generator's suite passes in this repository | `python3 scripts/gen-backlog-page.py --self-test \| tail -1` | `342/342 passed` |
| F49 | R | the features generator reaches eight of wave 2's eleven components; the wave-1 server is not one of them | `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json gen-features-page --subset explain-wave-2` | `outside: check-anchors`<br>`outside: check-features`<br>`outside: gen-features-page`<br>`missing: contract-explainer-delivery`<br>`missing: explainer-serve`<br>`missing: skill-explain-topic`<br>`gen-features-page: 11 components, 7.5 h next-project, 34 h public`<br>exit 1 |
| F50 | READ | the instrument accepts exit 0 or 4 from a suite in a staged world, and a 4 must name its NOT RUN cases | READ, not run: `scripts/check-explain-waves.py`, the docstring that names `fetch_every_suite` | — |

## 5. The cuts

Each cut says what a person in a new project observes afterwards, which items of §2 are red before it, the files
it touches, its hours and its bounds. The files are the lists a search gives, in §4; how each file uses the name
is for the plan (§9).

**J — page root.** A person who has set the variable finds the features page in the project's `docs/explainers`,
beside the backlog page, and nothing new under `HOME`. `--print-out` tells them where the page will go without
building it. The server's Refresh knows the page. Red before: item 2. Files: `gen-features-page.py`, and those
that hold the server's list of pages [F40]. Hours: 2.0. Bounds: with `--out` or `--fragment-only` the person
chooses the place and the page root is not asked; a project that never sets the variable gets `~/explainers`.

**K — first run.** A person with no feature tree is told which shipped file to copy, copies it, and the next
build gives a page with its Ask tray. Where the tray cannot be made, a first page comes without it and the run
says so; a page that has its tray is never replaced by one that has none. The page says how to rebuild it in
words true of the project it is in. Red before: items 2, 3, 9 and 11. Files: `gen-features-page.py`, a new
`scripts/features-template.md`, and those that hold the seed-page retry [F41]. Hours: 3.5. Bounds: the warning
about a missing tray is printed by the run, not shown on the page; the template is a second copy of the tree's
grammar (§7 risk 2).

**L — no goal tree.** A person who keeps no goal tree runs `check-features` and gets exit 0 with a line saying no
goal tree is kept. If they have one of the two files and not the other, they are refused and told which is
missing. Red before: item 6. Guard: item 7. Files: `check-features.py` of those that name either file [F42], and
one CI line for this repository (§7 risk 1). Hours: 1.5. Bounds: this is the one cut that changes an answer here,
since deleting both files in this repository would pass the checker; the other scripts that read the two files
are not in the subset and are not changed.

**M — links.** A person sees a link to another page only when that page's file is in the page root at build time.
Otherwise they see the same words as plain text, and the run names the pages it did not link to. Red before:
item 5. Files: `page_markup.py` and `gen-features-page.py` of those that hold the link function [F43]. Hours: 2.5.
Bounds: a page added or deleted later is picked up by the next build, not before; a build with `--out` or
`--fragment-only` does not ask for the page root and draws every link, so it can give a dead one; a link the
project's author wrote out in full in their own documents is drawn as written.

**N — own fixtures.** A person runs each of the three suites in their project and gets exit 0, or exit 4 with the
names of the cases that need this repository's real files. No case is deleted. Red before: item 8. Files: the
three scripts and their mutation lists [F44]. Hours: 3.5. Bounds: a case reported NOT RUN is not evidence about
the new project; here every case runs (item 10).

### One concern, one mechanism

| Concern | Mechanism | What does this before wave 3 |
|---|---|---|
| where a page is written | the one page-root rule | `brief-compose.py` [F46]; the backlog generator follows it [F11], the features generator does not [F12] |
| what a new project writes first | a shipped template named by the refusal | `scripts/backlog-template.md` for the backlog; nothing for the feature tree [F47] |
| the first page's tray | one retry with the seed page | `gen-backlog-page.py` [F46] [F11]; cut K shares it and adds no second |
| whether a build may replace a page | never a page with the tray by one without (Q3) | the features generator keeps the page [F37]; the backlog generator replaces it [F36] |
| whether a project keeps a goal tree | both files missing | nothing: a missing file is an error [F19] |
| whether a link is drawn | the link function, told what exists | `page_markup.py` [F46]; no caller tells it which pages exist [F13] |
| a suite's inputs in a fresh world | own fixtures, exit 4 naming NOT RUN cases | the wave-1 and wave-2 suites [F50] |
| is the wave met | `check-explain-waves.py --wave 3` | that script, which has waves 1 and 2 [F5]; no second instrument |

## 6. Staging, and the acceptance run

Slices, in order: the subset and red cases; J; K; L; M; N; the acceptance run; the record. J and K edit the same
part of the generator and go one after the other. L and N may be built beside them. M waits for J, since it asks
what is under the page root. The acceptance run is `check-explain-waves.py --wave 3 --acceptance --world <empty
dir>`, the wave-2 seam with one more page, recorded in `docs/marketplace/wave-3-acceptance.md` with the commit it
ran against.

**Order against wave 2.** Wave-2 spec §7 fails if the wave-3 plan is written while either wave-2 calibration row
is absent. Wave 2's Task 16 writes both. So: this spec may be approved now; the rows of §4 are run again on
`master` after Task 16, and a row that moves is corrected here first; then the plan is written. FAILS IF the
plan's first commit predates those rows, or §4 names a commit older than Task 16's merge.

**Calibration.** Wave 3 logs its runs in `docs/marketplace/spend-log.md` under wave 2's rules (wave-2 Q10-C, Q11-A).

## 7. Risks

1. **Cut L could hide two deleted files here.** If both goal-tree files vanished from this repository, the
   checker would pass. Answer: the CI line in cut L. It FAILS IF either file is missing from this repository.
2. **A template is a second copy of the grammar.** If the grammar changes, the template can rot. Answer: the
   instrument builds from the templates on every run (item 2).
3. **Cut M makes a missing page quiet.** A page built before another page exists shows plain text until the
   features page is built again. Answer: the run prints one line naming each page it did not link to (item 5 (b)).
   Transitional: wave 4 ships those pages and can tighten it.
4. **A first page can come without its tray, and only the run says so.** Under the recommended answer to Q3 this
   happens only where there was no tray to lose (item 11). Someone who opens such a page without having seen the
   run is not told. If the owner answers Q3 otherwise, this risk is rewritten with that answer.
5. **The price is argued.** Wave 2's plan was 7× its steering-page figure. §3 says what each figure leans on.
6. **Library-only `check-anchors` (Q1) means a new project gets no anchors audit.** That is the cut, stated, not
   an accident. The page loads the component all the same [F3].

## 8. Questions for the owner

Six questions. Each table has a row for each situation a person can be in and a column for each option.

### Q1 — What is `check-anchors` to a new project?

| Situation | A (recommended) — library only | B — the audit reads the project's own settings |
|---|---|---|
| a new project runs `python3 scripts/check-anchors.py` | Nothing is written. Exit 2 for want of a data file, and exit 1 once that file is there, on a floor of 22 documents [F29] [F30]. Not claimed to work. | Floor, cut-off date and folders come from `docs/backlog-page.json`; a project that sets none has no floor. Nothing is written. Exit 0 where the project's document headers are sound. |
| a new project builds the features page | The file is on disk because the page and `check-features` load it [F3]. The build's exit code and the page are as in item 2. | The same files, the same exit code, the same page. |
| this repository | Exit 0, no change [F7]. | Exit 0; the three values move from the script into the data file. |

Recommended: **A**. Cost 0 h; B is about 3 h argued and brings a second structural question (does a new project
want a floor at all). Transitional: revisit when a second project wants to audit its own document headers. A is
the shape `check-docs` has in wave 2 (wave-2 Q7-A). Moving the component out of the wave is not an option:
`check-features` loads it [F3].

### Q2 — What does `check-features` do with no goal tree?

| Situation | A (recommended) — both files missing means no goal tree is kept | B — ship two empty files, named by the refusal | C — `check-features` ships as a library only |
|---|---|---|---|
| a new project with neither goal-tree file runs the checker | Nothing is written. Exit 0; the summary line says no goal tree is kept. | Exit 2 as before the wave [F19], the message naming the two shipped files. After the person copies both, two more files are on disk and the checker exits 0. | Exit 2 as before the wave [F19]; the run is not claimed. |
| a new project with exactly one of the two files | Exit 2, naming the missing file [F23] [F24]. | The same. | The same; not claimed. |
| a new project that keeps both files | Exit 0 [F25]. | Exit 0 [F25]. | Exit 0 [F25]; not claimed. |
| this repository, if both files were deleted | The checker alone would exit 0; the CI line of cut L fails. | Exit 2. | Exit 2. |
| the reader of the features page | No difference. | No difference. | No difference; the page reports tree problems itself. |

Recommended: **A** (cut L). Cost 1.5 h, in §3. B is about 1 h in place of that 1.5 h, and a new project then
carries two files for a feature it does not have and must create four files before its first green check. C is
1.5 h less, total 16.0 h; items 6 and 7 go, and the new project has no check to put in its CI. Structural: A
changes what this repository's own check answers when both files are gone.

### Q3 — What does a build do when the Ask tray cannot be made?

The composer is the step that lifts the Ask tray from another page, or from the shipped seed page, into the page
being built. The first column is the features generator on the commit of §4.

| Situation | Before wave 3 | A — write the page without the tray | A′ — exit 1 whenever the tray cannot be made | A″ (recommended) — never take a tray away |
|---|---|---|---|---|
| no feature tree | No page. Exit 2; the message names nothing to copy [F18]. | No page. Exit 2; the message names the shipped template and the copy command. | No page. Exit 2; the same message as A. | No page. Exit 2; the same message as A. |
| no page yet; the seed page gives a tray | No page. Exit 1 [F9]. | A page with the tray. Exit 0. | A page with the tray. Exit 0. | A page with the tray. Exit 0. |
| no page yet; the composer fails even so | No page. Exit 1 [F9]. | A page without the tray. Exit 0, and a printed warning. The reader sees a page with no Ask button and no word about it. | No page. Exit 1 and the reason. | A page without the tray. Exit 0, and a printed warning. The reader sees a page with no Ask button and no word about it. |
| a page **with** the tray exists; the composer fails | The old page is kept. Exit 1 [F37]. | The page is replaced by one without the tray. Exit 0, and a printed warning. The reader loses the Ask button. | The old page is kept. Exit 1. The reader keeps the Ask button on an older page. | The old page is kept. Exit 1. The reader keeps the Ask button on an older page. |
| a page **without** the tray exists; the composer fails | The old page is kept. Exit 1 [F38]. | The page is replaced, without a tray as before. Exit 0, and a printed warning. | The old page is kept. Exit 1. The reader has an old page and never a newer one. | The page is replaced, without a tray as before. Exit 0, and a printed warning. |
| this repository, where the page exists with its tray and is rebuilt on every edit | A failed compose keeps the page [F37]. | A failed compose costs the page its tray and reports success. | No change. | No change. |

Recommended: **A″**. A build never replaces a page that has the Ask tray with one that does not. Cost: 3.5 h for
cut K, in §3; A and A′ are 3.0 h. Structural: it fixes what a rebuild may do to a page a reader is using. The
template step alone is transitional: an installer could copy the template later.

- Where exit 1 is given, the reader of the page is told by a failure banner only if the build ran through
  `regen-pages.py`, which marks the page for any exit but 0 and removes the mark at exit 0 [F39]. A person who
  runs the command by hand sees exit 1 and the message, and no banner. Under A the exit is 0, so a mark left by
  an earlier failure is removed [F39].
- The backlog generator does what column A describes [F34] [F35] [F36]. Whether it should follow A″ is not wave
  3's to change. It is to be filed as its own question when this spec is approved.
- The refusal and template for the backlog page (wave-2 Q3-A) and the tray on its first page (wave-2 Q4-A) were
  answered for that page, so they are asked again here.
- Set aside: building an empty page when there is no tree. About 1 h less; a page with no nodes teaches nothing,
  and a missing tree could no longer be told from a misplaced one.

### Q4 — Links to pages that do not exist

Every option exits 0 and writes the same files; they differ in what the reader of the page can click.

| Situation | Before wave 3 | A (recommended) — a link only when its page exists | B — leave the links until wave 4 | C — remove the goals and goal-tree links |
|---|---|---|---|---|
| the backlog page is not built yet | With no other page in the page root there is no features page at all: exit 1 [F9]. | Each backlog row shows its text, not a link. The run names the page it did not link to. | Each backlog row links to a page that is not there. | Each backlog row links to a page that is not there. |
| the goals and goal-tree pages are absent (every project until wave 4) | Two links under each node lead nowhere [F13]. | The two words show as plain text. The run names both pages. | Two links under each node lead nowhere, for as long as wave 4 takes. | Neither word is on the page. |
| all three pages are present | The links of [F13] are drawn; following them was not run. | Every link leads to its page. | Every link leads to its page. | The backlog links lead to their page; the other two are gone until wave 4 puts them back. |

Recommended: **A** (cut M). Cost 2.5 h, in §3. B is 0 h, total 15.0 h, and item 5 cannot be met. C is about 1 h.
Transitional for the goals and goal-tree pages, which wave 4 ships; lasting for the backlog page, which a project
may simply not have built yet.

### Q5 — Do two earlier answers carry to these three components?

Both were answered for named wave-1 files, so they are asked, not assumed.

| Situation | A (recommended) — both carry | B — neither carries |
|---|---|---|
| a new project runs one of the three suites | Exit 0, or exit 4 naming the cases NOT RUN. Nothing is written outside the suite's own scratch folder. | Exit 1 [F31] [F32] [F33]; the suites are not claimed outside this repository. |
| what a new project has on disk | Fourteen components: wave 2's eleven and the three. The page's links to the backlog page have a page to lead to. | Eleven: the three and the eight of wave 2 they reach [F49]. The wave-1 server is not among them, so the page is built and cannot be served or asked a question. |
| the reader of the page | The page of item 2, with its tray. | A file to open by hand, with no working tray. |

Recommended: **A** for both. Suites build their own fixtures (wave-1 Q7-A): a suite that reads the installer's
files tests those files, not the tool; this is cut N, 3.5 h. The subset is cumulative (wave-2 Q5); B would also
be a second way to state a wave. Structural.

Decided earlier and not scoped to a wave, so cited and not asked: the page root is per project (wave-1 Q4-A);
exit 4 names what did not run (wave-1 Q8-A); one instrument, by wave (wave-2 Q8-A); the data file is
`docs/backlog-page.json`, missing meaning empty for a generator (wave-2 Q2-A); timing and the pooled ratio
(wave-2 Q10-C, Q11-A); the bar is the owner's next project (H4, re-affirmed 2026-12-18 and 2026-12-19).

### Q6 — How much of the wave ships?

| Situation | A (recommended) — all five cuts, 17.5 h | B — the page only, 12.5 h |
|---|---|---|
| a new project builds the page | The page of item 2, in its page root, with its tray and no dead link. | The same page. |
| a new project runs `check-features` in its CI | Exit 0, or a named problem in its tree. | Exit 2 for want of the goal-tree files [F19]; not claimed. |
| a new project runs the three suites | Exit 0, or exit 4 naming the cases NOT RUN. | Exit 1 [F31] [F32] [F33]; not claimed. |

Recommended: **A**. B is Set, J, K, M and Run; cuts L and N go, with items 6, 7 and 8, and the goal as written
is met. The 5.0 h is deferred, not saved, if a later wave or a second project wants the check. Structural.

## 9. Carried to the plan

Pointers to review findings. The reviewers of this spec do not review these; the plan confirms each by building.

- r2 CX-1 — callers of the link function.
- r2 CX-6 — readers of the server's list.
- r3 CL-3 — when the retry fires; the generator must load the composer.
- r3 CL-4 — the wave-1 check that runs the suite without the hook file.
- r3 CL-7 — cut L's manifest.
- The reader lists of rounds 1 to 3, for cuts J, K, L and M.
- How the wave-1 server's Refresh reaches the failure mark for a build that exits 1: not run here; [F39] calls
  the marking step alone.

The findings are in `docs/reviews/claude/`, `docs/reviews/codex/` and `docs/reviews/coordinator/`, files
`spec-explain-wave-3-r<N>-*`; the form of this document is ordered by
`docs/reviews/architecture-review-2026-12-24-wave-3-spec.md`.
