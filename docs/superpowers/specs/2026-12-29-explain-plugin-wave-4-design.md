# Explain-plugin wave 4 — the goal tree, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** 🟢 APPROVED by the owner 2026-12-29, with every recommended answer: Q1 B, Q2 A, Q3 A (§6). Review rounds 1 to 4 and two
architecture reviews are folded. Nothing is implemented.

**What the figures rest on.** A statement about how the code behaves today is a row of §3, cited as `[F9]`.
Each row carries its command. A row whose command begins READ was read in the named file and not run. A
statement marked INFERRED is arithmetic or reasoning over rows. A statement marked NOT VERIFIED or NOT RUN was
not checked. All else says what a person will observe after the wave, or what is decided. Rows were run on
2026-12-29: F32 at commit `032153af0`, F30 and F31 at commit `80826d170`, F28 and F29 at commit `a236ae750`, F3, F5, F8, F10, F11, F13 to F15, F17, F19 to F27 at
`8cbb68022`, the others at `91cac8fc2`. No file under `scripts/`, `.claude/` or `.agents/` differs between the
first three [F19], nor between `a236ae750` and `80826d170` (`git diff --stat`, empty). `gh` was a stand-in in every run but one: the first half of F8 at `91cac8fc2` used the real `gh`,
not logged in, with a scratch home.

## In plain words

Waves 1 to 3 shipped the explain pages, the backlog page and the features page. This wave ships the **goal
tree**: the page `/goal-tree` and the command that prints it. The tree shows every piece of work in flight,
hung under the goal it serves, and what waits on the owner.

- **The world** is an empty folder with its own git history that holds only the shipped files. §1 defines it.
- **The subset** is the list of components a wave ships, in `docs/marketplace/components.json`.
- **The page root** is the folder a project's pages are served from (wave 1, question 4, answer A).
- **The runner** is `scripts/regen-pages.py`. It rebuilds our served pages. It is outside the subset [F3].
- **The threads file** is `docs/goal-threads.md`: the hand-written list of work under each goal.
- **The question box** is the part of a page where the reader types a question (`id="qbox"`).

Today the plain command builds no page in a new project [F5]. With a hand-given output path it builds, and the
tree itself is right [F10], but the page carries words and links of this repository [F11][F24], has no question
box when it is the project's first page [F10], and misses a backlog row that waits on the owner [F13].

| # | In a new project today | After this spec is built | Files | Argued hours |
|---|---|---|---|---|
| 1 | The plain command refuses and names the runner; the path it names is under the home folder even with the page root set [F5] | The plain command builds the page into the page root | `goal-tree.py` (the page root, `--print-out`, the plain command), `explainer-serve.py` (`SERVED_ROOT_PAGES`), `regen-pages.py` (the suite's list of pages under the home folder, one case with the variable set, one description) | 2.0 |
| 2 | Built as the project's first page, it has no question box [F10] | It has one, taken from the shipped seed page, as wave 3 did for the features page | `goal-tree.py` | 0.5 |
| 3 | A backlog row with status `needs-you` is not listed as waiting [F13] | It is listed | `backlog_vocab.py` or its caller | 1.0 |
| 4 | The page names our runner, our retired archive page and our backlog row, and links to `/goals` and `/work-lines-archive`, which answer 404 [F11][F24] | It names and links only what exists in the project | `goal-tree.py` | 1.0 |
| 5 | A project whose main branch is `main` gets no page [F9] | The branch is read from the remote, not written in the script | `goal-tree.py`, `session-state.py` | 2.0 |
| 6 | No template for the threads file is shipped; the refusal says only that the file does not exist [F6] | A shipped template, and a refusal that names it | new template, `goal-tree.py` | 1.0 |
| 7 | The `/goal-tree` command file is in no component; its text calls the runner and names port 7391 [F20] | One file, shipped, that works here and in the next project (below) | `.claude/commands/goal-tree.md` | 0.5 |
| 8 | The state report prints two lines about our own nightly run; in a project without that run neither says anything true [F17] | Those lines appear only where that run exists | `session-state.py` | 0.5 |

**Cut 7, one file for two places.** The command file we use is the file that ships. Its new text says: run
`python3 scripts/goal-tree.py`; if that is refused and the refusal names a command, run the command it names;
then run `python3 scripts/goal-tree.py --print` and show what it printed.

| | In this repository | In the next project |
|---|---|---|
| The plain command | refuses and names the runner (P2 (d)) | builds the page (cut 1) |
| What the file then does | runs the runner, which rebuilds the served page with the remote's copy of the scripts and tracked files [F28] | nothing more |
| `--print` | prints the snapshot just logged | the same |

Kept from today's text (READ, the whole file): the `--print` step after the rebuild; "if the rebuild said
CANNOT RUN, the printed tree is the last snapshot replayed: say so"; the note that the first line of `--print`
is expected; the four numbered rules; how work in flight is declared in the ledger with `session-state.py`,
which is in the subset [F1]; the format of the reply. Changed: the page is named `/goal-tree` on the project's
page server, with no port; the references to our backlog rows and the owner's quoted words are dropped.

**Bounds.** Nothing is published. The owner's bar is "my next project" (inventory plan, question H4, answered
2026-11-23). The goal tree ships as it is: it needs `git`, a remote named `origin`, and a logged-in `gh`
[F7][F8]. Making the ledger and GitHub parts optional was offered and not chosen, so this spec does not do it.
It documents what a project must have instead (§2, part K).

## 1. Goal, and what "done" means

**Goal.** In the world, one command builds the goal tree page, the page is right for that world, it is served
beside the features page, and every missing input is refused in words that say what to do.

**Done** is the ten items below. An item FAILS IF any of its lettered observations is false. Each becomes a
case of `scripts/check-explain-waves.py --wave 4`, as waves 1 to 3 did (wave 2, question 8, answer A). "Newer
than the start" means the file's modification time is later than the moment the command was started.
"Following the command file" means: run each command of its fenced block in order; when one exits 2 and prints
a command between backticks, run that command and go on. Any other exit that is not 0 ends it as a failure.

**Each cut, and the observation that is false when its file is left alone.** A cut or a file added later gets a row here first.

| Cut | File | Observation |
|---|---|---|
| 1 | `goal-tree.py` | P2 (a), (b), (e) |
| 1 | `explainer-serve.py`, `regen-pages.py` | P8 (a), the suite of `regen-pages.py` (READ, NOT RUN) |
| 2 | `goal-tree.py` | P5 (b) |
| 3 | `backlog_vocab.py` or its caller | P3 (c) |
| 4 | `goal-tree.py` | P3 (d), (e) |
| 5 | `goal-tree.py` | P4, row R7 |
| 5 | `session-state.py` | P4 (e) |
| 6 | the template, `goal-tree.py` | P1 (a); P4, row R1 |
| 7 | `.claude/commands/goal-tree.md` | P7 (b), (c); P8 (c) |
| 8 | `session-state.py` | P10 (a) |

**P1. The subset is closed.**
(a) `components.json` has a subset `explain-wave-4` that holds every component of `explain-wave-3`, the
component `goal-tree`, and the components that own the command file, the threads template and the conventions page.
(b) `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-4` exits 0 and prints `0 gaps`.
(c) `ci.yml` holds a step that runs that command, and a step that runs `check-explain-waves.py --wave 4 --run`
with every case of this section in its `--require` list.
Before: the goal tree reaches ten components outside wave 3 and the command exits 1 [F1]. A trial subset of 24
closes [F2]. `ci.yml` has both steps for waves 1 to 3 and neither for wave 4 [F20].

**P2. One command builds the page.**
(a) In the world, `python3 scripts/goal-tree.py` exits 0.
(b) `goal-tree.html` in the page root is newer than the start, and no file under the home folder is.
(c) Its output names no script that is absent from the world.
(d) In this repository, where the runner is registered, the same plain command exits 2 and names the runner
between backticks (backlog #610 keeps its rule here).
(e) In the world, `python3 scripts/goal-tree.py --print-out` exits 0, prints the path of `goal-tree.html` in the
page root, and leaves no file newer than the start.
Before: in the world, exit 2, and the message names `regen-pages.py` and a path under the home folder [F5].
(d) holds in a clone of this repository [F28]. `--print-out` is refused as an unknown argument, exit 2 [F31].

**P3. The page is right for the world.** The backlog page and the features page are built first.
(a) Each of the template's four nodes has an element with id `goal-<slug>`.
(b) The thread written in the threads file appears under its goal and under no other.
(c) The template backlog's `needs-you` row and one ask file placed in `docs/asks/` are both listed as waiting on
the owner; with neither present the page says nothing waits.
(d) The page text holds none of: `regen-pages`, `work-lines-archive`, `backlog #389`, `7391`.
(e) The page holds a link to `/features` and one to `/backlog-table`, and every link on it answers 200 from a
server on the page root.
Before: (a) and (b) hold [F10]. (c) fails for the backlog row [F13] and holds for the ask and for "nothing
waits" [F21][F13]. (d) fails for the first three words; `7391` is not on the page today [F11]. (e) fails:
`/goals` and `/work-lines-archive` answer 404 [F24].

**P4. A missing input gives what §2's table says.** Each row of that table is run twice: in a world with no snapshot,
and in one where a build has succeeded and a second thread was then added to the threads file.
(a) Both runs: the exit code is the row's; the message holds each of the row's words, prints no traceback and
names no script absent from the world.
(b) "new": `goal-tree.html` in the page root is newer than the start, holds the second thread where one was
added, and does not hold "could NOT run".
(c) "none": `goal-tree.html` has the bytes it had before the run, or is absent if it was absent.
(d) "earlier": the page is newer than the start, holds the first thread and "could NOT run", and not the second.
(e) In the world on `main`: the page text holds no word `master`. `session-state.py --done <id>` exits 0 and prints
no `NOT CHECKED` and no `master`; for an entry whose thread is not in the committed threads file it prints "on NO
tracked goal" and `main`, and for one whose thread is there it prints no line that begins `⚠`.
Before: every cell holds today but those of R1's template and R7 [F6][F9][F32]. The plain command names an absent
script [F5]. (e) fails for the state report [F31]; a `main` project gets no page today [F9].

**P5. The page is served, with its question box.**
(a) A server on the page root answers 200 for `/goal-tree`, and the body holds `id="goal-welcome-screen"`.
(b) Built by the plain command in a world whose page root holds no other page, the page holds `id="qbox"`.
(c) The page's own "what changed since" request, sent with the page's header for `t=yesterday`, answers 200
with JSON whose `ok` is true.
Before: (a) and (c) hold when the page is copied in by hand [F15][F24]; (b) fails [F10].

**P6. The features page's links reach their nodes.** In the world the goal tree is built first, then the
features page. (a) The features page then holds exactly as many `/goal-tree#goal-<slug>` links as the template
has nodes, which is four. (b) Each names an id that the goal tree page holds.
Before: true by hand in that order, 4 links, 4 ids, 0 dangling; built in the other order the features page has
no such link until it is built again [F14]. Wave 3 left this unclaimed (its question 4, answer A, and the "not
claimed" line of its item P5). This item claims it.

**P7. The command is shipped, and doing what it says works.**
(a) `.claude/commands/goal-tree.md` is a file of a component of the subset and of its package in `shipping-sets.json`.
(b) Its text names no script outside the subset, no port number and no backlog row number.
(c) In the world, following the command file ends with exit 0, prints the tree with the line of the thread
written in the threads file, and leaves `goal-tree.html` in the page root newer than the start.
(d) Its text holds four of the six things cut 7 keeps; the note on the first line of `--print` and the format
of the reply are kept and not observed: `goal-tree.py --print`, `CANNOT RUN`, `session-state.py --add` and four
numbered rules.
Before: (a) is false, and the text names the runner and port 7391 [F20]. (d) holds today (READ, the file).

**P8. Nothing changes for us.**
(a) `python3 scripts/goal-tree.py --self-test` passes here with at least 1127 cases [F16], and the suite of
every other script a cut edits exits 0 here.
(b) In a clone of this repository with a scratch home and a stand-in `gh`, the command the plain refusal names
exits 0 and leaves a `goal-tree.html` newer than the start that holds our archive link and our refresh line.
(c) In such a clone, following the command file ends with exit 0, prints the tree, and leaves `goal-tree.html`
under the scratch home newer than the start. The file followed is byte for byte the file P7 (c) follows in the
world.
(d) The mutation list of each script a cut edits holds at least one entry more than at the base commit for each
cut that edits it; the pin file agrees with every list; on the pull request CI's mutation sweep and
`check-sweep-growth.py` pass.
Before: 1127 of 1127 [F16]; the other suites here NOT RUN. (b) holds [F28]. (c) holds for today's file, whose
block is the runner and then `--print` [F20][F28]; the new text is not written.

**P9. The conventions are documented.** (a) The conventions page of part K is a file of a component of the
subset. (b) It names every input of §2's table, and says that `docs/asks/` must hold a `.gitkeep`.
(c) It holds one fenced example of the command that adds a ledger entry and one of a thread line. FAILS IF
either is absent. (d) In the world, the first example run as written exits 0, the second appended to the threads
file is accepted, and `goal-tree.py --snapshot --print` then shows the entry as declared in the ledger and the
thread under its goal.
Before: no such page (INFERRED: part K creates it). Written by hand, an entry and a thread line are both shown
[F21][F10].

**P10. The state report says nothing about a run the project lacks.** (a) In the world,
`python3 scripts/session-state.py` prints no line that begins `SWEEP-RED ISSUES` or `FULL SWEEP`. (b) Here it
prints both.
Before: in the world it prints both [F17], and in a clone of this repository too [F29].

**Not claimed.** The suites of the ten new components passing in a new project: five of ten fail there today
[F16], for reasons that are about our own files, and wave 3 moved the same matter to its own spec. Real
GitHub: a stand-in answered for `gh` wherever a page was built. A real browser. The agent watchdog doing its job
in a new project [F18]. The `/goals` page (§6, question 3). The Refresh button on the page: it answers 400 with
no runner [F24], and auto-rebuild is the last wave of the approved queue.

**The world.** A new folder, `git init`, holding: every file of every component of `explain-wave-4`; the
shipped backlog and features templates copied to `docs/backlog.md` and `docs/features.md`; the threads
template copied to `docs/goal-threads.md`; `docs/asks/` holding only `.gitkeep`; one commit; a local bare
repository as `origin`, made by `git clone --bare`; `EXPLAINER_SERVE_ROOT` set to its `docs/explainers`; a
stand-in `gh` first on `PATH` that answers `pr list` with `[]` and `repo view` with a name; a scratch home
folder; no token of the real account. No page is built until an item says so. Its trial server uses its own
port and is stopped by the run.

## 2. Scope and hours

**Which wave this is.** Settled from sources, not asked. The approved queue is the answer to question H4 of the
inventory plan (2026-11-23) and section 3 of the explainer `2026-11-23-brief-publishable-components`: wave 4
is the goal tree, wave 5 the goals page, wave 6 auto-rebuild (READ). The wave 3 page spec says both pages are
wave 4 (READ, its lines 25 and 227). That is a slip in that spec, and this spec follows the queue. One real
choice is left and is question 3.

| Part | What | Argued hours |
|---|---|---|
| A | Subset `explain-wave-4` in the map, its closure step in CI, and entries in both the map and `shipping-sets.json` for the command file, the threads template and the conventions page | 0.75 |
| B–I | Cuts 1 to 8 of the table above | 8.5 |
| J | Wave 4 cases in `check-explain-waves.py`, the world builder with a stand-in `gh` and a bare origin, the clone of P8 and the follower of the command file, the CI step that runs the cases with its `--require` list, the acceptance record | 3.75 |
| K | One page of conventions: what a project must have (the table below), and how the ledger and threads file are written | 0.5 |
| L | Mutation entries for each edited script (`goal-tree`, `session-state`, `explainer-serve`, `backlog_vocab`, `regen-pages`, `check-explain-waves`, each under `scripts/mutations/`), the pin file `expected_mutations.py`, the growth record `scripts/sweep-growth.jsonl` | 1.5 |
| | **Total argued** | **15.0** |

Cut 1 gained 0.5 hours for `regen-pages.py`, and cut 5 gained 0.5 for the count of [F19] (INFERRED). Part J
gained 0.5 for the cases of P4 (d), P8 (c) and P9 (c) and (d) (INFERRED). That figure was argued when P4 named two refusals; P4 now runs
each of twelve rows twice, and the 3.75 hours were not argued again (NOT MEASURED). Part L is
priced as wave 3's page spec priced the same work for six scripts, 1.5 hours (READ, its §2).

**Priced from measured ratios** (INFERRED from `docs/marketplace/spend-log.md`, READ). Measured agent minutes
over priced minutes: waves 1 and 2 pooled 2.11; wave 3 page 0.81 for cuts and 0.68 for component work; wave 3
checkers 1.29 and 2.37. The four lines summed: 5,474 measured over 3,285 priced, 1.67. With the coordinator's
estimated minutes for wave 3 added: 1.85. The wave 3 figures are lower bounds, because the coordinator wrote
the folds. So 15.0 argued hours is priced at **25 to 32 hours** (×1.67 to ×2.11). The 2026-11 inventory
argued 5.75 hours for the same ten components (INFERRED: the sum of their ten `next_project_hours` in
`docs/marketplace/inventory.json`, READ); that figure is not used.

**What a project must have, and what it sees without it.** The table states what holds AFTER the wave. A page cell
says what the run WRITES. "new": a page from this run's read. "earlier": a page from the newest complete snapshot,
which says the live read could not run. "none": nothing; a page built before stays byte for byte [F32]. Today
differs in two rows only. R1: no message names a template [F6]. R7: exit 2, "couldn't find remote ref
refs/heads/master", no page [F9].

| Row | The project lacks (R10, R11: has) | Exit | Words the message holds | Page, after an earlier complete snapshot | Page, with none |
|---|---|---|---|---|---|
| R1 | `docs/goal-threads.md` | 2 [F6] | `docs/goal-threads.md does not exist` [F6], and the path of the shipped template (cut 6) | none [F30] | none [F30] |
| R2 | `docs/features.md` | 2 [F12] | `docs/features.md cannot be read` [F12] | none [F30] | none [F30] |
| R3 | `docs/backlog.md` | 2 [F12] | `docs/backlog.md NOT READ` [F12] | earlier [F30] | none [F30] |
| R4 | `docs/asks/` | 2 [F7] | `docs/asks/ is missing` [F7] | earlier [F30] | none [F7] |
| R5 | a remote `origin` | 2 [F7] | `git fetch origin exited 128` [F7] | earlier [F30] | none [F7] |
| R6 | a logged-in `gh` (owner decision) | 2 [F8] | `gh pr list: exited` [F8] | earlier [F8][F29] | none [F7] |
| R7 | a branch named `master` | 0 (cut 5) | none | new (cut 5) | new (cut 5) |
| R8 | the ledger `.claude/inflight.jsonl` | 0 [F22] | none | new [F30] | new [F22] |
| R9 | `docs/goal-tree-answers.json` | 0 [F22] | none | new [F30] | new [F22] |
| R10 | a goal heading that is no node of the features file | 1 [F12] | `names no node of docs/features.md` [F12] | none [F30] | none [F30] |
| R11 | a line in the threads file that is not a thread | 1 [F12] | `MALFORMED — line` [F12] | none [F30] | none [F30] |
| R12 | a readable ledger line | 2 [F23] | `unreadable` and `NOT READ` [F23] | earlier [F23] | none [F23] |
| R13 | a readable `docs/goal-tree-answers.json` (it is not JSON, or JSON of another shape) | 0 [F32] | `answers NOT shown` [F32] | new [F32] | new [F32] |

**Out of scope.** The goals page (question 3). The runner and the hooks (wave 6). The suites of the new
components in a new project. Making `gh`, the remote or the ledger optional (owner decision). The `/agenda`
command: `goal-tree.py --agenda` answers in the world [F6]; this repository has no `.claude/commands/agenda.md`
[F20], and where that command's text lives is NOT VERIFIED. The ask-writing skill: it is one more component
past this subset [F4] and asks can be written by hand [F21].

**Staging.** Part A first, so closure is in CI before any cut. Cut 1 before part J, since every case needs the
plain command. Cuts 2 to 8 are built one at a time, in any order; each brings its own entries of part L.

## 3. Facts

`$W` is a world built as §1 says, by a scratch builder, from a trial subset of wave 3 plus the ten components
of [F1]. `run` is a wrapper that enters `$W`, sets a scratch home and the page root, removes the account's
tokens and puts the stand-in `gh` of §1 first on `PATH`. `gt` is `run python3 scripts/goal-tree.py`. R rows ran
in this repository, W rows in a world, C rows in the clone of [F28].

| Id | In | What is true | Command | Output |
|---|---|---|---|---|
| F1 | R | The goal tree reaches ten components outside wave 3; wave 3 itself is 14 components | `check-shipping-sets.py --component-closure docs/marketplace/components.json goal-tree --subset explain-wave-3` | exit 1; outside: agent-watchdog, backlog-status, check-dashboard-entry, check-goal-status, check-reference-namespace, gen-status-ask-page, gen-work-lines, goal-tree, session-state, suite-stop; "21 components, 13.25 h next-project" |
| F2 | R | Wave 3 plus those ten closes | same tool, `--closure docs/marketplace/shipping-sets.json <map> --subset explain-wave-4` on a scratch copy of the map with a subset of 24 | "0 gaps", exit 0; 3 hand-offs by working folder, 3 external reads |
| F3 | R | The runner is outside that subset of 24, with three more components | same tool, `--component-closure <that map> regen-pages --subset explain-wave-4 --inventory docs/marketplace/inventory.json` | outside: gen-goals-page, hook-regen-backlog-page, hook-regen-goals-page, regen-pages; "26 components, 16.75 h next-project" |
| F4 | R | The goals page generator adds one component past F1's ten; the ask-writing skill adds one | `--component-closure … gen-goals-page` and `… skill-dashboard`, both `--subset explain-wave-3` | outside: check-goal-status, gen-goals-page; and F1's ten plus skill-dashboard (11 outside) |
| F5 | W | The plain command refuses and names the runner. The path it names is under the home folder, with the page root set and with it unset | `gt`, twice | both exit 2: "CANNOT RUN — the served page <home>/explainers/goal-tree.html is built only from a fresh origin/master: run `python3 scripts/regen-pages.py --page goal-tree`. Nothing was logged or written. (A preview: add --out <file>.)" |
| F6 | W | No threads file: refused. `--print` with no snapshot: refused. `--agenda` after a snapshot: answers. Two templates are shipped, none for the threads file | `gt --out o.html`; `gt --print`; `gt --agenda`; `ls scripts \| grep -i templ` | exit 2 "docs/goal-threads.md does not exist"; exit 2 "no snapshot to print"; "AGENDA — none recorded", exit 0; `backlog-template.md`, `features-template.md` |
| F7 | W | With a threads file but no asks folder, no remote and no login, each is named and no page is written | `gt --out o.html`, the `gh` on `PATH` not logged in | exit 2; "docs/asks/ is missing"; "git fetch origin exited 128"; "gh: gh pr list: exited 4:"; "no complete snapshot, so no page was rendered" |
| F8 | W | With all but a login, only the `gh` line is left. Once an earlier complete snapshot exists, the same refusal also writes a page from it. With the stand-in of §1 the page is built | `gt --out o.html` with a `gh` that exits 4 (the real one at `91cac8fc2`, a stand-in at `8cbb68022`); then with the stand-in of §1 | exit 2 "CANNOT RUN — the snapshot was NOT logged: gh: gh pr list: exited 4", then "goal tree page -> o9.html"; with the stand-in: exit 0, a page of 23,427 bytes |
| F9 | W | A world whose branch is `main` gets no page | `gt --out o.html` | exit 2: "couldn't find remote ref refs/heads/master" |
| F10 | W | The built tree is right: the goal with its thread, the other nodes quiet, four `goal-<slug>` ids. As the first page it has no question box; built after the backlog and features pages are in the page root it has one | `gt --out o.html` in a new world, then again after `gen-backlog-page.py` and `gen-features-page.py`; `grep -c 'id="qbox"' o.html` each time | thread `backlog #1` under `welcome-screen`; first: "WITHOUT the Ask tray … no explainer directory", count 0; after: no such warning, count 1 |
| F11 | W | The page carries our words | `grep -c` over `o.html` for each of `regen-pages`, `work-lines-archive`, `backlog #389`, `7391`, `no .claude/plans`; `grep -o 'href="[^"]*"' o.html \| sort \| uniq -c` | 1, 1, 1, 0, 4; the links are `/backlog-table#i…`, `/features#goal-…`, `/goals#goal-…` (4) and `/work-lines-archive` (1) |
| F12 | W | No features file, no backlog file, a wrong goal name, a prose line: each refused by name | `gt --out o.html`, four worlds | exit 2 "docs/features.md cannot be read"; exit 2 "docs/backlog.md NOT READ"; exit 1 "names no node of docs/features.md"; exit 1 "MALFORMED — line 4" |
| F13 | W | The template backlog's `needs-you` row is not listed. It is listed once a file `scripts/backlog-status-migration.json` holding `{"pending": {}}` exists. That file is in no component. Plain `--print` replays the last snapshot and does not show the change | `gt --snapshot --print`; add the file; `gt --print`; `gt --snapshot --print` | "NEEDS YOU — nothing waits on you"; the same line again; then "NEEDS YOU — waiting until picked: 1" and "decision · [backlog] backlog #3". Cause READ: `backlog_vocab.py`, `_initial_pending` returns every row when the file is absent |
| F14 | W | The features page links a node to the goal tree only if the goal tree page is in the page root when the features page is built | copy `o.html` to the page root as `goal-tree.html` after `gen-features-page.py`, count `href="/goal-tree#` in `features.html`; run `gen-features-page.py` again, count again, and list `id="goal-` in `goal-tree.html` | first build: "not linked, no such page in <page root>: backlog-table, goals, goal-tree", 0 links, and still 0 after the copy; second build: 4 links, 4 ids, each link names one |
| F15 | W | A trial server on port 7424 serves the page and its "since" request | `curl` | `/goal-tree` 200; `/goal-tree/since` 403 without the page's header, 200 with it. Server stopped; port checked free |
| F16 | R, W | Suites: here the goal tree passes. In the world five of ten fail | `--self-test` on each | here 1127/1127. World: goal-tree 283/290 then stops on a missing fixture; session-state stops on a missing settings file; agent-watchdog 168/170; check-ask-store 25/26; backlog_status 105/106; the other five pass |
| F17 | W | The state report prints two lines about our nightly run. What they say depends on what `gh` answers; in neither run do they describe the project | `run python3 scripts/session-state.py`, with the stand-in of §1; then with one that also answers `issue list` with `[]` and the artifact query with none | first: "SWEEP-RED ISSUES: CANNOT READ — gh exited 1", "FULL SWEEP: CANNOT VERIFY", exit 0; second: "SWEEP-RED ISSUES: none open (gh answered).", "FULL SWEEP: ⚠ NO GREEN SWEEP — no `full-sweep-green` marker from master" |
| F18 | W | The other new scripts, run plain: none shows a traceback | each with no argument | agent-watchdog exit 2 usage; gen-work-lines exit 2 "RETIRED"; check-ask-store exit 1, wants our frozen record `docs/dashboard-entries.md`; check-goal-status exit 2 "no spec or plan documents" |
| F19 | R | `master` is written in the shipped scripts, and in the runner. The scripts are the same at the three commits | for each file, count the lines that hold `master` above its first line matching `^def _?self_test` (a scratch script; the same as `awk 'NR<6804 && /master/' scripts/goal-tree.py \| wc -l`); `grep -c master scripts/regen-pages.py`; `git diff --stat 91cac8fc2 8cbb68022 -- scripts .claude .agents`, and the same from `8cbb68022` to `a236ae750` | goal-tree.py 89 lines (71 not whole-line comments; 37 hold `origin/master`, 1 `refs/heads/master`); session-state.py 18 (16; 6; 0); check-reference-namespace.py 3; backlog_status.py 2; regen-pages.py 72 in the whole file; both diffs are empty |
| F20 | R | The command file is in no component and no package; it calls the runner and names port 7391. There is no `agenda.md` command file. CI has a closure step and a cases step for waves 1 to 3 only | `grep -c "commands/goal-tree.md" docs/marketplace/components.json docs/marketplace/shipping-sets.json`; `grep -n "regen-pages\|7391" .claude/commands/goal-tree.md`; `ls .claude/commands/`; `grep -n "check-explain-waves.py --wave\|--subset explain-wave" .github/workflows/ci.yml` | 0 and 0; line 12 `python3 scripts/regen-pages.py --page goal-tree; python3 scripts/goal-tree.py --print`, line 23 names `http://127.0.0.1:7391/goal-tree`; `clean_gone.md`, `goal-tree.md`, `session-skills.md`; three lines of each kind, waves 1, 2, 3 |
| F21 | W | A ledger entry and an ask file written by hand are both read, by a fresh snapshot | write `docs/asks/2026-12-29-font.md`; `run python3 scripts/session-state.py --add font-work … --goal welcome-screen --thread "fix · backlog #2 · the font is set" --after none --done-when none`; `gt --snapshot --print` | "ledger: added font-work"; "NEEDS YOU — blocking now: 1", "decision · [asks] 2026-12-29-font"; "⏳ backlog #2 · the font is set … declared in the ledger (font-work), not yet on master" |
| F22 | W | With no ledger and no answers file the page is built | `gt --out o.html` in a new world; `ls .claude docs` | exit 0, "goal tree page -> o.html"; `.claude` holds only `goal-tree-log.jsonl`; `docs` holds `asks`, `backlog.md`, `features.md`, `goal-threads.md` |
| F23 | W | A ledger line that cannot be read: exit 2. With an earlier complete snapshot a page is written from it and says so; with none, no page | append `not json` to the ledger; `gt --out o2.html`; move the log away; `gt --out o3.html` | exit 2 "ledger line 2 unreadable … NOT READ", `o2.html` written, holding "The live read at … could NOT run … The tree below is the newest COMPLETE snapshot"; then exit 2 "holds no complete snapshot, so no page was rendered", no `o3.html` |
| F24 | W | Over HTTP, with the backlog and features pages built: two of the page's four link targets are absent. The "since" request answers 200 when it is refused too. Refresh has no runner | trial server on port 7424 on the page root; `curl` each link target of `goal-tree.html`; `/goal-tree/since?t=yesterday` and `?t=1h` with the header `X-Goal-Tree-Since`; `POST /regenerate` | 200 `/backlog-table`, 200 `/features`, 404 `/goals`, 404 `/work-lines-archive`; 200 `"ok": true`; 200 `"ok": false, "kind": "refused"`; 400 "no page runner is registered". Server stopped; port checked free |
| F25 | W | The runner, in a world that holds its closure (the 24 plus F3's four: `--closure` prints "0 gaps"), builds the goal tree page, under the home folder | `run python3 scripts/regen-pages.py --page goal-tree`; `find docs/explainers home -type f`; `git status --short`; `gt` | exit 0: "serve copy moved to origin/master", "goal tree page -> <home>/explainers/goal-tree.html", "WITHOUT the Ask tray … EXPLAINER_SERVE_ROOT names no directory", "goal-tree built from origin/master"; the page root does not exist and is not made; the home folder holds the page and a copy of the project (5.0 MB) under `.cache/explainer-serve/`; `.claude/regen-pages.lock` is left untracked; the plain command still refuses as in F5 |
| F26 | W | What stops the runner, and what it does to the other pages | the same command in a world on `main`; with a `gh` that exits 4; `run python3 scripts/regen-pages.py --all`; then `run python3 scripts/gen-features-page.py` | exit 2 "`git fetch origin master` failed (exit 128: fatal: couldn't find remote ref master)"; exit 2 "goal-tree NOT rebuilt"; exit 1 "pages rebuilt: 3 of 4", "goals NOT rebuilt (exit 2) … docs/features.md, docs/goal-threads.md, docs/backlog-page.json or scripts/gen-backlog-page.py is missing", the backlog and features pages in the page root and the goal tree under the home folder; "not linked, no such page in <page root>: goals, goal-tree" |
| F27 | W | Three shipped scripts call the asks reader | `grep -c "check-ask-store" scripts/*.py`, lines above zero | goal-tree.py 10, backlog_status.py 8, gen-work-lines.py 2; fixture_git.py 1, a comment |
| F28 | C | In a clone of this repository the plain command refuses and names the runner; the runner builds the page under the scratch home; `--print` then prints the tree. The clone: `git clone` of a local bare repository whose `master` is `a236ae750`; `env -i` with a scratch `HOME` and `TMPDIR`, the stand-in of §1 first on `PATH`, no `EXPLAINER_SERVE_ROOT` | `python3 scripts/goal-tree.py`; `python3 scripts/regen-pages.py --page goal-tree`; `find <home> -newer <start>`; `grep -c` over the page for `href="/work-lines-archive` and `regen-pages`; `git status --short`; `python3 scripts/goal-tree.py --print`; `stat` of the real `~/explainers/goal-tree.html`, the main checkout's log and lock, before and after | exit 2 "CANNOT RUN — the served page <home>/explainers/goal-tree.html is built only from a fresh origin/master: run `python3 scripts/regen-pages.py --page goal-tree`"; exit 0: "serve copy moved to origin/master a236ae75076a", "snapshot logged", "goal tree page -> <home>/explainers/goal-tree.html", "WITHOUT the Ask tray", "goal-tree built from origin/master a236ae75076a"; newer than the start: `goal-tree.html` (156,833 bytes) and `goal-tree.fragment.html`; 1 and 1, the second in the line "python3 scripts/regen-pages.py --page goal-tree"; status empty, the clone's `.claude` gains the log and the lock, both ignored; a copy of the project (119 MB) under `<home>/.cache`; `--print` exit 0, "NEEDS YOU — nothing waits on you" and the tree; the stand-in was asked `pr list` twice and `repo view` once; the three real files unchanged |
| F29 | C | After F28's snapshot, with a `gh` that exits 4, the page is written from that snapshot and says so. The state report prints both lines about the nightly run | `python3 scripts/goal-tree.py --out o.html` with a stand-in `gh` that exits 4; `grep` the page; `python3 scripts/session-state.py` with the stand-in of §1 | exit 2 "CANNOT RUN — the snapshot was NOT logged: gh: gh pr list: exited 4", "goal tree page -> o.html"; the page holds "The live read at 2026-12-29 03:31 could NOT run, so it was not logged … The tree below is the newest COMPLETE snapshot."; "SWEEP-RED ISSUES: CANNOT READ — gh exited 1", "FULL SWEEP: CANNOT VERIFY — gh exited 1" |
| F30 | W | What each missing input leaves, with and without an earlier complete snapshot | for each of nine inputs, two new worlds; in the second, `gt --out first.html` first (exit 0); then take the input away and `gt --out x.html`; `grep` `x.html` for "could NOT run" and "newest COMPLETE snapshot". The nine: the threads file, the features file, the backlog file, `docs/asks/` moved away, `origin` renamed, a `gh` that exits 4, a heading `## GOAL nope`, a prose line under a goal, `not json` in the ledger. Then `gt --out` twice in a world with no ledger and no answers file | with none: no `x.html`, all nine. After a snapshot: `x.html` written and holding both phrases for the backlog file, `docs/asks/`, `origin`, the `gh` and the ledger line; no `x.html` for the threads file, the features file, the heading and the prose line. Codes and words as [F6][F7][F8][F12][F23]; no traceback. Twice: exit 0 both; the second page does not hold "could NOT run" |
| F31 | W | In a world on `main`, closing a ledger entry cannot check its thread. `--print-out` is no flag of the goal tree | a world made with `git init -b main`; `run python3 scripts/session-state.py --add u1 "w" "d" --goal welcome-screen --thread "fix · backlog #1 · the first thread" --after none --done-when none`; `run python3 scripts/session-state.py --done u1`; the same two in a world on `master`; `gt --print-out` | `main`: "ledger: added u1"; "⚠ thread NOT CHECKED — origin/master:docs/goal-threads.md could not be read (exit 128: fatal: invalid object name 'origin/master'.)", "ledger: removed u1", exit 0. `master`: "ledger: added u1", "ledger: removed u1". `--print-out`: exit 2 "unrecognized arguments: --print-out". The page of the `master` world holds the word `master` once, "(master <sha>)" |
| F32 | W | A refusal that writes no page leaves an older page at that path as it was. A wrong answers file is no refusal. An earlier page holds the snapshot's threads. Closing an entry says nothing when its thread is found | `gt --out p.html`; take the threads file away, or the features file, or add `## GOAL nope`, or a prose line; `gt --out p.html`; `shasum` and `stat` before and after. `not json`, `[]`, `{"a": 1}`, `{"answers": "x"}` in `docs/goal-tree-answers.json`, each with no snapshot and after one; `gt --out x.html`. `gt --out p.html`; append `- fix · backlog #2 · the second thread`; take away each of the five "earlier" inputs of [F30]; `gt --out p.html`; `grep -c`. In a world on `master`: `session-state.py --add` then `--done`, for a thread of the committed file and for one that is not in it | same hash and time, four of four, exits 2, 2, 1, 1; the page says "Built <time> · newest snapshot <time>". Answers: exit 0, eight of eight, "⚠  goal tree: answers NOT shown — …", a new page that holds "Answers to questions asked here are NOT shown" and no "could NOT run". Earlier: exit 2, five of five, the page newer, holds "the first thread", not "the second thread", and both phrases. `--done`: "ledger: removed u1" alone; then "⚠ this entry's thread is on NO tracked goal on origin/master — the goal tree drops it now", "ledger: removed u2", exit 0 both |

**Closure, and cut C.** Wave 1's spec measured the original claim for cut C false and moved the cut here. It
was two edges. The backlog edge is no longer an edge to cut: the backlog page has been in the subset since
wave 2 (READ, the map). The asks edge is real: three scripts name `check-ask-store.py` [F27]. Cutting it would
need the name gone from all three, would save one component argued at 0.5 hours, and would remove one of the
tree's sources of what waits on the owner [F21]. No edge is cut in this draft; question 2 puts it to the owner.

## 4. Risks

- **Real GitHub is untested.** A stand-in answered for `gh` wherever a page was built. The first use in the
  next project is the first real test. Cost if wrong: a page that does not build there, seen at once.
- **Cut 1 loosens a rule for new projects only.** Here the served page is built with the remote's copy of the
  scripts [F28]. In a project with no runner it will be built by the scripts in the working folder (question 1).
- **Cut 1 moves our own page.** The goal tree joins the pages written under the page root, as the backlog and
  features pages did in waves 2 and 3. P8 (b) holds it.
- **Cut 3 touches a rule three scripts share.** An absent record file means "every row is old-style" today
  [F13]. Changing that must not change what our own backlog shows. P8 does not cover the backlog page; the plan
  adds a case.
- **Cut 5 is the widest.** `master` is on 89 lines of `goal-tree.py` and 18 of `session-state.py` above their
  suites; 37 and 6 of them hold `origin/master` [F19]. Some are words shown to a person and some are git
  arguments. The cut is argued at 2.0 hours on those counts, and no line has been changed to test that.
- **After a refusal the browser may still show a page.** Where the table says "earlier", the page says it is the
  older one. Where it says "none", the page built before is still served, and nothing on it says a later run was refused.
- **The priced range is wide** because wave 3's ratios are lower bounds and waves 1 and 2 are reconstructed.

## 5. Carried to the plan

1. Where the conventions page of part K lives, and whether an existing shipped file should hold it.
2. How the page root is found by `goal-tree.py`: use what the features page uses, not a second rule.
3. The exact home of the fix for cut 3, after reading every caller of `_initial_pending`.
4. Whether `check-ask-store.py` run plain should ask for our frozen record in a new project [F18]. It is not
   on the path that builds the page.
5. The effect of a correct answers file on the page (NOT VERIFIED here; a wrong one is [F32]).
6. How the case of P4 (d) makes the earlier complete snapshot in the world.
7. How `session-state.py` knows that the nightly run exists (P10), from something the project holds.
8. How the instrument builds the clone of P8 (b) and (c) so that no run writes the real home folder; [F28]
   names what the runner writes: the home folder, the temp folder, and the clone's own `.claude/`.
9. How the branch is read when the remote's default branch is not recorded locally (cut 5).

## 6. Questions for the owner

**Question 1. How is the served page built where there is no runner?** (structural)

| | Today | A | B | C |
|---|---|---|---|---|
| What the owner types in the next project | the plain command refuses [F5]; `--out <path>` builds [F8]; `--print` and `--agenda` answer after a snapshot [F6] | `python3 scripts/regen-pages.py --page goal-tree` | `python3 scripts/goal-tree.py` | `python3 scripts/goal-tree.py --out <path>` |
| What ships past this wave's 24 components | | 4 more: the runner, the goals page generator, two hooks [F3]; argued 3.0 h or 4.5 h (below) | none | none |
| What the owner gets | | the scripts and the tracked files (threads, features, backlog, asks, answers) are the remote's copy; the ledger, the goal-tree log and `.claude/plans/` are read live from the main checkout, so work declared in the ledger shows before it merges (READ: `regen-pages.py`, "Live state is NOT in git", and `goal-tree.py`, the reads through `main_checkout`); the Refresh button has a runner (NOT RUN) | the page, built by the working folder's scripts and files | the same, at a path the owner must know |
| What it still needs | | all of cut 1 but its last part: run in a world the runner writes the page under the home folder, not the page root [F25]. Cuts 2 to 8 unchanged. In neither figure: the runner's own 72 lines of `master` [F19][F26], and a goals page that does not build [F26] | cut 1 | cut 1 without the page root |
| What is given up | | waves 5 and 6 are pulled forward; a copy of the project under the home folder [F25] | in a new project the page also shows uncommitted edits of the scripts and tracked files | the owner must know the page root |

**The two prices of A's four components** (READ, `docs/marketplace/inventory.json`; sums INFERRED). H4 says a
component pays its public bar when that bar is within 1 h of its next-project bar, and its list then names the
`hook-regen-*` hooks; for `hook-regen-backlog-page` the two bars are 2.0 h and 0.5 h, 1.5 h apart, so the rule
and the list disagree for this one hook. This spec does not settle that.

| | Runner | Goals page generator | `hook-regen-backlog-page` | `hook-regen-goals-page` | Sum | A minus B (A saves 0.5 h of cut 1) | Priced (×1.67 to ×2.11) |
|---|---|---|---|---|---|---|---|
| By H4's rule | 1.0 | 1.0 | 0.5 | 0.5 | 3.0 h | 2.5 h | 4 to 5 hours |
| By H4's list | 1.0 | 1.0 | 2.0 | 0.5 | 4.5 h | 4.0 h | 7 to 8 hours |

Recommended: **B**. Run in a world, the runner does build the page [F25], so A is possible. But it saves only
the last part of cut 1, about 0.5 of its 2.0 hours (INFERRED), and adds 3.0 or 4.5 argued hours and two
unpriced pieces of work. A costs more than B under both prices. Here nothing changes under B, because the
runner is registered.

A would also decide question 3 in part: it ships the goals page generator, so the component of question 3's
answer B comes with it. It does not give a working `/goals` page: that page did not build in the world [F26].

**Question 2. Cut C: does the goal tree ship with the asks reader?** (structural)

| | A | B |
|---|---|---|
| What ships | `check-ask-store.py` ships; the tree reads `docs/asks/` | the three scripts stop naming it [F27]; the tree reads asks only "when installed" |
| What the owner sees | asks appear under "needs you" from day one [F21] | no asks on the tree until a later wave |
| Cost | 0 hours | about 1.5 argued hours (INFERRED, three scripts) to save one 0.5-hour component |

Recommended: **A**. The owner tied cut C to this wave; measured today, cutting costs more than it saves.

**Question 3. The goals page: its own wave, or with this one?** (transitional)

| | A | B |
|---|---|---|
| What ships now | the goal tree only, as the approved queue says | the goal tree and the goals page |
| What the owner sees | goal names on both pages are plain text where they would link to `/goals` | those links work |
| Cost | 0 | one more component [F4], argued 1.0 h in 2026-11 (READ, the inventory); run once in a world, its page did not build, for want of a file the world lacks [F26] |

Recommended: **A**. The one run of the generator in a world failed, and wave 3 showed that the unmeasured part
is where the hours go. Its spec can be short, since its one other component ships here.

**Decided earlier or obvious, so cited and not asked.** The subset holds the earlier waves (wave 3, question
5a, answer A). One page root per project (wave 1, question 4, answer A). One instrument, by wave (wave 2,
question 8, answer A). The bar is the next project and nothing is published (H4). The tree ships as is, with
`gh` and a remote required (H4, question 4). A project on `main` must work (cut 5): no page at all is not a
convention to document. Suites in a new project are not claimed in this spec, as in wave 3's page spec.
