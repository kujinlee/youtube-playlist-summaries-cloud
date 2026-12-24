# Explain-plugin wave 3 — the features page, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** 🟡 DRAFT — written 2026-12-24 for the owner to approve. Nothing is implemented. Every open decision is
a question in §8, each with a recommended answer, its cost, and whether it is structural or transitional.

**What the figures rest on.** They were measured at commit `f828b3cd5`, which holds wave 2 built up to its Task 15.
That task is not merged: it is the branch `explain-w2-t15`, PR #795, and the tray driver this spec relies on
(`scripts/explain-tray-drive.mjs`) exists only there. Every measurement in §9 is run again on `master` after wave
2's Task 16 and before the plan is written; a figure that moves is corrected here first. The plan for this wave
may not be written while either of wave 2's two calibration rows is absent (wave-2 spec §7; §6 here).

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

**The components are already reachable; the work is in five cuts.** The three components reach nothing that waves
1 and 2 have not already shipped, and declaring the wave-3 subset is one line. Each cut is a place where one of
the three still assumes it is running in this repository:

| # | Today, in a new project | After wave 3 |
|---|---|---|
| J | the page is written to `~/explainers` even when the project has set its page root | it follows the one page-root rule the backlog page uses |
| K | the first build fails twice: with no feature tree nothing says what to write, and with one, a project that has no page yet gets exit 1 and no page | the refusal names a shipped template to copy, and the first page is built with its Ask tray |
| L | `check-features` refuses unless two goal-tree files exist (the goal tree is wave 4) | a project with neither file keeps no goal tree, and the checks that read them say so |
| M | the page links to other pages whether or not they exist | a link to another page is drawn only when that page exists |
| N | the suites of all three read this repository's own files and crash or fail without them | each suite builds its own fixtures; a case that needs a real file says NOT RUN by name |

**What is cut from the wave.** `check-anchors` ships as a library only (§8 Q1). Claimed: it loads, and its suite
passes. Not claimed: its plain run in another project, which is hard-wired to this repository (a floor of 22
documents, a cut-off date, two fixed directories). The hook that rebuilds the page on every edit stays in wave 6.

**There is a smaller wave.** The goal speaks only of the page. Leaving out cuts L and N ships the page and makes
all three components libraries: 12.0 h against 17.0 h (§3, §8 Q6).

## 1. Why this is a spec and not a plan

The steering page prices wave 3 at 1.5 hours for two components and treats it as packaging. Measuring found seven
things a new project would hit (§4). Three are decisions and not mechanical work: what `check-anchors` is to a
stranger (Q1), what `check-features` does when a project has no goal tree (Q2), and how much of the wave to ship
(Q6). Those belong to the owner.

## 2. Goal, and what "done" means

**Goal.** In a repository that has only the wave-3 subset installed, a person sets `EXPLAINER_SERVE_ROOT` to the
project's `docs/explainers`, writes a feature tree from the shipped template, runs one command, and gets the
features page with a working Ask tray, served by the wave-1 server. No sentence on the page describes this
repository, and no link on it is dead.

**Done** is the ten observations below. Each is a named case of the wave instrument
(`scripts/check-explain-waves.py --wave 3`, wave-2 Q8-A) run on the merged tree, and each states the exit code and
text it requires. "The world" is a folder the instrument stages: an empty git repository holding only the files the
map lists for the `explain-wave-3` subset, its own `HOME`, `EXPLAINER_SERVE_ROOT` set to its `docs/explainers`,
`docs/backlog.md` copied from `scripts/backlog-template.md` and `docs/features.md` copied from
`scripts/features-template.md`, neither edited.

1. **The subset is closed, and it is what the world is built from.** `check-shipping-sets.py --closure
   docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-3` exits 0 and prints
   `0 gaps`. The subset is wave 2's eleven components plus `gen-features-page`, `check-features` and
   `check-anchors`. FAILS IF the exit code is not 0, a `gap:` or `REFUSED:` line is printed, the subset does not
   hold exactly those fourteen, or the CI step that runs the command is absent. Because the world of items 2 to 9
   is staged from the subset's own file list, a subset that leaves a needed file out turns those items red.
   *Present state: the subset is not declared; a simulated one closes (§4 finding 1).*
2. **The first page builds, in the project's page root.** In the world, with the page root empty,
   `python3 scripts/gen-features-page.py` exits 0, prints a line beginning `wrote <world>/docs/explainers/features.html`,
   that file exists, it holds one node heading for each node of the template tree and no other, and nothing exists
   under `<HOME>/explainers`. FAILS IF any of those is false. A generator that built nothing, or built an empty
   page, fails on the node headings. *Present state: red — exit 1 and no page: `FAILED — brief-compose did not write
   <HOME>/explainers/features.html` (§4 finding 3).*
3. **No feature tree is a named refusal that leads to a page.** In the world with `docs/features.md` removed,
   the generator exits 2, writes no page, and prints `CANNOT RUN — <world>/docs/features.md is missing.` followed
   by one copy command naming `scripts/features-template.md`. The instrument then runs that printed command as it
   stands and builds again: exit 0, and a page that meets item 2. FAILS IF the first exit code is not 2, that run
   leaves any file in the page root, the `CANNOT RUN` sentence is absent or differs, the message holds no copy
   command or more than one, the named file is not in the subset, or the build after the copy fails item 2.
   *Present state: red — exit 2, and the message names no template.*
4. **The tray works on that first page.** The page of item 2 is fetched from the wave-1 server started in the
   world and loaded by the wave-2 tray driver (`scripts/explain-tray-drive.mjs`). The driver runs the page's own
   script in jsdom, a library that stands in for a browser; it is not a real browser, which is wave 2's bound and
   stays. It types a marker made fresh for the run into `#qbox`, clicks `#sendbtn`, and waits for `#sentnote` to
   read `✓ Sent`; the marker is then in the world's `questions.md`, once, in an entry whose heading names the
   features page. FAILS IF the note does not appear, the marker is not in that file exactly once, its entry names
   another page, or the driver did not start (that is CANNOT RUN, exit 2, never a pass). *Present
   state: red — there is no first page (item 2). On a second page the tray markup is present; the round trip was
   not driven.*
5. **No link is dead, and links appear when their pages do.** Two builds in the world.

   - *First, with only the features page in the page root.* The page holds no link to `/backlog-table`, `/goals`
     or `/goal-tree`. Each node heading still shows the words `goals` and `goal-tree`, and each backlog row still
     shows its text, all as plain text. No row is marked "no such backlog row". The run prints a line naming the
     three pages it did not link to.
   - *Second, after the backlog page is built and stand-in files `goals.html` and `goal-tree.html` are placed in
     the page root.* Every node heading holds one link to `/goals` and one to `/goal-tree`, each ending in that
     node's own id. Every backlog row shown links to that row on the backlog page. The line about pages not linked
     is not printed.
   - *After each build, every link on the page is followed.* A link that starts with `/` answers 200 from the
     server of item 4, and if it points into the features or backlog page, that page holds an element with the id
     after the `#`. A link that starts with `#` points to an id on the page itself, and there is at least one such
     link for each node (the index). A link to an outside site must be a full `https://` address; it is not
     fetched. A link of any other form, an empty one or the word `None` included, is dead.

   FAILS IF any of those statements is false in either build. A generator that drew no links fails the second
   build; one that dropped the words along with the link fails the first. *Present state: red — the links are
   drawn whichever pages exist (§4 finding 5).* Not claimed: that the ids exist on the goals and goal-tree pages,
   which are stand-ins here until wave 4.
6. **The tree checker runs with no goal tree.** In the world, which holds neither `docs/goal-threads.md` nor
   `docs/goal-tree-answers.json`, `python3 scripts/check-features.py` exits 0 and prints one line that begins
   `feature map: ` with the template tree's node count and ends by saying no goal tree is kept. With one more node
   added to the tree, it exits 0 again and the count is one higher. FAILS IF either exit code is not 0, either
   count is not the tree's, or either run does not print that one line with that ending. *Present state: red — exit
   2: `CANNOT RUN — <world>/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9 cannot be
   checked.` (§4 finding 4).*
7. **Cut L loosened nothing else.** Nine runs of `check-features.py`, each in a fresh copy of the world:

   | The world, plus | Required |
   |---|---|
   | one backlog area claimed by two nodes | exit 1, `FAILED — 1 feature-map problem(s):`, naming the area |
   | a backlog row whose area no node claims | exit 1, same heading, naming the area |
   | `docs/goal-threads.md` only | exit 2, `CANNOT RUN`, naming `docs/goal-tree-answers.json` |
   | `docs/goal-tree-answers.json` only | exit 2, `CANNOT RUN`, naming `docs/goal-threads.md` |
   | both files, the answers file not valid JSON | exit 2, `CANNOT RUN`, naming the answers file |
   | neither file, and a node carrying a `done:` line | exit 2, `CANNOT RUN`, naming `docs/goal-threads.md` |
   | both files, well formed | exit 0, and the summary line does not say that no goal tree is kept |
   | both files, the threads file naming a node the tree lacks | exit 1, naming that node |
   | both files, the answers file naming a node the tree lacks | exit 1, naming that node |

   FAILS IF any run differs from its row in exit code or in text.
8. **Each suite answers for itself.** In the world, each of `gen-features-page.py`, `check-features.py` and
   `check-anchors.py` is run with `--self-test`. The instrument holds two written things for each suite: how many
   cases it has, and the names of the cases that do not run in the world. Only a case whose point is one of this
   repository's real files may be on that list. The plan fixes both, once cut N's first step shows what the suites
   reach after they stop crashing; the cases known today are in §4 finding 6. Required of each suite:

   - the names it prints as NOT RUN are exactly the names on its list, no more and no fewer;
   - the cases that ran plus the cases NOT RUN are exactly its written number, and every case that ran passed;
   - it exits 4 if its list is not empty, and 0 if its list is empty (wave-1 Q8-A).

   FAILS IF any of the three is false for any suite, or a traceback is printed. A suite that runs nothing fails on
   the first two. *Present state: red for all three (§4 finding 6).*
9. **Nothing on the page describes this repository.** Two pages are built in the world, from two feature trees and
   two backlogs that share no node name, row title or area. Each page shows every node name and every open
   row's title from its own input, and none of the other's. Neither holds any slug of this repository's `docs/features.md`. No hook is
   installed in the world, so each page holds the command that rebuilds it, and neither holds the sentence saying
   a hook does so or the sentence about a self-test (cut K). FAILS IF any of those is false; an empty page fails
   on its own names. *Present state: red — both sentences are on the page (§4 finding 3).*
10. **This repository is unchanged, except as named.** Here, three things hold.

    - The suites of the three components, and of the files the cuts edit that are already shipped or in use
      (`explainer-serve.py`, `regen-pages.py`, `brief-compose.py`, `page_markup.py`, `gen-backlog-page.py`), exit
      0, and none has fewer cases than at the merge base. One exception: a case about the seed-page retry may move
      with the shared function (cut K), so `gen-backlog-page.py` and the function's new home are counted together.
    - `check-features.py` and `check-anchors.py` exit 0.
    - The instrument runs the merge-base copy of the generator and the new one over one fixed input: the same
      commit, documents and git history, a scratch `HOME`, the variable unset, no `--out`, and the backlog, goals
      and goal-tree pages present. The two pages are equal once two things are set aside: the whole provenance
      line (date, commit, the mark for uncommitted changes, the count of PR subjects read), and the self-test
      sentence cut K removes.

    FAILS IF a suite or a plain run exits other than 0, a count falls, either copy writes no page, or any other
    text differs. *Present state: green for the three components' suites and plain runs (§4 finding 2). The other
    five suites were not run for this spec, and the two-generator comparison does not exist yet.*

## 3. Scope

| Part | What | Argued hours |
|---|---|---|
| Set | the `explain-wave-3` subset; the wave-3 cases in the instrument, red where §2 says red | 2.0 |
| Cut J | the page root: the generator, the server's list, the page-location case | 2.0 |
| Cut K | named refusal, `scripts/features-template.md`, the first page through one shared retry, two sentences of page text | 3.0 |
| Cut L | no goal tree kept | 1.5 |
| Cut M | one rule for links to other pages: the link function, and the places in the features generator that use it | 2.5 |
| Cut N | own fixtures for three suites | 3.5 |
| Run | `--wave 3 --acceptance`, the tray round trip, the record, the calibration rows | 2.5 |
| | **Total, recommended** | **17.0** |
| | **Total, page only** (no cut L, no cut N; §8 Q6-B) | **12.0** |

Cuts J, K and M cost more than their first reading because each touches a file other waves already shipped; §5
lists the readers. Cut M includes 0.5 h for two places in the generator that lose or break a refused link today,
with their cases. Wave 2 argued 1.0 h for the page root of one generator and 2.0 h for its refusal, template and
first-page tray.

All hours are **argued**, in the inventory's unit (agent-run hours, review to the round cap included). Nothing was
run to price them. For scale: the inventory argues 2.0 h next-project for the three components
(`gen-features-page` 1.0, `check-features` 0.5, `check-anchors` 0.5) and 11.0 h public; the steering page argues
1.5 h. Both omit the work §4 found, as they did for wave 2, whose plan argued 22.5 h against the steering page's
3.0 h. The owner's H4 answer says waves 3–7 are re-priced once waves 1 and 2 are measured; that ratio does not
exist until wave 2's Task 16, so the plan, not this spec, applies it (§6).

**Out of scope.** The hook that rebuilds the page (`hook-regen-features-page`, wave 6: it reaches 27 components).
The goals page and the goal tree (wave 4). Making the `check-anchors` audit configurable (Q1). The public bar for
any of the three (owner answers of 2026-11-23, 2026-12-18 and 2026-12-19: next project first). Changing what the
features page shows, with two named exceptions: links to pages that do not exist become plain text (cut M), and
two sentences that describe this repository change (cut K).

## 4. What measuring found

All in a scratch world: the files of the fourteen components in an empty git repository, with its own `HOME` and
page root, a three-node feature tree and the template backlog. Commands are in §9.

1. **The wave adds exactly three components.** Each of the three reaches 10 or 11 components; set against the
   wave-2 subset, the only ones outside it are the three themselves. `check-features` and `check-anchors` load
   each other, so the three cannot be split without a code cut. A simulated subset closes with `0 gaps`.
2. **Here, all is green.** Suites: `gen-features-page` 80 of 80, `check-features` 132 of 132, `check-anchors`
   38 of 38. Plain runs of both checkers exit 0.
3. **The first page is not built, and a later one lands in the wrong place.** With the page root empty the
   generator exits 1 and writes nothing: the composer refuses a page when no page in the root has an Ask tray to
   lift, and names the remedy (`--source .agents/skills/explain-topic/seed-page.html`). The backlog generator
   reads that remedy and retries once (`gen-backlog-page.py`, `_seed_names` and `_compose`); the features
   generator calls the composer once and stops. Run after the backlog page exists, it exits 0 with the tray, but
   writes `<HOME>/explainers/features.html`: its location is a constant (`gen-features-page.py`, `DEFAULT_OUT`)
   and `EXPLAINER_SERVE_ROOT` is not read. The backlog generator, in the same world, writes under the page root.
   The page also carries two sentences about this repository: that "the regen hook rebuilds it", where no hook is
   installed, and a footer note on what "the self-test asserts".
4. **`check-features` needs two goal-tree files.** With the tree and backlog present it exits 2 because
   `docs/goal-threads.md` cannot be read. Given that file alone, it exits 2 because `docs/goal-tree-answers.json`
   is missing. Given the answers file alone, it exits 2 for the threads file again. Given both, it exits 0. Both
   files belong to the goal tree, which is wave 4.
5. **Links are drawn whether or not their page exists.** Each node heading links to `/goals` and `/goal-tree`
   (`gen-features-page.py`, `xview_html`): two per node, six on the three-node tree, and neither page exists.
   Each backlog row shown links to `/backlog-table`: four on that page. Those four resolved only because the
   backlog page had been built first; nothing in the features generator looks.
6. **No suite survives a fresh world.** With the template backlog and the three-node tree in place:
   `gen-features-page --self-test` exits 1 with a traceback after 45 passing cases. Three cases that read "the
   REAL tree" fail, and the suite then dies looking up ADR-0010 by number (`:1908`). `check-features --self-test`
   exits 1, dying on its first lookup of backlog row 381 (`:925`) before any case reports. `check-anchors
   --self-test` exits 1 with 37 of 38: the case "G3 reads the shipped data file at docs/backlog-page.json" has
   no such file. What lies behind the two crashes has not been seen.
7. **`check-anchors` cannot pass as a command in a new project.** Its plain run exits 2 without
   `docs/backlog-page.json`, then exits 1 for want of `docs/superpowers/specs` and `…/plans`, then exits 1
   because "only 0 documents carry a valid anchor header, below the floor of 22". The floor, the cut-off date
   `2026-08-25` and the two directories are constants of this repository (`scripts/check-anchors.py`, `FLOOR`,
   `CUTOFF`, `SUBDIRS`). As a library it works: the page of finding 3 was built through it.

**Already met by wave 2's work, so not in this wave:** every component the three reach besides themselves is
shipped; `gen-backlog-page` is portable (template, page root, first-page tray, data file); `check-anchors` reads
the per-project data file and not the generator (wave-2 cut F′); the instrument takes `--wave N`. The tray driver
exists on the unmerged Task 15 branch (see Status).

## 5. The cuts

Each cut lists what else reads the thing it changes. The lists come from searching the tree for the name changed,
not only from the files the cut edits. For the two names with the most readers, `key_link` (cut M) and
`SERVED_ROOT_PAGES` (cut J), each place found was then read.

**J — page root.** The default location becomes `<page root>/features.html`, the root from `served_root` in
`brief-compose.py` (the one rule; wave-1 Q4-A, wave-2 Task 11). The generator gains `--print-out`, which prints
that path and writes nothing, as the backlog generator has. `served_root` is used as it stands; this cut changes
nothing in it. Seven behaviours:

1. variable set: the page is under it and nothing is under `<HOME>/explainers`;
2. variable unset or blank: `~/explainers/features.html`, as today;
3. variable names a file: refused, exit 2, nothing written. A symlink (a name that points to another folder) is
   refused the same way when it is the project's own `docs` or `docs/explainers` and the command runs from the
   project's top folder. Any other symlink is followed; that is `served_root`'s stated bound, and it stays;
4. variable names a missing folder that is not the project's own `docs/explainers`: refused, exit 2, nothing
   created;
5. the project's own `docs/explainers` is missing: it is created after the page builds, exit 0;
6. `--out` wins and the root is never asked; `--fragment-only` likewise. Whenever the composer writes the page, its
   fragment file (the page's body without the frame) is written beside it, as today;
7. loading the generator as a module resolves nothing and writes nothing.

Readers of the location:

- `explainer-serve.py`, `SERVED_ROOT_PAGES`: the server's list of pages written under the page root. It gains
  `features`. The server reads the list in `generated_page`, to put the "rebuild failed" marker beside the right
  file when a Refresh runs out of time. A shipped wave-1 file; its suite runs in item 10.
- `regen-pages.py`, the script that rebuilds this repository's pages, reads the same list twice: `make_own_root`
  creates a project's missing `docs/explainers` before it runs a generator on the list, and `mark_pages` asks
  `generated_page` where the failure marker goes. Both are right for the features page once it is on the list, and
  wrong if the generator moves and the list does not, so the two change in one commit. Two of its cases treat the
  backlog page alone as movable: "every generator writes its page into the directory the markers go to", which
  goes red until it asks `--print-out` for the features page too, and the case after it, which compares
  `generated_page` with `--print-out` when the variable is set and gains the features page. Not in the wave-3
  subset. Its suite runs in item 10.
- `scripts/mutations/explainer-serve.json` and `regen-pages.json`: each has mutations (deliberate faults a suite
  must catch) on these functions. None names the list's contents.
- `.claude/hooks/regen-features-page.sh` and `check-regen-features-hook.py`: hold no path. No change.
- `check-page-links.py`, `check-page-types.py`: pass `--out`. No change.
- `check-page-links.py` run with neither `--build` nor `--dir` reads `~/explainers`. Unchanged where the variable
  is unset, which is this repository. Bound: in a project that sets the variable, that mode reads the wrong
  folder; the script is not in the subset.
- `scripts/mutations/gen-features-page.json`: no mutation names the constant.

Red before: item 2. Guard: behaviour 2, and item 10.

**K — first run.** Three parts.

- *The refusal.* A missing `docs/features.md` stays exit 2; the message adds the template's path and the copy
  command. The same lines of code refuse a missing `docs/backlog.md`; that message does not change.
  `scripts/features-template.md` is new: a three-node tree in the documented grammar that claims the
  areas `scripts/backlog-template.md` uses, so the two templates build a page together with no edits.
- *The first page.* The retry with the seed page is one function that both generators call; it is not copied
  into the features generator. Both generators then end the same way, the way wave 2 built it for the backlog
  page (the owner's wave-2 Q4-A: a first page has the tray, from the seed page): one retry with the seed page; if
  that also fails, a page without the tray, a printed warning that says so, exit 0. The warning is only printed:
  the page itself does not say that its tray is missing. This changes one thing here: a composer failure that
  today ends the features build with exit 1 and no page will end with a tray-less page and the warning. The plan
  names where the shared function lives; both generators already load `brief-compose.py`.
- *The page text.* The sentence saying a hook rebuilds the page is shown only where that hook is installed;
  elsewhere the page names the command to rebuild it. The footer sentence about a self-test is removed
  everywhere.

Readers: `gen-backlog-page.py` (`main`, `_seed_names`, `_compose`) and its suite, which holds the retry's cases
today; the mutations in `scripts/mutations/gen-backlog-page.json` that name those cases, which move with them;
`regen-pages.py`, which reads the generator's exit code to mark a failed rebuild, and so puts no failure marker on
a tray-less page; `explainer-serve.py`, whose Refresh answer carries any printed line that starts with `⚠` to the
button, so the warning must start that way. No mutation in `gen-features-page.json` names the composer call or
the missing-file message.

Red before: items 2, 3 and 9. Guard: the instrument builds from the two templates untouched (item 2), so they
cannot drift apart silently; item 10 holds the backlog generator's suite count.

**L — no goal tree.** This is the one cut that changes what a check answers in this repository. In
`check-features`:

- both `docs/goal-threads.md` and `docs/goal-tree-answers.json` missing: the project keeps no goal tree. The
  checks that read them do not run, and the summary line says so in those words;
- exactly one missing: CANNOT RUN, exit 2, naming the missing file, as today;
- a file that is present and unreadable or malformed: CANNOT RUN, exit 2, as today;
- any node carrying a `done:` line: `goal-threads.md` is required, as today, because that line is a claim only
  the file can check.

So here, deleting both files would now pass where today it is exit 2. This repository's CI gains one line that
fails if either file is missing (§7 risk 1). The suite's two existing cases ("an unreadable threads file is
CANNOT RUN", "an unreadable answers file is CANNOT RUN") each remove one file with the other present, so both
keep their expectation. The summary line already uses "absent" for a node declared absent, so the new clause
says "no goal tree kept".

Readers: the CI step that runs `check-features.py`; `check-explain-waves.py`, whose wave-2 part runs it and reads
its exit code and text, on a tree that holds both files, so its answers stay; and eight scripts that load it as a
module for its parser and never call `main` (`check-anchors`, `gen-features-page`, `gen-goals-page`, `goal-tree`,
`session-state`, `batch-ci`, `check-goal-status`, `check-page-links`). The other scripts that read the two files
(`goal-tree`, `gen-goals-page`, `session-state`, `batch-ci`, `regen-pages`) are not in the subset and are not
changed; how each behaves with a file missing was not traced.

Red before: item 6. Guard: item 7 and the CI line.

**M — links.** One rule for every link to another page, backlog rows included: it is drawn as a link only when
that page's file exists under the page root at build time, and as plain text otherwise. The decision is made in
the one function that works out these links (`page_markup.py`, `key_link`). It already refuses a link to a backlog
row that does not exist, because the generator tells it which rows exist (`use_rows`); the generator will tell it
which pages exist the same way. When it refuses, it returns nothing, and the place that asked must draw the words
without a link. These are all the places in the features generator that ask:

| Where in the features generator | A refused link today | After cut M |
|---|---|---|
| a node heading's `goals` and `goal-tree` (`xview_html`) | the word disappears | the word, as plain text |
| a backlog row under a node (`backlog_band`, drawn through `fragment_parts` and `_frag_div`) | a link to the word `None` | the row's text, with no link |
| a reference such as "backlog #7" inside running text (`key_html`) | plain text | plain text, no change |
| "counted under", naming another node (`_frag_div`) | plain text | always a link: it points into the features page itself |

A row that exists while the backlog page does not is plain text only; the "no such backlog row" mark stays for a
row that does not exist. Three bounds:

- A page added or deleted later is picked up by the next build of the features page, not before.
- A build with `--out` or `--fragment-only` does not ask for the page root (cut J, behaviour 6), so it cannot know
  which pages exist. It draws every link, as today. Someone who passes `--out` can still get a dead link.
- A link the project's own author wrote out in full in its documents is drawn as written; nothing checks it.

Readers. A caller that does not say which pages exist gets today's links; only the features generator says, and
only in its default build.

- Other direct callers of `key_link`, all unchanged for that reason: `gen-goals-page.py`, `goal-tree.py`,
  `brief-compose.py`, and `check-page-types.py`, which reads built pages. `gen-backlog-page.py` and
  `gen-status-ask-page.py` reach it only through the shared text functions; unchanged too.
- Four scripts load the features generator as a module (`goal-tree`, `check-page-types`, `gen-status-ask-page`,
  `check-fixture-variation`). So the list of pages is set when the generator runs, never when it is loaded.
- `check-page-links.py` and `check-page-types.py` build the features page with `--out` or `--fragment-only`, so
  they go on reading every link. The first also names `key_link` when it reads the scripts' text, as does
  `check-retired-references.py`; the name does not change.
- `check-fixture-variation.py` holds a list of the inputs `page_markup.py`'s suite varies; the new input is added.
- `scripts/mutations/gen-features-page.json`: two mutations quote the two `xview_html` lines, so that edit is a
  two-file edit. `scripts/mutations/page_markup.json` holds those of the link function.

Red before: item 5. Guard: item 5's second build, and item 10, where all three pages are present.

**N — own fixtures.** The cases named in finding 6 either build their own world (the default) or, where the
point of the case is this repository's real file, report NOT RUN by name with exit 4 when that file is absent.
No case is deleted. Readers: the mutation manifests of the three suites (101, 81 and 17 mutations), each of
which names the case that kills it, so a renamed or split case is a two-file edit; `check-selftest-counts.py`,
which holds each suite's stated count. Red before: item 8. Guard: here every case still runs, so the counts only
grow (item 10).

### One concern, one mechanism

| Concern | Mechanism | What already does this |
|---|---|---|
| where a page is written | `served_root` in `brief-compose.py` | that function; cut J removes a second rule, adds none |
| what a new project writes first | a shipped template named by the refusal | `scripts/backlog-template.md` for the backlog; nothing for the feature tree |
| the first page's tray | one retry with the seed page | `gen-backlog-page.py`; cut K shares it, adds no second |
| whether a project keeps a goal tree | both files missing | nothing; today a missing file is an error |
| whether a link is drawn | `key_link`, told what exists; the caller draws the words when it refuses | it does this for backlog rows; cut M adds pages |
| a suite's inputs in a fresh world | own fixtures, exit 4 naming NOT RUN cases | the wave-1 and wave-2 suites |
| is the wave met | `check-explain-waves.py --wave 3` | that script, extended; no second instrument |

## 6. Staging, and the acceptance run

Slices, in order: the subset and red cases; J; K; L; M; N; the acceptance run; the record. J and K both edit the
generator's `main` and go one after the other. L and N touch other functions and may be built beside them. M
waits for J, since it asks what is under the page root. The acceptance run is `check-explain-waves.py --wave 3
--acceptance --world <empty dir>`, the wave-2 seam with one more page, recorded in
`docs/marketplace/wave-3-acceptance.md` with the commit it ran against.

**Order against wave 2.** Wave-2 spec §7 fails if the wave-3 plan is written while either wave-2 calibration row
is absent. Wave 2's Task 16 writes both. So: this spec may be approved now; §9 is run again on `master` after
Task 16; then the plan is written. FAILS IF the plan's first commit predates those rows, or §9's table carries a
commit older than Task 16's merge.

**Calibration.** Wave 3 logs its runs in `docs/marketplace/spend-log.md` under the rules wave 2 set (wave-2 Q10-C,
Q11-A): times from harness records, each graded `measured` or `reconstructed`, one pooled ratio. This spec adds
no rule.

## 7. Risks

1. **Cut L could hide two deleted files here.** If both goal-tree files vanished from this repository, the
   checker would pass. Answer: the CI line in cut L. It FAILS IF either file is missing from this repository.
2. **A template is a second copy of the grammar.** If the grammar changes, the template can rot. Answer: the
   instrument builds from the templates on every run (item 2).
3. **Cut M makes a missing page quiet.** A page built before another page exists shows plain text until the
   features page is built again. Answer: the generator prints one line naming each page it did not link to, and
   says to build again once that page exists (item 5 checks the line). Transitional: wave 4 ships those pages and
   can tighten it.
4. **Cut K's shared ending turns one failure here into a tray-less page.** Answer: the run prints a warning that
   the tray is missing, as the backlog generator does. The page itself does not say so, so someone who opens the
   page without having seen the run is not told. If the owner prefers exit 1 for the features page, the function
   is still shared and only its ending differs; that is Q3.
5. **The price is argued.** Wave 2's plan was 7× its steering-page figure. §3 says what each figure leans on.
6. **Library-only `check-anchors` (Q1) means a new project gets no anchors audit.** That is the cut, stated, not
   an accident. The data it collects still feeds the page.

## 8. Questions for the owner

| Q | Question | Recommended | Kind |
|---|---|---|---|
| Q1 | What is `check-anchors` to a new project? | A — a library only | transitional |
| Q2 | What does `check-features` do with no goal tree? | A — both files missing means no goal tree is kept | structural |
| Q3 | What does a project get on its first build? | A — named refusal, shipped template, the backlog page's ending | transitional |
| Q4 | What about links to pages that do not exist? | A — a link only when its page exists | transitional |
| Q5 | Do two wave-1 and wave-2 answers carry to these three components? | A — they carry, by wave 2's reasoning | structural |
| Q6 | How much of the wave ships? | A — all five cuts, 17.0 h | structural |

### Q1 — What is `check-anchors` to a new project?

Its audit cannot pass outside this repository (finding 7).

- **A (recommended) — library only.** It ships because the page and `check-features` load it. Claimed: it loads,
  and its suite passes. Not claimed: its plain run in another project. Same shape as `check-docs` in wave 2
  (wave-2 Q7-A). Cost: 0 h. Transitional: revisit when a second project wants to audit its own document headers.
- **B — make the audit per-project.** Floor, cut-off and directories move into `docs/backlog-page.json`; missing
  means no floor. Cost: about 3 h argued, and a second structural question (does a new project want a floor at
  all).
- **C — move it out of wave 3.** Not possible without a code cut: `check-features` loads it.

### Q2 — What does `check-features` do with no goal tree?

- **A (recommended) — both files missing means no goal tree is kept** (cut L), with one file missing still an
  error, the `done:` exception and the CI line. Cost: 1.5 h, in §3. Structural: it changes what this repository's
  own check answers when both files are gone.
- **B — ship two empty files and name them in the refusal.** No rule changes. Cost: about 1 h in place of cut
  L's 1.5 h. A new project then carries two files for a feature it does not have, and must create four files
  before its first green check.
- **C — `check-features` ships library-only, like Q1-A.** Cut L and items 6 and 7 go: 1.5 h less, total 15.5 h.
  The page still reports tree problems itself, but the new project has no check to put in its CI.

### Q3 — What does a project get on its first build?

- **A (recommended) — a named refusal, `scripts/features-template.md`, and the first page built through the
  retry shared with the backlog page, ending as that page ends** (cut K). The owner chose the refusal and
  template for the backlog page (wave-2 Q3-A) and the tray on its first page (wave-2 Q4-A); both were answered
  for that page, so they are asked again here. What that ending means: if the retry fails too, you get the page
  without the Ask tray, the run counts as a success (exit 0), and it prints a warning that the tray is missing.
  The page does not carry that warning. Cost: 3.0 h, in §3. Transitional: an installer could copy the template
  later.
- **A′ — the same, but a failed retry stays exit 1 with no page for the features page.** Same cost. Keeps
  today's behaviour here: a build that cannot make the tray fails. The two generators then end differently.
- **B — build an empty page when there is no tree.** Cost: about 1 h less. A page with no nodes teaches nothing,
  and a missing tree stops being distinguishable from a misplaced one.

### Q4 — Links to pages that do not exist

- **A (recommended) — a link only when its page exists, for every other page** (cut M). Cost: 2.5 h, in §3.
  Transitional for the goals and goal-tree pages, which wave 4 ships; lasting for the backlog page, which a
  project may simply not have built yet.
- **B — leave them until wave 4.** Cost: 0 h, total 14.5 h. Two dead links per feature for as long as wave 4
  takes, and item 5 cannot be met.
- **C — remove the goals and goal-tree links from the shipped page.** Cost: about 1 h, and wave 4 has to put
  them back. Backlog links stay unconditional.

### Q5 — Do two earlier answers carry to these three components?

Both were answered for named wave-1 files, so they are asked, not assumed:

- **Suites build their own fixtures** (wave-1 Q7-A). **A (recommended) — carries**, by wave 2's reasoning: a
  suite that reads the installer's files tests those files, not the tool. This is cut N, 3.5 h.
  **B — does not carry:** the three suites are not claimed outside this repository (Q6-B).
- **The subset is cumulative** (wave-2 Q5): wave 3 is wave 2's eleven plus three. **A (recommended) — carries**:
  the three reach eight of the eleven, and the page links to the backlog page. **B — a subset of the three and
  what they reach:** the same files less two components, and a second way to state a wave.

Decided earlier and not scoped to a wave, so cited and not asked: the page root is per project (wave-1 Q4-A);
exit 4 names what did not run (wave-1 Q8-A); one instrument, by wave (wave-2 Q8-A); the data file is
`docs/backlog-page.json`, missing meaning empty for a generator (wave-2 Q2-A); timing and the pooled ratio
(wave-2 Q10-C, Q11-A); the bar is the owner's next project (H4, re-affirmed 2026-12-18 and 2026-12-19).

### Q6 — How much of the wave ships?

- **A (recommended) — all five cuts: 17.0 h.** A new project gets the page, a tree check it can put in its CI,
  and three suites it can run.
- **B — the page only: 12.0 h.** Set, J, K, M and Run. Cuts L and N go, with items 6, 7 and 8. The goal as
  written is met. All three components are then libraries in a new project: `check-features` refuses there for
  want of the goal-tree files, and none of the three suites is claimed to run. The 5.0 h is deferred, not saved,
  if a later wave or a second project wants the check.

## 9. How the figures were measured

All on 2026-12-24 at `f828b3cd5`, from the worktree `spec-explain-wave-3`. The scratch world was built by copying
the map's files for the fourteen components into an empty git repository, with `HOME` and `EXPLAINER_SERVE_ROOT`
set to scratch folders. The whole table is run again on `master` after wave 2's Task 16 (§6).

| Figure | Command |
|---|---|
| closures of 11, 10, 10 components (7.5 h, 6.5 h, 6.5 h next-project; 34 h, 29 h, 29 h public), and only the three outside wave 2 | `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json <c> --subset explain-wave-2` for each of the three, reading the summary and `outside:` lines. The command takes `--subset` or `--expect`, one only |
| the hook reaches 27 components | the same for `hook-regen-features-page`, with `--expect hook-regen-features-page` |
| `0 gaps` for wave 3 | `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json <copy of the map with the subset added> --subset explain-wave-3` |
| suite counts here | `python3 scripts/<script>.py --self-test`, last line, for each of the three |
| finding 3 | `gen-features-page.py` in the world with the page root empty; then `gen-backlog-page.py`; then `gen-features-page.py` again; exit code, message and files each time |
| findings 4, 6 and 7 | the same scripts in the world, adding or removing one input file at a time |
| six and four links, and the two sentences | counting `href="/…"` by first path segment in the page of finding 3, and searching it for the sentences |
| inventory hours | the three rows' `cost` in `docs/marketplace/inventory.json` |
| readers in §5 | searching `scripts/`, `.claude/hooks/` and `.github/workflows/ci.yml` for each name a cut changes; then, for `key_link` and `SERVED_ROOT_PAGES`, reading each place found. Read, not run |

**Unverified.**

- The tray round trip on a features page (item 4). Only the markup was seen; the driver was not run.
- Item 9's two-tree test has not been run. The generator was read for where its content comes from, not searched
  exhaustively for text about this repository; the two sentences of finding 3 are the ones found.
- What the `gen-features-page` and `check-features` suites reach after their crashes (finding 6), and so the
  final lists of item 8.
- Links from the page into `/src/…` (a document of the project, served by the wave-1 server). The fixture had no
  spec or plan, so the page drew none; item 5 covers them, and their present state is not known.
- How the scripts outside the subset that read the two goal-tree files behave when a file is missing (cut L).
- The closure tool's full self-test was not run; its two modes were used as shipped.
- Every hour in §3.
