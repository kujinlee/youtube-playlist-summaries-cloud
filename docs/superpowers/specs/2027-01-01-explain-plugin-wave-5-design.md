# Explain-plugin wave 5 — the goals page, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** draft, not reviewed, not approved. The owner has not seen it. Nothing is implemented. The open
decisions are the two questions of §7.

**What the figures rest on.** A statement about how the code behaves today is a row of the appendix, cited as
`[T4]`. A row marked RUN gives a command and what it printed. A row marked READ was read in the named file and
not run. A statement marked INFERRED is arithmetic or reasoning over rows. A statement marked NOT RUN was not
checked. All else says what a person will observe after the wave, or what is decided. Every row was run on
2027-01-01 at commit `c67c9111e`, with Python 3.14.4 and git 2.49.0 on macOS, and with a stand-in for `gh`.

## In plain words

Waves 1 to 4 shipped the explain pages, the backlog page, the features page and the goal tree. This wave ships
the **goals page**: the page `/goals`, one card per goal, built by `scripts/gen-goals-page.py`. The words below
mean what the wave 4 spec says they mean: **the world** (an empty folder with its own git history that holds
only the shipped files and the three copied templates), **the subset**, **the page root**, **the runner**,
**the threads file** and **the question box**. One word is new:

- **The data file** is `docs/backlog-page.json`. The backlog page reads its groups from it. The goals page
  reads two keys of it, `roots` and `depends`.

The wave is small in files: one component is outside wave 4 [T1]. It is not small in cuts. The trial found
eight.

## 1. Does the page earn its place?

**Partly. On the first day of a new project it shows little. Once the project has one anchored spec, plan or
decision record, it shows four things no other shipped page shows.**

The trial built all three pages for one goal that has a request, one decision record, one spec and one plan
[T10] [T11]:

| The goal's card shows | features page | goal tree | goals page |
|---|---|---|---|
| open backlog rows (the known gaps) | yes | no | no |
| the owner's request, and the work threads under it | no | yes | the request only |
| each decision record's title | yes | no | no |
| each decision record's **status, date and count of amendments** | no | no | yes |
| the names of the specs and plans | yes | no | yes |
| each spec and plan **as a pair, with its declared status** (current, finished, obsolete) | no | no | yes |
| the **milestones** of the goal's plan, and which is done, current or blocked | no | no | yes |
| the **pull requests** that touched each document, and whether they touched code | no | no | yes |

So the goals page answers one question the other two do not: *how far along is each goal, by its own documents?*
In a world with the templates only, three of four cards say "a name only" and the fourth shows the request and
three empty lines [T8]. The page fills only as the project writes anchored documents, and no shipped file says
how to write one [T13]. That is why "skip this wave" is an option of question 1.

## 2. The problem, as the trial showed it

A new project's owner who wants the page runs `python3 scripts/gen-goals-page.py`. Each row is one cut.

| Cut | What happens today | Row |
|---|---|---|
| **A** | The generator is not shipped. Python answers "can't open file". | [T2] |
| **B** | Once shipped, it refuses for want of the data file. The backlog page, in the same world, says an absent data file "means empty" and builds. The refusal names four files and not the missing one. | [T3] [T4] |
| **C** | A hand-made data file that holds only the two keys the goals page reads makes the backlog page refuse ("key 'version': missing"). No template of the file is shipped. | [T5] |
| **D** | With the data file, the plain command writes the page under the home folder, not the page root. The server answers 404 for `/goals`. The features page and the goal tree keep saying "not linked, no such page … goals". | [T6] [T7] |
| **E** | Pointed at an empty page root with `--out`, it fails: "no explainer directory". The features page builds as a first page; this one does not. | [T14] |
| **F** | The page carries our words: a sentence about "716 files" of our reviews, and a footer that names two of our decision records, which a new project does not hold. | [T9] |
| **G** | Nothing shipped says how to write the header, the status line or the milestone heading that fill a card. | [T13] |
| **H** | With no `git` on the path the command ends in a Python traceback. | [T15] |

Three more findings are **not** cuts of this wave. §5 says why.

## 3. The finished state — done items

Each item is met or not. Every one is observed by the instrument, `scripts/check-explain-waves.py --wave 5
--run --require <target>`, in the world of wave 4 plus one component. The targets do not exist yet; the plan
names them.

**G1. The subset is closed.** `explain-wave-5` is wave 4's 24 components and `gen-goals-page`.
FAILS IF `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json
gen-goals-page --subset explain-wave-5 --inventory docs/marketplace/inventory.json` exits other than 0, or
names a component outside. Today, against `explain-wave-4`, it exits 1 [T1].

**G2. The plain command builds the page in the page root, with no data file.**
FAILS IF, in the world, `python3 scripts/gen-goals-page.py`: exits other than 0; or leaves no `goals.html` in
the page root; or leaves a new file under the home folder; or builds a page without exactly one question box.
The instrument observes it in two worlds, so that a skipped step cannot pass: one where the goals page is the
first page of an empty page root, one where the other three pages were built first. It observes it again with
the smallest data file the backlog page accepts [T5], and the cards must be the same as with none.

**G3. A card shows what the project's documents say, and a shipped page says how to write them.**
The wave ships a conventions page for the goals page, as wave 4 did for the goal tree. The instrument builds
two worlds from that page's own examples and from nothing else. The two differ in four values: the status of
the decision record, which milestone is current, the status line of the spec, and the pull request number in
the commit subject.
FAILS IF the two built cards do not differ in those four places; or a card shows a value that its world's
documents do not hold; or a world built from the examples shows "a name only" for the goal.

**G4. The page holds none of our words.**
FAILS IF the page built in the world holds a count of files that was not counted in the world, or names a
path under `docs/` or `scripts/` that the world does not hold. Today it holds three such strings [T9]. The
instrument reads the built page, not the generator's text.

**G5. The page is served and linked.**
FAILS IF, with the world served on a free port: `/goals` answers other than 200; or a link on the page answers
other than 200; or a goal's card on the features page or on the goal tree has no link to `/goals`. Today all
of this already holds once the page is in the page root [T12]; the item keeps it so.

**G6. A missing or damaged input is named, and no page is written.** One row, one observation:

| # | Input state | Today [T16] | After the wave |
|---|---|---|---|
| R1 | no `docs/features.md` | exit 2, names four files | exit 2, names `docs/features.md` |
| R2 | no threads file | exit 2, names four files | exit 2, names `docs/goal-threads.md` |
| R3 | no data file | exit 2, names four files | **builds** (G2) |
| R4 | data file is not JSON | exit 2, names the file and the parse error | as today |
| R5 | a spec anchored to no goal | exit 1, names the slug and the document | as today |
| R6 | a request heading that names no goal | exit 1, names the heading | as today |
| R7 | a goal names a decision record that is absent | exit 0, builds a page | exit 0, and the card says the record is missing |
| R8 | no `docs/adr`, no spec or plan folder | exit 0, four cards, no documents | as today |
| R9 | `git` is not on the path | exit 1, a traceback | exit 2, one line that names `git`, no traceback |

FAILS IF a row's run differs from its last column, or a refusing row leaves a page behind.

**G7. The suite answers in the world.** Today `python3 scripts/gen-goals-page.py --self-test` passes 116 of
118 cases there; the two that fail read our data file [T17].
FAILS IF the suite exits 1 in the world. A case that needs a file only our repository holds says NOT RUN, and
the suite then exits 4, as wave 3's rule for a suite with a case not run already says.

**G8. Nothing changes for this repository.**
FAILS IF: our own goals page, built before and after from one commit, differs in a line the plan did not
list; or the suite here passes fewer than 118 cases [T17]; or a target of waves 1 to 4 is no longer MET in
CI; or the plain command here writes the page to another folder than before.

## 4. From each cut to its done item

| Cut | Done item | Cut | Done item |
|---|---|---|---|
| A | G1 | E | G2 (first page) |
| B | G2, G6 rows R1 to R3 | F | G4 |
| C | G2 (with the smallest data file) | G | G3 |
| D | G2, G5 | H | G6 row R9 |

G7 and G8 answer no cut. They guard what the fixes could break.

## 5. Scope, and what is left out

**In:** the one component, the subset, its CI steps, the eight cuts, the conventions page, and the wave's
acceptance record.

**Out, with the reason:**

| Left out | Reason |
|---|---|
| The Refresh button. On a served goals page it answers "no page runner is registered" with status 400 [T12]. | Wave 6 ships the runner. Wave 4 left the same button out for the same reason. |
| The hook `regen-goals-page.sh` and the rebuild after an edit. | Its closure holds four components outside wave 4, the runner among them [T1]. That is wave 6. |
| The last line the command prints, which names port 7391. | The backlog page and the features page print the same line in the world [T18]. One fix for all pages is a row for the plan to file, not a cut of one page. |
| `check-anchors.py` fails in the world: "below the floor of 22" [T19]. | The approved wave 3 checkers spec already owns this: it moves the floor into the data file. Not decided again here. |
| `check-goal-status.py` fails in the world on two goal names of ours [T19]. | Question 2. |
| A `/goals` command file. | None exists in this repository either [T20]. `/goals` is an address, not a command. |
| A branch named `main`, and git older than 2.47. | NOT RUN. The generator's code above its suite names `master` once, in a comment (READ, line 325). The plan runs both before it builds. |

## 6. Hours, and what wave 4 taught

**Wave 4, argued and real** (READ: `docs/marketplace/wave-4-acceptance.md`, `docs/marketplace/spend-log.md`):

| | Hours | Against the real |
|---|---|---|
| the inventory's figure for the wave (explainer of 2026-11-23) | 3.5 | 9.3 times too low |
| the spec's argued hours | 15.0 | 2.17 times too low |
| the plan's argued hours | 19.20 | 1.69 times too low |
| **recorded** (86 agent runs) | **32.5** | — (28.3 without the laptop's sleep) |

Where the argued hours were wrong. They argued from the size of the change. The record shows where the time
went: of 1,957 minutes, builds took 709, reviews 692 and folds 556 (my sum of the start and end columns of the
spend log's 86 rows; the record's own total is 1,951.9). **Reviews and folds were 64% of the wave.** Twelve
build runs cost 163 minutes each, all in.

**Wave 5, argued** (INFERRED). Four tasks: the subset, world and CI steps; the build in the page root with its
refusals (G2, G5, G6); our words out and the conventions page (G3, G4); the suite and the acceptance record
(G7, G8). At wave 4's real rate of 163 minutes a task, that is **11 hours**. The inventory's 1.5 h, times the
9.3 of wave 4, gives 14 hours. **The spec argues 11 to 14 hours**, and 2.7 hours more if question 2 adds a
task. The rate is wave 4's real one, unchanged: this spec does not assume that reviews get cheaper.

**Which mistakes of wave 4 this spec avoids, and how:**

| Wave 4's mistake (READ: its two architecture reviews, its plan's review) | Here |
|---|---|
| The spec took four review rounds and two architecture reviews. Most fix-made findings had one cause: a promise made in one place, and a done item that copied part of it by hand. | Each list is written once, in one table: cuts in §2, inputs in G6. A done item points at the rows; it does not repeat them. |
| Round 4's findings were sentences about behaviour that nobody had run. | Every sentence about today's behaviour cites a row, and the row says RUN or READ. What was not run says NOT RUN. |
| An observation with one input passed with its check skipped. | G2 and G3 each use two worlds that must give two results. |
| A done item grew from 2 rows to 13 and the hours were not argued again. | Eight done items, one table of nine rows. If a review adds a row, §6 is argued again in the same fold. |
| The plan reused wave 3's functions by name; their bodies named wave 3 in 11 places. A hand-written list of the readers of `master` was short three rounds running. | The plan derives each such list with a command and shows the command. It lists no reader by hand. |
| The spec was 401 lines. | This one is under 300. |
| Tasks joined in one pull request took eight joint review rounds. | Four tasks, each small enough for its own review under the round cap: two halves in round 1, one half in rounds 2 and 3, findings filed from round 4. |

## 7. Questions for the owner

**Question 1. Build the goals page now, skip it, or build it later?**

| | Option | What it gives | What it gives up |
|---|---|---|---|
| **A** | Build wave 5 now, as this spec says. | The next project gets the one page that shows how far each goal is by its own documents (§1), and a page that says how to write those documents. | 11 to 14 hours before wave 6 starts. On day one the page is nearly empty. |
| B | Skip it. Go on to wave 6 and never ship the page. | Those hours. | The four things of §1 that only this page shows. Wave 6 must then also take the goals page out of what it ships: the runner's table names it, the hook's closure holds its generator [T1], and the source view's header links to `/goals`, which answers 404 [T7]. That work is not in this estimate. |
| C | Wave 6 first, wave 5 after, once the next project has its first anchored spec. | Auto-rebuild sooner. The page ships when it has something to show. | Wave 6's runner reports the goals page as not rebuilt on every full run until then (wave 4 spec, row F26). The order the owner approved in wave 4 (question 3, answer A) changes. |

**Recommended: A.** The next project will be run with this process, so it will hold anchored specs and plans
within days, and then the page is the only one that shows their state. The cost is known and smaller than any
wave before it. If the owner expects the next project to write no specs or plans, B is the honest choice.

**Question 2. Should `check-goal-status.py` work in a new project as part of this wave?**
The check already ships (wave 4). It keeps the status lines honest that the goals page shows. In the world it
fails at once, because its list of goals exempt from the rule names two goals of ours [T19].

| | Option | What it gives | What it gives up |
|---|---|---|---|
| A | In this wave: the list comes from the project, and the check exits 0 in a world with sound documents. | The page and the check that guards it arrive together. | One more task, about 2.7 hours (INFERRED, §6). |
| **B** | Out of this wave. The spec says the check is "not claimed to work" in a new project, and the plan files a backlog row. | The smallest wave. The same answer wave 2 and wave 3 gave for `check-anchors.py`. | A new project's status lines are unchecked: a document with no status line shows on the page as it is, and nothing turns red. |

**Recommended: B.** The page builds without the check. Both checks then wait for one piece of work, the
approved checkers spec, which already moves such project values into the data file.

**Decided earlier, cited and not asked:** the bar is "my next project", nothing is published (inventory plan,
row H4). The goals page is its own wave (wave 4, question 3, answer A). Pages are written to the page root
(wave 1, question 4, answer A). An absent data file means empty (`scripts/gen-backlog-page.py`, [T4]).

## 8. Risks

- **The first-page path.** The features page lifts the question box from a seed page when the page root is
  empty (wave 3, cut K). The goals page must use the same function of `scripts/brief-compose.py`
  (`seed_retry`, READ line 957), not a second copy.
- **The page root rule.** `served_root` in `scripts/brief-compose.py` (READ line 90) is the one rule. G8's
  last clause fails if our own page moves.
- **The trial's documents were written by reading the generator.** The conventions page must be written from
  the same reading, and G3 builds its worlds from that page alone, so a wrong example fails.
- **Hours.** The rate comes from one wave. Eight joint review rounds of PR #834, Task 14 and the
  coordinator's own work are not in wave 4's record, so 11 hours is a floor more than a mean.

## Appendix — the trial

`<T>` is a scratch folder outside the repository, deleted after the trial. Each world was built from the files
of subset `explain-wave-4` (24 components, 30 files), the three templates copied to `docs/`, one commit, a bare
`origin`, a scratch home, and `EXPLAINER_SERVE_ROOT=<T>/<world>/tree/docs/explainers`. World B adds
`scripts/gen-goals-page.py`. World C adds one decision record, one spec and one plan for the template's goal
`welcome-screen`, committed with a pull request number in the subject.

| Row | | Command | What it printed |
|---|---|---|---|
| T1 | RUN | `check-shipping-sets.py --component-closure docs/marketplace/components.json gen-goals-page --subset explain-wave-4 --inventory docs/marketplace/inventory.json`; the same for `hook-regen-goals-page` | exit 1, "outside: gen-goals-page"; for the hook: outside gen-goals-page, hook-regen-backlog-page, hook-regen-goals-page, regen-pages |
| T2 | RUN | world of wave 4: `python3 scripts/gen-goals-page.py` | exit 2, "can't open file '<T>/a/tree/scripts/gen-goals-page.py': [Errno 2] No such file or directory" |
| T3 | RUN | world B: the same | exit 2, "CANNOT RUN — docs/features.md, docs/goal-threads.md, docs/backlog-page.json or scripts/gen-backlog-page.py is missing. Treat this as NOT RUN." Only the data file is absent. |
| T4 | RUN | world B: `python3 scripts/gen-backlog-page.py` | exit 0, "no docs/backlog-page.json — the page was built without its groups and dependencies (absent means empty)" |
| T5 | RUN | world B, data file `{"roots": {}, "depends": {}}`: goals page, then backlog page | goals exit 0; backlog exit 2, "REFUSED: … key 'version': missing — nothing was written". Both accept `{"version": 1, "summaries": {}, "groups": [], "answers": {}, "roots": {}, "depends": {}, "notes": {}}` |
| T6 | RUN | world B with that file: `python3 scripts/gen-goals-page.py` | exit 0, "wrote <T>/b/home/explainers/goals.html  (4 node cards, 0 docs, 0 with a spine)"; the page root is untouched |
| T7 | RUN | world C served on port 7427, page under the home folder only: `curl` of `/goals`; builds of the features page and goal tree in the world of wave 4 | 404; "not linked, no such page in <page root>: goals" |
| T8 | RUN | world B: the text of the built page | three cards "a name only"; `welcome-screen` shows its request, "no ADR recorded", "No milestone plan", "No spec or plan declares this goal" |
| T9 | RUN | world B: `grep` in the built page | "716 files named by round and subject, in three vocabularies"; "docs/adr/0010-documents-declare-their-anchor.md"; "(ADR-0016)". READ: `scripts/gen-goals-page.py` lines 1043, 1049, 1050 |
| T10 | RUN | world C: `python3 scripts/gen-goals-page.py --out docs/explainers/goals.html`, the card of `welcome-screen` | exit 0, "4 node cards, 2 docs, 1 with a spine". Card: the request; "ADR-0001 · accepted 2026-12-30 +1 amended"; milestones M1 M2 M3 and the plan's name; "current 2026-12-30-welcome", spec and plan as a pair, "docs only", the pull request, "on 2 documents" |
| T11 | RUN | world C: the same goal's card on the features page | two open backlog rows; "ADR-0001 · welcome is one screen"; the two file names. No status, no milestone, no pull request, no request |
| T12 | RUN | world C, page in the page root, served on port 7427 | `/goals`, `/features`, `/goal-tree`, `/backlog-table` 200; the five links of the goals page 200; one question box; features and goal tree hold four links each to `/goals`; `POST /regenerate` answers 400 "no page runner is registered — nothing is rebuildable in this install." |
| T13 | RUN | world B: `grep -l "Anchor:" scripts/*.md .agents/skills/*/*.md docs/*.md` | no file |
| T14 | RUN | world C, empty page root: `python3 scripts/gen-goals-page.py --out docs/explainers/goals.html` | exit 1, "FAILED — brief-compose did not write docs/explainers/goals.html: brief-compose: no explainer directory at <T>/c/tree/docs/explainers. For a project's first page, re-run with --source .agents/skills/explain-topic/seed-page.html" |
| T15 | RUN | world C, `git` taken off the path | exit 1, a traceback that ends "FileNotFoundError: [Errno 2] No such file or directory: 'git'" |
| T16 | RUN | world C, each input of G6 removed or damaged in turn, then restored | the column "Today" of G6; a page was written only in rows R7 and R8 |
| T17 | RUN | `python3 scripts/gen-goals-page.py --self-test`, in world C and in this repository | world: "116/118 self-test cases passed", exit 1; the two failures are "band: the ROOTS relation still renders" and "parse_roots reads the shipped data file at docs/backlog-page.json, and it names at least one root". Here: "118/118" |
| T18 | RUN | world C: the last line of each page's build | features, backlog and goals each print "http://127.0.0.1:7391/<page>   (start: python3 scripts/explainer-serve.py)" |
| T19 | RUN | world C: `python3 scripts/check-anchors.py`; `python3 scripts/check-goal-status.py` | exit 1, "only 2 documents carry a valid anchor header, below the floor of 22"; exit 1, "`dev-speed` is in UNARMED but is no current node slug of docs/features.md", and the same for `harness-ships-elsewhere`. READ: `FLOOR = 22` (`check-anchors.py` line 78), `UNARMED` (`check-goal-status.py` line 100) |
| T20 | RUN | `ls .claude/commands` | `clean_gone.md`, `goal-tree.md`, `session-skills.md` |

**Not checked:** a project whose branch is `main`; git older than 2.47; Linux; the page with more than one
goal that has documents; `--fragment-only`; the real `gh`.
