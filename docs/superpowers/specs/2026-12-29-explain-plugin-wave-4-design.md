# Explain-plugin wave 4 — the goal tree, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** DRAFT, not reviewed, not approved by the owner. Nothing is implemented. Open decisions are the
three questions of §6.

**What the figures rest on.** A statement about how the code behaves today is a row of §3, cited as `[F9]`.
Each row was run on 2026-12-29 at commit `91cac8fc2` and carries its command. A statement marked READ was read
in the named file and not run. A statement marked INFERRED is arithmetic or reasoning over rows. A statement
marked NOT VERIFIED was not checked. All else says what a person will observe after the wave, or what is decided.

## In plain words

Waves 1 to 3 shipped the explain pages, the backlog page and the features page. This wave ships the **goal
tree**: the page `/goal-tree` and the command that prints it. The tree shows every piece of work in flight,
hung under the goal it serves, and what waits on the owner.

- **The world** is an empty folder with its own git history that holds only the shipped files. §1 defines it.
- **The subset** is the list of components a wave ships, in `docs/marketplace/components.json`.
- **The page root** is the folder a project's pages are served from (wave 1, question 4, answer A).
- **The runner** is `scripts/regen-pages.py`. It rebuilds our served pages. It is not shipped [F3].
- **The threads file** is `docs/goal-threads.md`: the hand-written list of work under each goal.

Today the goal tree cannot be built as a served page in a new project at all [F5]. With a hand-given output
path it builds, and the tree itself is right [F10], but the page carries words and links of this repository
[F11], shows no question box [F10], and misses a backlog row that waits on the owner [F13].

| # | In a new project today | After this spec is built | Files | Argued hours |
|---|---|---|---|---|
| 1 | The plain command refuses and names the runner, which is not shipped [F5] | The plain command builds the page into the page root | `goal-tree.py`, `explainer-serve.py` | 1.5 |
| 2 | The first page has no question box [F10] | It has one, taken from the shipped seed page, as wave 3 did for the features page | `goal-tree.py` | 0.5 |
| 3 | A backlog row with status `needs-you` is not listed as waiting [F13] | It is listed | `backlog_vocab.py` or its caller | 1.0 |
| 4 | The page names our runner, our retired archive page, our backlog row and a `/goals` page that is absent [F11] | It names only what exists in the project | `goal-tree.py` | 1.0 |
| 5 | A project whose main branch is `main` gets no page [F9] | The branch is read from the remote, not written in the script | `goal-tree.py`, `session-state.py` | 1.5 |
| 6 | No template for the threads file; the refusal says only that the file does not exist [F6] | A shipped template, and a refusal that names it | new template, `goal-tree.py` | 1.0 |
| 7 | The `/goal-tree` command file is in no component and calls the runner and port 7391 [F20] | It is shipped and calls only shipped files | `.claude/commands/goal-tree.md`, the map | 0.5 |
| 8 | The state report prints two lines about our own nightly run that can never be answered [F17] | Those lines appear only where that run exists | `session-state.py` | 0.5 |

**Bounds.** Nothing is published. The owner's bar is "my next project" (inventory plan, question H4, answered
2026-11-23). The goal tree ships as it is: it needs `git`, a remote named `origin`, and a logged-in `gh`
[F7][F8]. Making the ledger and GitHub parts optional was offered and not chosen, so this spec does not do it.
It documents what a project must have instead (§2, part K).

## 1. Goal, and what "done" means

**Goal.** In the world, one command builds the goal tree page, the page is right for that world, it is served
beside the features page, and every missing input is refused in words that say what to do.

**Done** is the eight items below. An item FAILS IF any of its lettered observations is false. Each becomes a
case of `scripts/check-explain-waves.py --wave 4`, as waves 1 to 3 did (wave 2, question 8, answer A).

**P1. The subset is closed.**
(a) `components.json` has a subset `explain-wave-4` that holds every component of `explain-wave-3`.
(b) `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-4` exits 0 and prints `0 gaps`.
(c) CI runs that command.
Before: the goal tree reaches ten components outside wave 3 and the command exits 1 [F1]. A trial subset of 24 closes [F2].

**P2. One command builds the page.**
(a) In the world, `python3 scripts/goal-tree.py` exits 0.
(b) It writes `goal-tree.html` in the page root and nothing under the home folder.
(c) Its output names no script that is absent from the world.
(d) In this repository, where the runner is registered, the same plain command still refuses (backlog #610 keeps its rule here).
Before: exit 2, and the message names `regen-pages.py` [F5].

**P3. The page is right for the world.**
(a) Each of the template's four nodes has an element with id `goal-<slug>`.
(b) The thread written in the threads file appears under its goal and under no other.
(c) The template backlog's `needs-you` row and one ask file placed in `docs/asks/` are both listed as waiting on the owner; with neither present the page says nothing waits.
(d) The page text holds none of: `regen-pages`, `work-lines-archive`, `backlog #389`, `7391`.
(e) Every link on the page either answers 200 from a server on the page root or is not a link.
Before: (a) and (b) hold [F10]; (c) fails for the backlog row [F13]; (d) and (e) fail [F11].

**P4. Each missing input is refused in plain words.** For each row of the table in §2 "What a project must
have": (a) the exit code is the one the table states; (b) the message names the file or the step that is
missing; (c) no traceback is printed; (d) the message names no script absent from the world.
Before: (a) to (c) hold for every row run [F6]–[F9][F12]; (d) fails for the plain command [F5]; the `main`
branch row fails outright [F9].

**P5. The page is served, with its question box.**
(a) A server on the page root answers 200 for `/goal-tree`.
(b) The first page built in a world with no other page holds the question box.
(c) The page's own "what changed since" request answers 200 with JSON.
Before: (a) and (c) hold when the page is copied in by hand [F15]; (b) fails [F10].

**P6. The features page's links reach their nodes.** After both pages are built in the world, each
`/goal-tree#goal-<slug>` link on the features page names an id that the goal tree page holds.
Before: true by hand in one world, 4 of 4 links, 0 dangling [F14]. Wave 3 left this unclaimed (its question 4,
answer A, and the "not claimed" line of its item P5). This item claims it.

**P7. The command is shipped.**
(a) `.claude/commands/goal-tree.md` is a file of a component of the subset.
(b) Its text names no script outside the subset and no port number.
Before: neither [F20].

**P8. Nothing changes for us.**
(a) `python3 scripts/goal-tree.py --self-test` passes here with at least 1127 cases [F16].
(b) The page our runner builds here still holds our archive link and our refresh line.
Before: 1127 of 1127 [F16].

**Not claimed.** The suites of the ten new components passing in a new project: five of ten fail there today
[F16], for reasons that are about our own files, and wave 3 moved the same matter to its own spec. Real
GitHub: every run here used a stand-in `gh` [F8]. A real browser. The agent watchdog doing its job in a new
project [F18]. The `/goals` page (§6, question 3). The Refresh button on the page: it answers 400 with no
runner (wave 3, fact F67), and auto-rebuild is the last wave of the approved queue.

**The world.** A new folder, `git init`, holding: every file of every component of `explain-wave-4`; the
shipped backlog and features templates copied to `docs/backlog.md` and `docs/features.md`; the threads
template copied to `docs/goal-threads.md`; an empty tracked `docs/asks/`; one commit; a local bare
repository as `origin`; a stand-in `gh` first on `PATH` that answers `pr list` with `[]` and `repo view` with
a name; a scratch home folder; no token of the real account. Its trial server uses its own port and is stopped
by the run.

## 2. Scope and hours

**Which wave this is.** Settled from sources, not asked. The approved queue is the answer to question H4 of the
inventory plan (2026-11-23) and section 3 of the explainer `2026-11-23-brief-publishable-components`: wave 4
is the goal tree, wave 5 the goals page, wave 6 auto-rebuild (READ). The wave 3 page spec says both pages are
wave 4 (its lines 25 and 227). That is a slip in that spec, and this spec follows the queue. One real choice is
left and is question 3.

| Part | What | Argued hours |
|---|---|---|
| A | Subset `explain-wave-4` in the map, its closure in CI, map entries for the command file and the threads template | 0.5 |
| B–I | Cuts 1 to 8 of the table above | 7.5 |
| J | Wave 4 cases in `check-explain-waves.py`, the world builder with a stand-in `gh` and a bare origin, the acceptance record | 3.0 |
| K | One page of conventions: what a project must have (the table below), and how the ledger and threads file are written | 0.5 |
| | **Total argued** | **11.5** |

**Priced from measured ratios** (INFERRED from `docs/marketplace/spend-log.md`, READ). Measured agent minutes
over priced minutes: waves 1 and 2 pooled 2.11; wave 3 page 0.81 for cuts and 0.68 for component work; wave 3
checkers 1.29 and 2.37. The four lines summed: 5,474 measured over 3,285 priced, 1.67. With the coordinator's
estimated minutes for wave 3 added: 1.85. The wave 3 figures are lower bounds, because the coordinator wrote
the folds. So 11.5 argued hours is priced at **19 to 24 hours** (×1.67 to ×2.11). The 2026-11 inventory
argued 5.75 hours for the same ten components [F1]; that figure is not used.

**What a project must have, and what it sees without it** (all RUN in a world [F6]–[F12]):

| The project lacks | What happens today | After this wave |
|---|---|---|
| `docs/goal-threads.md` | exit 2, "does not exist" | exit 2, and names the template |
| `docs/features.md` or `docs/backlog.md` | exit 2, names the file | same |
| `docs/asks/` | exit 2, "docs/asks/ is missing" | same |
| a remote `origin` | exit 2, "git fetch origin exited 128" | same |
| a logged-in `gh` | exit 2, "gh pr list exited 4", no page | same (owner decision) |
| a branch named `master` | exit 2, no page | builds |
| the ledger `.claude/inflight.jsonl` | builds, exit 0 | same |
| `docs/goal-tree-answers.json` | builds, exit 0 | same |
| a goal heading that is no node of the features file | exit 1, names the line | same |
| a line in the threads file that is not a thread | exit 1, names the line | same |
| a readable ledger line | exit 2, and a page is still written from the older snapshot | same; §4 |

**Out of scope.** The goals page (question 3). The runner and the hooks (wave 6). The suites of the new
components in a new project. Making `gh`, the remote or the ledger optional (owner decision). The `/agenda`
command file: `goal-tree.py --agenda` works in the world [F6], and where the command file lives is NOT
VERIFIED. The ask-writing skill: it is one more component past this subset [F4] and asks can be written by hand.

**Staging.** Part A first, so closure is in CI before any cut. Cut 1 before part J, since every case needs the
plain command. Cuts 2 to 8 touch `goal-tree.py` in different functions and can be built in any order, one at a time.

## 3. Facts

`$W` is a world built as §1 says, by a scratch builder, from a trial subset of wave 3 plus the ten components
of [F1]. `run` is a wrapper that enters `$W`, sets a scratch home, removes the account's tokens and, where the
row says "stand-in", puts the stand-in `gh` first on `PATH`. R rows ran in this repository, W rows in a world.

| Id | In | What is true | Command | Output |
|---|---|---|---|---|
| F1 | R | The goal tree reaches ten components outside wave 3; wave 3 itself is 14 components | `check-shipping-sets.py --component-closure docs/marketplace/components.json goal-tree --subset explain-wave-3` | exit 1; outside: agent-watchdog, backlog-status, check-dashboard-entry, check-goal-status, check-reference-namespace, gen-status-ask-page, gen-work-lines, goal-tree, session-state, suite-stop; "21 components, 13.25 h next-project" |
| F2 | R | Wave 3 plus those ten closes | same tool, `--closure` on a scratch copy of the map with a subset of 24 | "0 gaps", exit 0; 3 hand-offs by working folder, 3 external reads |
| F3 | R | The runner reaches far more (wave 3, fact F73: 26 components, 17 outside wave 2) | READ, wave 3 page spec | not re-run |
| F4 | R | The goals page generator adds one component past F1's ten; the ask-writing skill adds one | `--component-closure … gen-goals-page` and `… skill-dashboard`, both `--subset explain-wave-3` | outside: check-goal-status, gen-goals-page; and F1's ten plus skill-dashboard (11 outside) |
| F5 | W | The plain command refuses and names the runner; the path it names is under the home folder, not the page root | `run python3 scripts/goal-tree.py` | exit 2: "CANNOT RUN — the served page <home>/explainers/goal-tree.html is built only from a fresh origin/master: run `python3 scripts/regen-pages.py --page goal-tree`" |
| F6 | W | No threads file: refused. `--print` with no snapshot: refused. `--agenda` after a snapshot: answers | `… --out o.html`; `… --print`; `… --agenda` | exit 2 "docs/goal-threads.md does not exist"; exit 2 "no snapshot to print"; "AGENDA — none recorded", exit 0 |
| F7 | W | With a threads file but no asks folder, no remote and no login, each is named and no page is written | `… --out o.html` | exit 2; "docs/asks/ is missing"; "git fetch origin exited 128"; "gh pr list exited 4"; "no complete snapshot, so no page was rendered" |
| F8 | W | With all but a login, only the `gh` line is left; with the stand-in the page is built | same, real `gh` then stand-in | exit 2, one line; then exit 0, a 23 KB page |
| F9 | W | A world whose branch is `main` gets no page | same, stand-in | exit 2: "couldn't find remote ref refs/heads/master" |
| F10 | W | The built tree is right: the goal with its thread, the other nodes quiet, four `goal-<slug>` ids. The page has no question box | read `o.html` | thread `backlog #1` under `welcome-screen`; warning "no explainer directory" printed and shown on the page |
| F11 | W | The page carries our words | `grep` over `o.html` | "To refresh: python3 scripts/regen-pages.py --page goal-tree"; a link to `/work-lines-archive` with text naming backlog #389; links to `/goals#goal-…`; "no .claude/plans/ in the main checkout" |
| F12 | W | No features file, no backlog file, a wrong goal name, a prose line: each refused by name | four runs | exit 2 "docs/features.md cannot be read"; exit 2 "docs/backlog.md NOT READ"; exit 1 "names no node of docs/features.md"; exit 1 "MALFORMED — line 4" |
| F13 | W | The template backlog's `needs-you` row is not listed. It is listed once a file `scripts/backlog-status-migration.json` with an empty `pending` exists. That file is in no component | `… --print` without, then with, the file | "waiting until picked: nothing"; then "waiting until picked: 1 … backlog #3". Cause READ: `backlog_vocab.py`, `_initial_pending` returns every row when the file is absent |
| F14 | W | With the goal tree page in the page root, the features page links each node to it and each id exists | build both, compare links with ids | 4 links, 4 ids, 0 dangling; "not linked, no such page: backlog-table, goals" |
| F15 | W | A trial server on port 7424 serves the page and its "since" request | `curl` | `/goal-tree` 200; `/goal-tree/since` 403 without the page's header, 200 with it. Server stopped; port checked free |
| F16 | R, W | Suites: here the goal tree passes. In the world five of ten fail | `--self-test` on each | here 1127/1127. World: goal-tree 283/290 then stops on a missing fixture; session-state stops on a missing settings file; agent-watchdog 168/170; check-ask-store 25/26; backlog_status 105/106; the other five pass |
| F17 | W | The state report prints lines about our nightly run | `run python3 scripts/session-state.py` | "SWEEP-RED ISSUES: CANNOT READ", "FULL SWEEP: CANNOT VERIFY", exit 0 |
| F18 | W | The other new scripts, run plain: none shows a traceback | each with no argument | agent-watchdog exit 2 usage; gen-work-lines exit 2 "RETIRED"; check-ask-store exit 1, wants our frozen record `docs/dashboard-entries.md`; check-goal-status exit 2 "no spec or plan documents" |
| F19 | R | `master` is written in the shipped scripts | count of lines before each suite | goal-tree.py 30 lines, session-state.py 7, check-reference-namespace.py 3, backlog_status.py 2 |
| F20 | R | The command file is in no component; it calls the runner and names port 7391 | READ `.claude/commands/goal-tree.md`; search of the map | no component lists it |
| F21 | W | A ledger entry and an ask file are both read | add one of each, `… --print` | "in flight by its goal field (ledger…)"; "NEEDS YOU — blocking now: 1 … [asks]" |

**Closure, and cut C.** Wave 1's spec measured the original claim for cut C false and moved the cut here. It
was two edges. The backlog edge is no longer an edge to cut: the backlog page has been in the subset since
wave 2 (READ, the map). The asks edge is real: three files name `check-ask-store.py` (`goal-tree.py`,
`gen-work-lines.py`, `backlog_status.py`; RUN, a scan of loads). Cutting it would need the name gone from all
three, would save one component argued at 0.5 hours, and would remove one of the tree's sources of what waits
on the owner [F21]. No edge is cut in this draft; question 2 puts it to the owner.

## 4. Risks

- **Real GitHub is untested.** A stand-in answered for `gh` in every run. The first use in the next project is
  the first real test. Cost if wrong: a page that does not build there, seen at once.
- **Cut 1 loosens a rule for new projects only.** Here the served page is built from the remote's copy of the
  scripts. In a project with no runner it will be built by the scripts in the working folder (question 1).
- **Cut 3 touches a rule three scripts share.** An absent record file means "every row is old-style" today.
  Changing that must not change what our own backlog shows. P8 does not cover the backlog page; the plan adds a
  case.
- **Cut 5 is the widest.** `master` appears on 30 lines of `goal-tree.py` before its suite [F19]. Some are
  words shown to a person and some are git arguments.
- **A broken ledger line still leaves a page** [§2 table]. Whether that page says it is old is NOT VERIFIED.
- **The priced range is wide** because wave 3's ratios are lower bounds and waves 1 and 2 are reconstructed.

## 5. Carried to the plan

1. Where the conventions page of part K lives, and whether an existing shipped file should hold it.
2. How the page root is found by `goal-tree.py`: use what the features page uses, not a second rule.
3. The exact home of the fix for cut 3, after reading every caller of `_initial_pending`.
4. Whether `check-ask-store.py` run plain should ask for our frozen record in a new project [F18]. It is not
   on the path that builds the page.
5. The effect of an answers file on the page (NOT VERIFIED here).
6. A case for the corrupt-ledger page (§4).

## 6. Questions for the owner

**Question 1. How is the served page built where there is no runner?** (structural)

| | Today | A | B | C |
|---|---|---|---|---|
| What the owner types in the next project | nothing works without `--out` | installs the runner too | `python3 scripts/goal-tree.py` | `python3 scripts/goal-tree.py --out <path>` |
| What ships | | 14 more components, argued 8.75 h (wave 3, fact F85) | no more components | no more components |
| What is given up | | wave 6 is pulled forward | in a new project the page is built by the working folder's scripts | the owner must know the page root |

Recommended: **B**. It costs the 1.5 hours of cut 1. Here nothing changes, because the runner is registered.

**Question 2. Cut C: does the goal tree ship with the asks reader?** (structural)

| | A | B |
|---|---|---|
| What ships | `check-ask-store.py` ships; the tree reads `docs/asks/` | the three files stop naming it; the tree reads asks only "when installed" |
| What the owner sees | asks appear under "needs you" from day one | no asks on the tree until a later wave |
| Cost | 0 hours | about 1.5 argued hours (INFERRED, three files) to save one 0.5-hour component |

Recommended: **A**. The owner tied cut C to this wave; measured today, cutting costs more than it saves.

**Question 3. The goals page: its own wave, or with this one?** (transitional)

| | A | B |
|---|---|---|
| What ships now | the goal tree only, as the approved queue says | the goal tree and the goals page |
| What the owner sees | goal names on both pages are plain text where they would link to `/goals` | those links work |
| Cost | 0 | one more component [F4], argued 1.0 h in 2026-11; nothing about it has been run in a world |

Recommended: **A**. The generator is unmeasured in a new project, and wave 3 showed that the unmeasured part is
where the hours go. Its spec can be short, since its one other component ships here.

**Decided earlier or obvious, so cited and not asked.** The subset holds the earlier waves (wave 3, question
5a, answer A). One page root per project (wave 1, question 4, answer A). One instrument, by wave (wave 2,
question 8, answer A). The bar is the next project and nothing is published (H4). The tree ships as is, with
`gh` and a remote required (H4, question 4). A project on `main` must work (cut 5): no page at all is not a
convention to document. Suites in a new project are not claimed in this spec, as in wave 3's page spec.
