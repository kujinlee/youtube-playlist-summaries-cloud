# Explain-plugin wave 3 — the features page, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** 🟡 DRAFT — written 2026-12-24 for the owner to approve. Nothing is implemented. No review round has
run. Every open decision is a question in §8, each with a recommended answer, its cost, and whether it is
structural or transitional. Figures were measured at commit `f828b3cd5` (wave 2 built up to its Task 15); §9 gives
the command behind each one. The plan for this wave may not be written until wave 2's acceptance record exists
(wave-2 spec §7; restated in §6 here).

## In plain words

Wave 1 shipped the explainer page and its Ask tray. Wave 2 shipped the backlog page. Wave 3 ships the
**features page**: one page that shows a project's feature tree, and under each feature its open backlog rows,
decisions, specs and recent changes. It also ships the two checkers the page is built from, `check-features` and
`check-anchors`.

**Measured first, the wave is small.** The three components reach nothing that waves 1 and 2 have not already
shipped. Declaring the wave-3 set is one line, and the closure check already passes on it. What is left is five
cuts, each a place where one of the three still assumes it is running in this repository:

| # | Today, in a new project | After wave 3 |
|---|---|---|
| J | the page is written to `~/explainers`, ignoring the project's page root | it follows the one page-root rule wave 2 uses |
| K | no `docs/features.md`: "CANNOT RUN — … is missing", and nothing says what to write | the refusal names a shipped template to copy |
| L | `check-features` refuses unless two goal-tree files exist (the goal tree is wave 4) | with no goal tree, those two checks have nothing to check |
| M | the page links every feature to two pages that do not exist yet (`/goals`, `/goal-tree`) | a link is drawn only when its page exists |
| N | the suites of all three read this repository's own files and crash or fail without them | each suite builds its own fixtures; a case that needs a real file says NOT RUN by name |

**What is cut from the wave.** `check-anchors` ships as a library only (§8 Q1): its own audit is hard-wired to
this repository (a floor of 22 documents, a cut-off date, two fixed directories) and cannot pass in a new project.
Making it configurable is real work that no second project has asked for. The hook that rebuilds the page on every
edit stays in wave 6.

## 1. Why this is a spec and not a plan

The steering page prices wave 3 at 1.5 hours for two components and treats it as packaging. Measuring found five
behaviours a new project would hit (§4), two of which are decisions and not mechanical work: what `check-anchors`
is to a stranger (Q1) and what `check-features` does when a project has no goal tree (Q2). Those belong to the
owner. Everything else carries decisions the owner already made for waves 1 and 2.

## 2. Goal, and what "done" means

**Goal.** In a repository that has only the wave-1, wave-2 and wave-3 sets installed, a person writes a feature
tree from the shipped template, runs one command, and gets the features page with a working Ask tray, served by
the wave-1 server. Nothing on the page describes this repository, and no link on it is dead.

**Done** is the following observations, each made by the wave instrument (`scripts/check-explain-waves.py
--wave 3`, wave-2 Q8-A) on the merged tree. Each names what makes it FAIL.

1. **The set is closed.** `check-shipping-sets.py --closure <sets> <map> --subset explain-wave-3` prints `0 gaps`
   and exits 0. The subset is cumulative: wave 2's eleven components plus `gen-features-page`, `check-features`
   and `check-anchors`. FAILS IF the command exits non-zero, prints any `gap:` or `REFUSED:` line, or the CI step
   that runs it is absent. *Present state: green on a simulated subset (§4 finding 1).*
2. **A fresh repository builds the page.** In a staged world holding only the shipped files, a backlog from the
   shipped backlog template and a feature tree from the shipped features template, `gen-features-page.py` exits 0
   and `features.html` exists under that world's page root. FAILS IF the exit code is not 0, or the page is
   written anywhere else. *Present state: red — exit 0, but the page lands in `$HOME/explainers` (finding 3).*
3. **The first run is a named refusal.** In the same world with no `docs/features.md`, the generator exits 2 and
   its message names the template file and the one command to copy it. FAILS IF the message does not name a file
   that exists in the shipped set, or the exit code is 0. *Present state: red — the message names no template.*
4. **The page has a working tray.** The page of item 2, fetched from the wave-1 server, is loaded in a browser
   by the wave-2 tray driver; a question typed in the tray is written to that world's question file. FAILS IF
   the question file does not gain the line. *Present state: the tray markup is present (finding 3); the round
   trip is not measured.*
5. **No link is dead.** Every `href` on the page of item 2 that starts with `/` answers 200 from the server of
   item 4. FAILS IF any answers otherwise. *Present state: red — six links on a three-feature page point at
   `/goals` and `/goal-tree`, which wave 4 ships (finding 5).*
6. **The tree checker runs with no goal tree.** In the world of item 2, `check-features.py` exits 0 and its
   summary counts that world's nodes. FAILS IF it exits non-zero, or names a file under `docs/` that the world
   does not hold. *Present state: red — exit 2 twice over, for `docs/goal-threads.md` and
   `docs/goal-tree-answers.json` (finding 4).*
7. **A broken tree is still refused.** In the world of item 2 with one backlog area claimed by two nodes,
   `check-features.py` exits 1 and names the area. With a `docs/goal-threads.md` that names a node the tree does
   not have, it exits 1 and names the slug. FAILS IF either exits 0. This is the guard that cut L did not loosen
   the checker.
8. **Each suite answers for itself.** In a world holding only the shipped files, each of the three `--self-test`
   runs exits 0 or 4; exit 4 prints every case it did not run, by name (wave-1 Q8-A). FAILS IF any suite exits
   with a traceback, exits 1, or exits 4 without naming a case. *Present state: red for all three (finding 6).*
9. **Nothing of this repository is on the page.** The page of item 2 is built twice, from two feature trees that
   share no node name; no node name, backlog title or ADR title of the first appears in the second, and neither
   page contains any slug of this repository's `docs/features.md`. FAILS IF one does.
10. **This repository is unchanged.** Here, the three suites pass with the case counts they have at the merge
    base plus the cases this wave adds, `check-features.py` and `check-anchors.py` exit 0, and the features page
    built here is byte-equal to the one built at the merge base once the build date is masked. FAILS IF any
    differs. *Present state: green (finding 2).*

## 3. Scope

| Part | What | Argued hours |
|---|---|---|
| Set | the `explain-wave-3` subset; the wave-3 targets in the instrument, red where §2 says red | 2.0 |
| Cut J | the page root | 1.0 |
| Cut K | named refusal, `scripts/features-template.md`, the tray on a first page | 1.5 |
| Cut L | goal-tree files optional in `check-features` | 1.5 |
| Cut M | cross-view links only to pages that exist | 1.0 |
| Cut N | own fixtures for three suites | 3.5 |
| Run | `--wave 3 --acceptance`, the record, the calibration rows | 2.0 |
| | **Total** | **12.5** |

All hours are **argued**, in the inventory's unit (agent-run hours, review to the round cap included). Nothing was
run to price them. For scale: the inventory argues 2.0 h next-project for the three components
(`gen-features-page` 1.0, `check-features` 0.5, `check-anchors` 0.5) and 11.0 h public; the steering page argues
1.5 h. Both omit the work §4 found, as they did for wave 2, whose plan argued 22.5 h against the steering page's
3.0 h. The owner's H4 answer says waves 3–7 are re-priced once waves 1 and 2 are measured; that ratio does not
exist until wave 2's Task 16, so the plan, not this spec, applies it (§6).

**Out of scope.** The hook that rebuilds the page (`hook-regen-features-page`, wave 6: its closure is 27
components). The goals page and the goal tree (wave 4). Making the `check-anchors` audit configurable (Q1). The
public bar for any of the three (owner answers of 2026-11-23, 2026-12-18 and 2026-12-19: next project first).
Changing what the features page shows.

## 4. What measuring found

All in a scratch world: the wave-2 set's files plus the three new components, 14 components, with its own HOME
and page root. Commands are in §9.

1. **The wave adds exactly three components.** Each of the three reaches 10 or 11 components; set against the
   wave-2 subset, the only ones outside it are the three themselves. `check-features` and `check-anchors` import
   each other, so the three cannot be split without a code cut. A simulated cumulative subset closes with
   `0 gaps`.
2. **Here, all is green.** Suites: `gen-features-page` 80 of 80, `check-features` 132 of 132, `check-anchors`
   38 of 38. Plain runs of both checkers exit 0.
3. **The page builds, in the wrong place.** With a three-node feature tree and a template backlog, the generator
   exits 0 and the page carries the Ask tray. It is written to `$HOME/explainers/features.html`; the world's
   `EXPLAINER_SERVE_ROOT` is ignored (`scripts/gen-features-page.py:71`, `DEFAULT_OUT`). `gen-backlog-page`, in
   the same world, writes under the page root.
4. **`check-features` needs two goal-tree files.** With the tree and backlog present it exits 2 because
   `docs/goal-threads.md` cannot be read; given that file, exits 2 because `docs/goal-tree-answers.json` is
   missing; given `{"answers": []}`, exits 0. Both files belong to the goal tree, which is wave 4.
5. **Six dead links on a three-node page.** Each node heading links to `/goals#goal-<slug>` and
   `/goal-tree#goal-<slug>` (`scripts/gen-features-page.py:1189`, `xview_html`). Neither page exists in the
   world. The four `/backlog-table#…` links resolve: wave 2 built that page.
6. **No suite survives a fresh world.** With no `docs/`: `gen-features-page --self-test` dies with a traceback at
   `:1494` after 45 passing cases (it reads the real `docs/features.md`); `check-features --self-test` dies at
   `:924` (it reads the real `docs/backlog.md`); `check-anchors --self-test` passes 37 of 38 (one case reads the
   real `docs/backlog-page.json`). With a stranger's own files present, the first two still fail: four cases
   compare against this repository's tree, one looks up ADR-0010 by number (`:1908`), one looks up backlog row 381
   (`check-features.py:925`).
7. **`check-anchors` cannot pass as a command in a new project.** Its plain run exits 2 without
   `docs/backlog-page.json`, then exits 1 for want of `docs/superpowers/specs` and `…/plans`, then exits 1
   because "only 0 documents carry a valid anchor header, below the floor of 22". The floor, the cut-off date
   `2026-08-25` and the two directories are constants of this repository (`scripts/check-anchors.py`, `FLOOR`,
   `CUTOFF`, `SUBDIRS`). As a library it works: the page of finding 3 was built through it.

**Already met by wave 2's work, so not in this wave:** every component the three reach besides themselves is
shipped; `gen-backlog-page` is portable (template, page root, tray, data file); `check-anchors` reads the
per-project data file and not the generator (wave-2 cut F′); the instrument takes `--wave N`; the tray driver
exists; the features hook's cases already live in the hook's own suite (wave-1 Q1-A1).

## 5. The cuts

Each cut keeps finding 2 true: this repository's behaviour does not change (§2 item 10).

**J — page root.** The default output becomes `<page root>/features.html`, the root from `brief-compose.py`'s
`served_root` (the one rule; wave-1 Q4-A, wave-2 cut G). `--out` still wins. Red before: §2 item 2. Guard: with
`EXPLAINER_SERVE_ROOT` unset the default is still `~/explainers`.

**K — first run.** A missing `docs/features.md` stays exit 2; the message adds the template's path and the copy
command. `scripts/features-template.md` is new text: a three-node tree in the documented grammar that claims the
areas `scripts/backlog-template.md` uses, so the two templates build a page together with no edits. Red before:
§2 item 3. Guard: the instrument builds the page from the two templates untouched (§2 item 2), so the templates
cannot drift apart silently.

**L — no goal tree.** In `check-features`, an absent `docs/goal-threads.md` and an absent
`docs/goal-tree-answers.json` each mean "this project keeps no goal tree": the checks that read them have nothing
to check and say so in the summary line. A file that is present and unreadable or malformed stays CANNOT RUN.
One exception keeps the gate honest: if any node carries a `done:` line, `goal-threads.md` is required as today,
because that line is a claim only the file can check. Red before: §2 item 6. Guards: §2 item 7, and this
repository's CI gains one line asserting both files exist, so deleting one here stays loud (§7 risk 1).

**M — links.** A cross-view link is drawn only when its page exists under the page root at build time. Red
before: §2 item 5. Guard: here, where both pages exist, the page is byte-equal (§2 item 10).

**N — own fixtures.** The cases named in finding 6 either build their own world (the default; wave-1 Q7-A) or,
where the point of the case is this repository's real file, report NOT RUN by name with exit 4 when that file is
absent (wave-1 Q8-A). No case is deleted. Red before: §2 item 8. Guard: here every case still runs, so the counts
only grow.

### One concern, one mechanism

| Concern | Mechanism | What already does this |
|---|---|---|
| where a page is written | `served_root` in `scripts/brief-compose.py:90` | that function; cut J removes a second rule, adds none |
| what a new project writes first | a shipped template named by the refusal | `scripts/backlog-template.md` does it for the backlog; nothing does for the feature tree |
| whether a project keeps a goal tree | the two files' presence | nothing; today absence is an error |
| which views exist | the page file's presence under the page root | nothing; the links are unconditional |
| a suite's inputs in a fresh world | own fixtures, exit 4 naming NOT RUN cases | the wave-1 and wave-2 suites, same rule |
| is the wave met | `check-explain-waves.py --wave 3` | that script, extended; no second instrument |

## 6. Staging, and the acceptance run

Slices, in order: the set and red targets; J; K; L; M; N; the acceptance run; the record. J to N touch different
functions and may be built side by side, except that K's template must exist before the item-2 target can go
green. The acceptance run is `check-explain-waves.py --wave 3 --acceptance --world <empty dir>`, the wave-2 seam
with one more page, recorded in `docs/marketplace/wave-3-acceptance.md` with the commit it ran against.

**Order against wave 2.** Wave-2 spec §7 fails if the wave-3 plan is written while either wave-2 calibration row
is absent. So: this spec may be approved now; its plan waits for wave 2's Task 16. FAILS IF the plan's first
commit predates those rows.

**Calibration.** Wave 3 logs its runs in `docs/marketplace/spend-log.md` under the rules wave 2 set (wave-2 Q10-C,
Q11-A): times from harness records, each graded `measured` or `reconstructed`, one pooled ratio. This spec adds
no rule.

## 7. Risks

1. **Cut L could hide a deleted file here.** If `docs/goal-threads.md` vanished from this repository, the
   checker would now pass. Answer: the CI line in cut L. It FAILS IF either file is absent from this repository.
2. **A template is a second copy of the grammar.** If the grammar changes, the template can rot. Answer: the
   instrument builds from the templates on every run (§2 item 2).
3. **Cut M makes a missing page silent.** A project that ships wave 4 but forgot to build a page loses links
   without a message. Answer: the generator prints one line naming each view it did not link. Transitional: wave
   4 owns those pages and can tighten it.
4. **The price is argued.** Wave 2's plan was 7× its steering-page figure. The same may happen here; §3 says what
   the figure leans on.
5. **Library-only `check-anchors` (Q1) means a new project gets no anchors audit.** That is the cut, stated, not
   an accident. The data it collects still feeds the page.

## 8. Questions for the owner

| Q | Question | Recommended | Kind |
|---|---|---|---|
| Q1 | What is `check-anchors` to a new project? | A — a library only | transitional |
| Q2 | What does `check-features` do with no goal tree? | A — absent files mean nothing to check | structural |
| Q3 | What does a project with no feature tree get? | A — named refusal and a shipped template | transitional |
| Q4 | What about links to pages wave 4 has not shipped? | A — draw a link only when its page exists | transitional |
| Q5 | Do the earlier waves' decisions carry? | DECIDED — they carry | — |

### Q1 — What is `check-anchors` to a new project?

Its audit cannot pass outside this repository (finding 7).

- **A (recommended) — library only.** It ships because the page and `check-features` import it. Its plain run is
  not a wave-3 target and its constants stay. Same shape as `check-docs` in wave 2 (wave-2 Q7-A). Cost: 0 h.
  Transitional: revisit when a second project wants to audit its own document headers.
- **B — make the audit per-project.** Floor, cut-off and directories move into `docs/backlog-page.json`; absent
  means no floor. Cost: about 3 h argued, and a second structural question (does a new project want a floor at
  all).
- **C — move it out of wave 3.** Not possible without a code cut: `check-features` imports it.

### Q2 — What does `check-features` do with no goal tree?

- **A (recommended) — absent means nothing to check** (cut L), with the `done:` exception and the CI line.
  Cost: 1.5 h, already in §3. Structural: it changes what CANNOT RUN means for two files, in this repository too.
- **B — ship two empty files and name them in the refusal.** No rule changes. Cost: about 1 h. A new project then
  carries two files for a feature it does not have, and must create four files before its first green check.
- **C — `check-features` ships library-only, like Q1-A.** Cost: 0 h. The page still reports tree problems itself
  (`scripts/gen-features-page.py:2333`), but the stranger has no gate to put in CI.

### Q3 — What does a project with no feature tree get?

- **A (recommended) — a named refusal and `scripts/features-template.md`** (cut K). The owner chose this for the
  backlog (wave-2 Q3-A). Cost: 1.5 h, in §3. Transitional: an installer could copy the template later.
- **B — build an empty page.** Cost: about 1 h. A page with no nodes teaches nothing, and absent stops being
  distinguishable from misplaced.

### Q4 — Links to pages wave 4 has not shipped

- **A (recommended) — draw a link only when its page exists** (cut M). Cost: 1 h, in §3. Transitional: wave 4
  ships the pages.
- **B — leave them until wave 4.** Cost: 0 h. Six dead links on the smallest possible page, for as long as wave 4
  takes.
- **C — remove the links from the shipped page.** Cost: about 1 h, and wave 4 has to put them back.

### Q5 — Do the earlier decisions carry? — DECIDED

Not asked again, listed so the plan can cite them: the page root is per project (wave-1 Q4-A); suites build their
own fixtures and exit 4 names what did not run (wave-1 Q7-A, Q8-A); the subset is cumulative (wave-2 Q5); one
instrument, by wave (wave-2 Q8-A); the data file is `docs/backlog-page.json`, absent meaning empty for a
generator (wave-2 Q2-A); timing and the pooled ratio (wave-2 Q10-C, Q11-A); the bar is the owner's next project
(H4, re-affirmed 2026-12-18 and 2026-12-19). If the owner wants one reopened, that is a new question.

## 9. How the figures were measured

All on 2026-12-24 at `f828b3cd5`, from the worktree `spec-explain-wave-3`. The scratch world was built by copying
the map's files for the 14 components into an empty git repository, with `HOME` and `EXPLAINER_SERVE_ROOT` set to
scratch directories.

| Figure | Command |
|---|---|
| closures of 11, 10, 10 components (7.5 h, 6.5 h, 6.5 h next-project; 34 h, 29 h, 29 h public) | `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json <c> --expect <c>` for each of the three |
| only the three are outside wave 2 | the same with `--subset explain-wave-2`, reading the `outside:` lines |
| the hook reaches 27 components | the same for `hook-regen-features-page` |
| `0 gaps` for wave 3 | `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json <copy of the map with the subset added> --subset explain-wave-3` |
| suite counts here | `python3 scripts/<script>.py --self-test`, last line, for each of the three |
| findings 3–7 | the same scripts run inside the scratch world, adding one input file at a time and reading the exit code and message |
| six and four links | counting `href="/…"` in the page built for finding 3 |
| inventory hours | the three rows' `cost` in `docs/marketplace/inventory.json` |

**Unverified.**

- The tray round trip on a features page (§2 item 4). Only the markup was seen; no browser was driven.
- §2 item 9. The generator was read for where its content comes from, not exhaustively searched for literals of
  this repository. The two-tree test is what settles it, and it has not been run.
- The pass counts of `check-features --self-test` in the fresh world: it dies before printing a tally.
- The closure tool's full self-test was not run (it takes minutes); its two modes were used as shipped.
- Whether `check-anchors`' one failing case in a fresh world is the only one once cut N lands in the other two
  suites: the suites import each other, and only one order was tried.
- Every hour in §3.
