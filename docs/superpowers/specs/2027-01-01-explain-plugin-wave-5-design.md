# Explain-plugin wave 5 — the goals page, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** 🟢 APPROVED by the owner 2027-01-01, with Q1 A (build it now). The owner gave no separate answer to Q2, so its
recommended answer B holds (the two checks later, backlog #1148) until the owner says otherwise. Round 1 (two
reviews, 26 findings, all to fix), round 2 (one review, four findings) and round 3 (one review, eight findings) are
folded in. Round 4, the last, found no Blocker; its six findings stand in §9, and Task 1 of the plan has written them into §1 and §3.

**What the figures rest on.** A statement about how the code behaves today is a row of the appendix, cited as `[T4]`.
A row marked RUN gives a command and what it printed, run on 2027-01-01 at commit `3f940a85e` with Python 3.14.4 and
git 2.49.0 on macOS and a stand-in for `gh`. A row marked RUN-D was run for the first draft, at commit `c67c9111e`,
and not again. A row marked READ was read in the named file or review and not run. INFERRED is arithmetic or reasoning
over rows. NOT RUN was not checked.

## In plain words

Waves 1 to 4 shipped the explain pages, the backlog page, the features page and the goal tree. This wave ships the
**goals page**: the page `/goals`, built by `scripts/gen-goals-page.py`. The words below mean what the wave 4 spec
says: **the world** (an empty folder with its own git history that holds only the shipped files and the three copied
templates), **the subset**, **the page root**, **the runner**, **the threads file**, **the question box**. Three words
come from `CONTEXT.md` and are used in its sense only:

- A **node** is a named heading of `docs/features.md`. Goals and features are all nodes. The goals page draws
  **one card per node**, and the three pages show a node under one id, `goal-<slug>` [T10].
- A **thread** is a piece of work hung under a node. Only the goal tree shows threads.
- A **pair** is this spec's word for a spec and a plan with the same file stem. A pair is not a thread.

One word is new: **the data file** is `docs/backlog-page.json`. The backlog page reads its groups from it. The goals
page reads two keys of it, `roots` and `depends`. The wave is small in files (one component is outside wave 4 [T1])
and has nine cuts.

## 1. Does the page earn its place?

**Partly. On the first day of a new project it shows little. Once nodes have anchored documents, it is the only
shipped page that shows the state those documents declare.**

The fold built all four pages for a project with two nodes that have documents: `welcome-screen` (a decision record, a
spec and a plan) and `site-pages` (a record, a spec alone, a plan alone) [T10]. State words are the pages' own.

| Shown on a node's card | features page | goal tree | goals page |
|---|---|---|---|
| open backlog rows | all of the node's, as "Known gaps" | only a row that is a thread ("⬜ queued · backlog #1"), and a count of the rest | only a row whose `depends` in the data file names the node ("backlog #2 · survives") |
| the owner's request | no | yes, with the threads under it | the request only |
| a decision record | its title | no | no title; its status ("accepted 2026-12-30", "proposed") and "+1 amended" |
| the names of specs and plans | yes | no | yes |
| a spec and plan **as a pair, with a state** | no | no | yes: one state for the pair. It is the plan's when there is a plan, else the spec's: ✅ shipped, 🟠 current, ⏸ parked, ⛔ obsolete, `needs-you`, or "no status declared". A missing side says "no spec" or "no plan" |
| **milestones** | no | no | yes: the name and the title in words, the state as a colour (the class `done`, `next`, `deferred` or, with no mark, `todo`); read from the newest dated document of the node that has milestone headings. That may be a spec |
| **pull requests** | the subjects of recent commits | a thread's pull request, by `gh` | per pair, each pull request number once, from the commits whose subject ends in `(#N)` (of several with one number, the newest; the conventions page says so): "touched code" or "docs only", and "on N documents". N counts anchored documents of **all** nodes: one commit on three documents of two nodes says "on 3 documents" on both cards |
| the owner's word that a node is done, and a node's **old names** (`done:` and `was:`) | no | no | yes: "Done" with its date and the words, and "Was" [T24] |
| links to **topic pages** about the node ("Explained by") | no | no | yes [T11] |
| a link to the same node on the other two pages | yes | yes | yes |

So the goals page answers one question the other two do not: *what do this node's own documents say about how far it
is?* Five lines are its own: the record's status, the pair's state, the milestones, the owner's word that a node is
done (with its old names) and the topic pages. Two are partly
its own: the pull requests (the card counts commit subjects, not merges [T12]) and the backlog rows (one relation of
four).

In a world with the templates only, three of four cards say "a name only" and the fourth shows the request and three
empty lines [T8]. The page fills only as the project writes anchored documents with a status line, and no shipped file
says how to write one [T13]. That is why "skip this wave" is an option of question 1.

## 2. The problem, as the trial showed it

The owner of a new project runs `python3 scripts/gen-goals-page.py`. Each row is one cut.

| Cut | What happens today | Row |
|---|---|---|
| **A** | The generator is not shipped. Python answers "can't open file". | [T2] |
| **B** | Once shipped, it refuses for want of the data file. The backlog page, in the same world, says an absent data file "means empty" and builds. The refusal names four files and not the missing one. | [T3] [T4] |
| **C** | A hand-made data file that holds only the two keys the goals page reads makes the backlog page refuse ("key 'version': missing"). No template of the file is shipped. | [T5] |
| **D** | With the data file, the plain command writes the page under the home folder, not the page root. Two more files hold the same place: `SERVED_ROOT_PAGES` in `scripts/explainer-serve.py` lists three pages and not `goals`, so the server looks for the page, and for the record of a failed rebuild, under the home folder; `scripts/regen-pages.py` (not shipped before wave 6) says the same of the goals page. The server answers 404 for `/goals`. | [T6] [T7] [T21] |
| **E** | Pointed at the page root with `--out`, the first page fails, in two forms: "no explainer directory" when the folder is absent, "no page in … contains an Ask tray" when it is empty. The features page builds as a first page. | [T14] |
| **F** | The page carries our words: a sentence about "716 files" of our reviews, and a footer that names two of our decision records, which a new project does not hold. | [T9] |
| **G** | Nothing shipped says how to write the header, the status line or the milestone heading that fill a card. A header that is nearly right, or a status line with an unknown word, is dropped without a word (G6 rows R10, R11). | [T13] [T16] |
| **H** | With no `git` on the path the command ends in a Python traceback. | [T15] |
| **I** | Links between the pages do not follow what is built. The goals page links each card to `/features` and `/goal-tree`, and each `depends` row to `/backlog-table`, whether or not those pages exist. A features page or goal tree built before the goals page has no link to it, and says so only in its own build output ("not linked, no such page … goals"), until it is built again. | [T18] [T19] |

Four more findings are **not** cuts of this wave. §5 says why.

## 3. The finished state — done items

Each item is met or not. Every one is observed by the instrument, `scripts/check-explain-waves.py --wave 5 --run
--require <target>`. The plan names the targets; each exists once its task is built.

**The worlds and their start states are described here and nowhere else;** an item names them and adds none. Each is the
world of wave 4 plus `gen-goals-page`, with `EXPLAINER_SERVE_ROOT` naming its own `docs/explainers`.

| World | What it holds |
|---|---|
| **bare** | the three templates, no spec, plan or record, no data file |
| **bare with the smallest data file** | the same, and the smallest data file the backlog page accepts [T5], not committed, since a card names its commit |
| **used 1**, **used 2** | built from the examples of the conventions page (G3a) and from nothing else. Each has two nodes with documents, a topic page about one of them, and a data file whose `roots` and `depends` name nodes of its own; one pull request touches documents of **both** nodes, the others one node's. The texts of the documents differ enough that git's `--follow` does not take one for another [T12]. **Coverage, said once:** every value and every state in the goals page column of §1's table is on a card of one of the two worlds (a milestone's state is read from its class, in G3b too), and the two worlds differ in every row of that column but the last, the links between the pages, which G5 observes |
| **here** | this repository |

The page root of a world is **absent**, **empty**, or **full**: it holds the backlog page, the features page and the goal
tree, built first. A used world's topic page lies in the page root [T11]: there "empty" means that page alone. Before a
run, a page root that exists holds **no goals page**, or **an earlier one** that the instrument marked.

**G1. The subset is closed, and it holds the generator.** `explain-wave-5` is written out in
`docs/marketplace/components.json` as wave 4's 24 components and `gen-goals-page`.
FAILS IF `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json
docs/marketplace/components.json --subset explain-wave-5` exits other than 0 or does not print "0 gaps"; or the
subset's members are not those 25. The second clause is needed: wave 4's subset is closed too, without the generator.
On a scratch copy of the map the right subset passes and two open ones fail; the `--component-closure` form fails on a
right subset [T1].

**G2. The plain command builds the page in the page root, with no data file.**
FAILS IF, in the world, `python3 scripts/gen-goals-page.py`: exits other than 0; or the `goals.html` in the
page root was not written by this run (observed from both start states; an absent page root holds no earlier page, so
it is observed once); or the page does not hold exactly one card for each node of the world's `docs/features.md`, with that node's name; or a new file appears
under the home folder; or the page has other than one question box. Observed in the bare world with each of the three
page roots, so that a skipped step cannot pass, and in the bare world with the smallest data file and a full page
root, where the cards must equal those built with none and a full page root.

**G3a. A shipped page says how to write the lines the goals page reads.** `scripts/goals-page-conventions.md` is a file
of component `gen-goals-page`, as wave 4 shipped one with the goal tree.
FAILS IF the file is not in the world; or a row of the goals page column of §1's table, but the last, has no example in
it; or used 1 and used 2 cannot be built from its examples alone; or it does not say what the page shows for G6 rows
R10 and R11, in the words those rows print; or it does not say what the pull request line counts (§5, row 2).

**G3b. A card shows what the project's documents say.** Observed in used 1 and used 2, page root full. For each node
the instrument holds what that column says its documents give, written apart from the generator.
FAILS IF a node's card differs from that in any row (a missing side says "no spec" or "no plan"; the pull request on
both nodes is on both cards, with the N that counts both); or holds a value that its own node's inputs do not give; or the
coverage of the worlds table is not met; or a node with documents shows "a name only".

**G4. The page holds none of our words.**
FAILS IF the page built in bare or in used 1 holds: the count "716", or any count of files that was not counted in the
world; or an ADR number or a path of a decision record for which the world holds no file (today `ADR-0016` and
`docs/adr/0010-documents-declare-their-anchor.md`) [T9]; or, if question 2 is answered B, the footer's promise
"Enforced by `scripts/check-anchors.py`", a check that fails there [T22]. The names of the standard places may stay:
`docs/features.md`, `docs/goal-threads.md`, `docs/backlog-page.json`, `docs/adr/`, `docs/superpowers/specs`, `/plans`.
The instrument reads the built page, not the generator's text.

**G5. The page is served, and every link leads to the same node.** The goals page takes the rule the features page
has: a link to a page that is not in the page root is left out, and the build prints "not linked, no such page in
<page root>: <names>" [T19].
FAILS IF, with the world served on a free port:
- *used 1, page root empty* (the goals page and used 1's topic page only): `/goals` answers other than 200; or the page holds a link to
  a page that is not in the page root; or the build does not print the line above with the names of all those pages;
- *used 1, page root full* (then goals): the goals build does not print which pages must
  be built again to link to it (the features page and the goal tree); or, after those two are built again, a
  node's card on any of the three pages lacks a link to `/<other page>#goal-<its own slug>`; or a `depends` row lacks
  its link to `/backlog-table`; or such a link answers other than 200; or the target page holds no element with that id;
- *here*, in this repository's own suites, since the world has no runner: a failed rebuild of the goals page is
  not shown on the served goals page (cut D: the server's record must follow the page to its new place).

**G6. A missing or damaged input is named; a refusal writes nothing.** One row, one observation.
The rows that need a document or a data file (R4, R5, R7, R10, R11) start from used 1, the others from bare, page root
full:

| # | Input state | Today [T16] | After the wave |
|---|---|---|---|
| R1 | no `docs/features.md` | exit 2, names four files | exit 2, names `docs/features.md` |
| R2 | no threads file | exit 2, names four files | exit 2, names `docs/goal-threads.md` |
| R3 | no data file | exit 2, names four files | **builds** (G2) |
| R4 | data file is not JSON | exit 2, names the file and the parse error | as today |
| R5 | a document anchored to no node | exit 1, names the slug and the document | as today |
| R6 | a request heading that names no node | exit 1, names the heading | as today |
| R7 | a node's `adrs:` names a record whose file is absent | exit 0, builds, the card is silent | exit 0, and the card says the record is missing |
| R8 | no `docs/adr`, no spec or plan folder | exit 0, four cards, no documents | as today |
| R9 | `git` is not on the path | exit 1, a traceback | exit 2, one line that names `git`, no traceback |
| R10 | an `Anchor:` line that is nearly right (no backticks, or no `ADR:` part) | exit 0, builds; the document is on no card, and only a count in the footer rises | exit 0, and the build output and the page name the document and say its header was not read |
| R11 | a status line with a word the page does not know (`**Status:** Draft`) | exit 0, "no status declared" | exit 0, and the card says the line was found and not understood |
| R12 | a project with no commit | exit 0, builds; the page says "derived from git at unknown" | exit 0, and the page says there is no commit yet |
| R13 | `EXPLAINER_SERVE_ROOT` names an absent folder other than the project's own `docs/explainers` (that one is made: G2) | exit 1, "EXPLAINER_SERVE_ROOT names no directory" and the folder | as today |

FAILS IF a row's run differs from its last column; or a row that exits other than 0 changes a byte of an
earlier `goals.html` or `goals.fragment.html`, or leaves either file where there was none. Each refusing row is
observed from both start states, but R13 once: its earlier page is one in the project's own `docs/explainers`, which must stay as it was. Today that already holds for every such row [T16]; the item keeps it so.

**G7. The suite answers in a new project, and goes on answering once the project is used.** Today
`python3 scripts/gen-goals-page.py --self-test` exits 1 in every world but *here*, for three causes [T17]: with no data file it
stops on a Python error; two cases want what our data file holds, one of them a node name of ours, so it fails in a
project whose data file names its own nodes; and one case needs a spec or plan on disk, and where there is none it raises
and ends the suite early.
FAILS IF, in the bare world, in the bare world with the smallest data file, or in used 1, the suite exits other than 0
with every case run, or 4 with no case NOT RUN but one or both of the two that read the data file [T17]; or a case
fails. In used 1 no case may be NOT RUN: that data file holds roots. Exit 4 is wave 3's rule for a suite with a case not
run.

**G8. Nothing changes for this repository.** Two goals pages are built fresh from one commit of this repository, one
by the generator before the wave and one by the generator after it, into one full page root, so that no link is left out.
FAILS IF: the two differ in a line that is not of these kinds: the sentences G4 rewords; the pull request
line §5 rewords; a note of G6 rows R7, R10 or R11 where our documents have such a state, and the style rules those
notes need; the line that names the commit and the build time; or the suite here exits other
than 0, passes fewer than 118 cases or reports one NOT RUN [T17]; or a target of waves 1 to 4 is no longer MET in CI; or, with `EXPLAINER_SERVE_ROOT` unset, the plain command
here writes another file than before; or `/goals` served here answers other than 200.

## 4. From each cut to its done item

| Cut | Done item | Cut | Done item |
|---|---|---|---|
| A | G1 | F | G4 |
| B | G2, G6 rows R1 to R3 | G | G3a, G3b, G6 rows R10 and R11 |
| C | G2 (bare world with the smallest data file) | H | G6 row R9 |
| D | G2, G5 (third clause), G8 | I | G5 |
| E | G2 (page root absent, and empty) | none | G7, G8: they guard what the fixes could break |

## 5. Scope, and what is left out

**In:** the one component and the subset; its CI steps; the nine cuts; the place of the page in
`scripts/gen-goals-page.py`, in `scripts/explainer-serve.py` (`SERVED_ROOT_PAGES`) and in `scripts/regen-pages.py`,
which stays unshipped but must agree here; the conventions page; and the wave's acceptance record.

**Out, with the reason:**

| Left out | Reason |
|---|---|
| The Refresh button. On a served goals page it answers "no page runner is registered" with status 400 [T20]. | Wave 6 ships the runner. Wave 4 left the same button out for the same reason. |
| Pull requests that were merged with a merge commit. The card reads only a commit subject that ends in `(#N)`; a document whose only pull request is "Merge pull request #7 …" says "no pull requests" [T12]. | **In this wave only the words change:** the card and the conventions page say what is counted ("git shows no commit of these documents whose subject ends in `(#N)`"), and never that there are none. Reading merge commits is backlog #1149. |
| The hook `regen-goals-page.sh` and the rebuild after an edit. | Its closure holds components outside wave 4, the runner among them [T1]. That is wave 6. |
| The last line the command prints, which names port 7391. | The backlog page and the features page print the same line in the world [T10]. One fix for all pages is a row for the plan to file, not a cut of one page. |
| `check-anchors.py` and `check-goal-status.py` both fail in the world [T22]. | Question 2, and backlog #1148. No approved spec owns either: see question 2. |
| A `/goals` command file. | None exists in this repository either [T23]. `/goals` is an address, not a command. |
| A branch named `main`, and git older than 2.47. | Run for the plan on 2027-01-01 with today's generator (its rows M9 and M20): on `main`, and with git 2.43.0, the page is built, exit 0; with git 2.43.0 it is the same page as with git 2.49.0. Nothing to change. |

## 6. Hours, and what wave 4 taught

**Wave 4, argued and real** (READ: `docs/marketplace/wave-4-acceptance.md`, `docs/marketplace/spend-log.md`):

| | Hours | Against the real |
|---|---|---|
| the inventory's figure for the wave (explainer of 2026-11-23) | 3.5 | 9.3 times too low |
| the spec's argued hours | 15.0 | 2.17 times too low |
| the plan's argued hours | 19.20 | 1.69 times too low |
| **recorded** (86 agent runs) | **32.5** | — (28.3 without the laptop's sleep) |

The argued hours came from the size of the change. The record shows where the time went: of 1,957 minutes, builds took
709, reviews 692 and folds 556 (a sum over the spend log's 86 rows). **Reviews and folds were 64% of the wave.**
Twelve build runs cost 163 minutes each, all in.

**Wave 5, argued again after round 1** (INFERRED; a rough figure). Round 1 added a cut, four rows to G6, three files
to cut D and two worlds to G2 and G5, so the four tasks of the first draft are now five: (1) the subset, the world and
the CI steps; (2) the page's place in three files, the first page and the absent data file (G2, G8); (3) the refusals
and the links (G5, G6); (4) our words out, the pull request words and the conventions page (G3, G4); (5) the suite and
the acceptance record (G7, G8). At wave 4's recorded rate of 163 minutes a task that is **about 14 hours**, and 2.7
hours more for each task question 2 adds.

**What the 14 hours leave out.** Wave 4's record, and so the rate, holds no time for its Task 14, for the eight joint
review rounds of PR #834 and their folds, or for the coordinator's own work. No record gives their size, so this spec
argues no upper figure. The other way, the rate holds about 255 minutes in which the laptop slept; without them it is
about 141 minutes a task and the five tasks are about 12 hours. So 14 hours is a rough figure, not a floor.

**Which mistakes of wave 4 this spec avoids, and how:**

| Wave 4's mistake (READ: its two architecture reviews, its plan's review) | Here |
|---|---|
| Most fix-made findings had one cause: a promise made in one place, and a done item that copied part of it by hand. | Each list is written once: cuts in §2, inputs in G6, left-out work in §5. A done item points at the rows. |
| Round 4's findings were sentences about behaviour that nobody had run. | Every sentence about today's behaviour cites a row, and the row says RUN, RUN-D or READ. |
| An observation with one input passed with its check skipped. | G2, G3, G5 and G7 each use worlds that must give different results, and the worlds are described once (§3). |
| A done item grew from 2 rows to 13 and the hours were not argued again. | Round 1 grew G6 from 9 rows to 13 and the tasks from four to five; §6 was argued again in the same fold. |
| The spec was 401 lines; joined tasks took eight joint review rounds. | Under 360 lines. Five tasks, each small enough for its own review under the round cap. |

## 7. Questions for the owner

**Question 1. Build the goals page now, skip it, or build it later?**

| | Option | What it gives | What it gives up |
|---|---|---|---|
| **A** | Build wave 5 now, as this spec says. | The next project gets the one page that shows what each node's documents declare (§1), and a page that says how to write them. | About 14 hours before wave 6 starts: a rough figure, which leaves out the kinds of work §6 names. On day one the page is nearly empty. |
| B | Skip it. Go on to wave 6 and never ship the page. | Those hours. | The five lines of §1 that only this page shows. Wave 6 must then take the goals page out of what it ships: the runner's table names it, the hook's closure holds its generator [T1], and the source view's header links to `/goals`, which answers 404 [T7]. That work is not in this estimate. |
| C | Wave 6 first, wave 5 after, once the next project has its first anchored spec. | Auto-rebuild sooner. The page ships when it has something to show. | Wave 6's runner reports the goals page as not rebuilt on every full run until then (wave 4 spec, row F26). The order the owner approved in wave 4 (question 3, answer A) changes. |

**Recommended: A, as before, on a narrower claim.** The corrected table takes away part of the first draft's case: the
pull request line is a count of commit subjects, the pair shows one state and not two, and the features page already
lists recent commits. What stays only here is the state the documents declare: the record's status, the pair's state,
the milestones, the owner's word that a node is done, and the links to topic pages. The next
project will be run with this process, so it will hold such documents within days. If the owner expects it to write no specs or plans, or no status lines, B is the honest choice.

**Question 2. Should the two checks that guard the page's inputs work in a new project in this wave?** Both already
ship (wave 4). `check-anchors.py` keeps the headers honest, `check-goal-status.py` the status lines. In the world both
fail at once, on values of ours: a floor of 22 documents, and two node names [T22]. What was decided before: the
approved wave 3 checkers spec, its Q1, answer A, keeps `check-anchors.py` a library that is "not claimed to work" in a
new project. Its option B, which moves the floor into the data file, was not taken; it is to be looked at again "when
a second project wants to audit its own document headers". That spec never names `check-goal-status.py`. So no
approved spec owns this work. Backlog #1148 does.

| | Option | What it gives | What it gives up |
|---|---|---|---|
| A | In this wave: both values come from the project, and both checks exit 0 in a world with sound documents. Closes backlog #1148. | The page and the checks that guard it arrive together. | One or two more tasks: 2.7 to 5.4 hours (INFERRED from §6's rate; the checkers spec argued about 3 hours for `check-anchors.py` alone, before wave 4 showed such figures run about twice too low). |
| **B** | Out of this wave. The spec says both checks are "not claimed to work" in a new project, and backlog #1148 keeps the work. | The smallest wave. The same answer wave 3 gave for `check-anchors.py`. | A new project's headers and status lines are unchecked. G6 rows R10 and R11 make the page say what it could not read, but nothing turns red. |

**Recommended: B.** The page builds without the checks, and rows R10 and R11 show on the page the two mistakes the
checks would catch. Transitional: backlog #1148 comes due when the next project has documents to audit.

**Decided earlier, cited and not asked:** the bar is "my next project", nothing is published (inventory plan, row H4).
The goals page is its own wave (wave 4, question 3, answer A). Pages are written to the page root (wave 1, question 4,
answer A). An absent data file means empty (`scripts/gen-backlog-page.py`, [T4]).

## 8. Risks

- **The first-page path.** The features page lifts the question box from a seed page when the page root is
  empty (wave 3, cut K). The goals page must use the same function of `scripts/brief-compose.py`
  (`seed_retry`, READ), not a second copy.
- **The page root rule.** `served_root` in `scripts/brief-compose.py` (READ) is the one rule. Cut D touches
  three files that each hold the page's place; G8's last clauses fail if our own page moves or stops answering.
- **The link rule has two copies already** (features page, goal tree [T19]). A third copy in the goals page is
  the risk; the plan looks for one shared function first.

## 9. Corrections the plan makes first

Round 4 was the last review round. Its six findings were first written here only; Task 1 of the plan then wrote each into
the text, at the place the last column names. The column `What the text says` quotes the text as it was before that. None
changes what the owner decides in §7.

| Finding | What the text says | What holds | Written in |
|---|---|---|---|
| CX4-1 (G3b) | a card fails if it "holds a value of the other node" | it fails if it holds a value that **its own node's inputs do not give**. A value both nodes share, such as the shared pull request and its N, is right on both cards | §3, G3b |
| CX4-2 (G2, G6 R13) | every page root is observed "from both start states" | an absent page root holds no earlier page, so it is observed once. For R13, whose folder is absent, the earlier page is one in the project's own `docs/explainers`, and it must stay as it was | §3, G2 and the last paragraph of G6 |
| CX4-3 (§1, coverage) | every "state word" is on a card; the state "needs you" | a **milestone's state is a colour** (the classes `done`, `next`, `deferred`, `todo` of its mark), and only its name and title are words; the coverage rule and G3b read the class. The pair's state is spelled `needs-you`. This wave adds no visible words for milestones | §1, the rows of the pair and of the milestones; §3, the coverage rule of the worlds table |
| CX4-4 (§1, pull requests) | per pair, "each commit whose subject ends in `(#N)`" | per pair, each pull request **number** once: of several commits with one number, the newest. The conventions page says so | §1, the pull requests row |
| CX4-5 (G2) | the cards with the smallest data file "must equal those built with none" | equal to those built with none **and a full page root**; with another page root the links differ (G5) | §3, G2 |
| CX4-6 (G4, G5) | "the page built in the world"; "goals page only" | G4 is observed in bare and in used 1. In G5's first clause the page root also holds used 1's topic page, as the worlds table says | §3, G4 and the first clause of G5 |

## Appendix — the trial

`<T>` is a scratch folder, deleted after the trial. Each world was built from the files of subset `explain-wave-4` (24
components, 30 files), the three templates copied to `docs/`, one commit, a bare `origin`, a scratch home, and
`EXPLAINER_SERVE_ROOT=<T>/<world>/tree/docs/explainers`. World B adds `scripts/gen-goals-page.py`. World C2 adds, for
the templates' nodes `welcome-screen` and `site-pages`: an `adrs:` line and a decision record each; a spec and a plan
for the first; a spec alone (with code) and a plan alone (no status line, a commit with no number) for the second;
commits "(#3)", "(#4)", and "(#5)" on three documents of both nodes; a data file whose `depends` names both nodes.
"goals" is short for `python3 scripts/gen-goals-page.py --out docs/explainers/goals.html`.

| Row | | Command | What it printed |
|---|---|---|---|
| T1 | RUN | `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json <map> --subset <name>` on the repository's map (`explain-wave-4`) and on scratch copies with `explain-wave-5`; then `--component-closure <map> gen-goals-page --subset <name> --inventory docs/marketplace/inventory.json` | wave 4: "0 gaps", exit 0. Wave 5 = 24 + `gen-goals-page`: "0 gaps", exit 0. That plus `hook-regen-goals-page`: "gap: scripts/regen-pages.py — the package's own text reaches it, and its declaration omits it", "1 gaps", exit 1. That minus `page-markup`: "gap: scripts/page_markup.py", exit 1. `--component-closure` on the right wave 5 subset: exit 1, no `outside:` line, 13 `missing:` lines (agent-watchdog, backlog-status, check-dashboard-entry, check-reference-namespace, contract-explainer-delivery, explainer-serve, gen-features-page, gen-status-ask-page, gen-work-lines, goal-tree, session-state, skill-explain-topic, suite-stop); on wave 4: the same 13 and "outside: gen-goals-page" |
| T2 | RUN-D | world of wave 4: `python3 scripts/gen-goals-page.py` | exit 2, "can't open file '<T>/a/tree/scripts/gen-goals-page.py': [Errno 2] No such file or directory" |
| T3 | RUN | world B: the same | exit 2, "CANNOT RUN — docs/features.md, docs/goal-threads.md, docs/backlog-page.json or scripts/gen-backlog-page.py is missing. Treat this as NOT RUN." Only the data file is absent. |
| T4 | RUN-D | world B: `python3 scripts/gen-backlog-page.py` | exit 0, "no docs/backlog-page.json — the page was built without its groups and dependencies (absent means empty)" |
| T5 | RUN-D | world B, data file `{"roots": {}, "depends": {}}`: goals page, then backlog page | goals exit 0; backlog exit 2, "REFUSED: … key 'version': missing — nothing was written". Both accept `{"version": 1, "summaries": {}, "groups": [], "answers": {}, "roots": {}, "depends": {}, "notes": {}}` (RUN again in the fold) |
| T6 | RUN-D | world B with that file: `python3 scripts/gen-goals-page.py` | exit 0, "wrote <T>/b/home/explainers/goals.html  (4 node cards, 0 docs, 0 with a spine)"; the page root is untouched |
| T7 | RUN-D; READ | world served on port 7427, page under the home folder only: `curl` of `/goals` | 404. READ: the header of the source view in `scripts/explainer-serve.py` holds `<a href="/goals">goals</a>` |
| T8 | RUN-D | world B: the text of the built page | three cards "a name only"; `welcome-screen` shows its request, "no ADR recorded", "No milestone plan", "No spec or plan declares this goal" |
| T9 | RUN | world C2: `grep` in the built page | "716 files named by round and subject, in three vocabularies"; "docs/adr/0010-documents-declare-their-anchor.md"; "ADR-0016"; and the standard names "docs/superpowers/specs and /plans" |
| T10 | RUN | world C2: backlog page, features page, goal tree, goals; the cards of the two nodes on each page | all exit 0; goals: "4 node cards, 4 docs, 2 with a spine". Every cell of §1's table. Goals, `welcome-screen`: "ADR-0001 · accepted 2026-12-30 +1 amended"; M1 done, M2 next, M3 deferred, "spine: 2026-12-30-welcome.md"; "backlog #2 · survives"; "🟠 current 2026-12-30-welcome"; "docs only PR #5 … on 3 documents", "docs only PR #3 … on 2 documents". `site-pages`: "ADR-0002 · proposed"; "spine: 2027-01-02-search-design.md"; "no status declared 2027-01-03-print no pull requests", "no spec"; "✅ shipped 2027-01-02-search", "no plan", "docs only PR #5 … on 3 documents", "touched code PR #4". Features, `welcome-screen`: "Known gaps" #1 and #2, "ADR-0001 · welcome is one screen", two file names, "Recent changes · read from git". Goal tree: the request, "⬜ queued · backlog #1", "1 open backlog row not shown here (1·) · 2 open on /features". All three pages use the ids `goal-<slug>`. The backlog, features and goals builds each print a line that names port 7391. The backlog page refuses a `depends` relation other than survives, partly-dissolved-by, blocked-by, dissolved-by |
| T11 | RUN | world C2 plus a page in the page root with `<meta name="subject" content="node:welcome-screen">` and page type topic; all three pages built again | "Explained by" and the link: once on the goals page, not on the features page, not on the goal tree |
| T12 | RUN; READ | world C2, the plan alone changed on a branch, merged with `--no-ff` and the subject "Merge pull request #7 from side"; goals | RUN: the pair still says "no pull requests"; "PR #7" is nowhere on the page. READ (Claude review of round 1, CL1-11): with two example documents of like text, `--follow` listed a pull request on a plan that it did not touch |
| T13 | RUN-D | world B: `grep -l "Anchor:" scripts/*.md .agents/skills/*/*.md docs/*.md` | no file |
| T14 | RUN | world B with the data file, goals: page root absent; then present and empty; then the plain command | exit 1, "brief-compose: no explainer directory at <T>/…/docs/explainers"; exit 1, "brief-compose: no page in <T>/…"; exit 1, "FAILED — brief-compose did not write <T>/…/home/explainers/goals.html". No file written in any of the three |
| T15 | RUN | world C2, `git` taken off the path, goals | exit 1, a traceback that ends "FileNotFoundError: [Errno 2] No such file or directory: 'git'" |
| T16 | RUN (R8: RUN-D) | world C2, each input state of G6 in turn, goals; each state twice: after a good build, and with no earlier page; the hashes of `goals.html` and `goals.fragment.html` before and after | the column "Today" of G6. Rows R1 to R6, R9 and R13: both files unchanged after a good build, both absent where there was none. R7: exit 0, "ADR-0002" is nowhere on the page. R10, both forms: exit 0, "4 node cards, 3 docs", the plan is nowhere on the page, the footer says "1 more under docs/superpowers/specs and /plans declare no anchor". R11: "no status declared". R12 (a world with `git init` and no commit): exit 0, "derived from git at unknown", "Generated from the node tree · unknown · unknown"; the goal tree there exits 2 |
| T17 | RUN | `python3 scripts/gen-goals-page.py --self-test` in a world with no data file, and in world C2 (a data file that names two roots). RUN-D: with a data file of empty roots, and in this repository | no data file: exit 1, "the suite ended early: a raise outside any case: got RAISED FileNotFoundError". C2: "117/118 self-test cases passed", exit 1; the failure is "band: the ROOTS relation still renders". Empty roots (RUN-D): "116/118"; the second failure is "parse_roots reads the shipped data file at docs/backlog-page.json, and it names at least one root". That figure is of a project with documents. RUN in review round 3 (CL3-1), templates only with the smallest data file: exit 1, the same two failures and a third, "the suite ended early: a raise outside any case: got RAISED ValueError: shown (1) exceeds total (0)". Here (RUN-D): "118/118" |
| T18 | RUN | a world with no commit and no goal tree or features page: backlog page, goals; the links of the goals page | exit 0; the page root holds the backlog page and the goals page only; the goals page holds four links to `/features#goal-…` and four to `/goal-tree#goal-…`, and its build prints no "not linked" line |
| T19 | RUN | world C2, features page and goal tree built before the goals page; then built again after it | before: each prints "not linked, no such page in <page root>: backlog-table, goals, …" and holds no link to `/goals`. After: four links each, `/goals#goal-<slug>`, one for each node. READ: the line is printed by `scripts/gen-features-page.py` and by `scripts/goal-tree.py`; `scripts/gen-goals-page.py` holds no such line |
| T20 | RUN-D | world with the page in the page root, served on port 7427 | `/goals`, `/features`, `/goal-tree`, `/backlog-table` 200; the links of the goals page 200; one question box; `POST /regenerate` answers 400 "no page runner is registered — nothing is rebuildable in this install." |
| T21 | RUN; READ | world C2: `SERVED_ROOT_PAGES` and `generated_page(<name>)` of `scripts/explainer-serve.py`, imported | RUN: the set is backlog-table, features, goal-tree; `generated_page` gives the page root for those three and `<home>/explainers/goals.html` for goals. READ: `scripts/regen-pages.py` names the same place for the goals page in a comment above its `main` |
| T22 | RUN-D; READ | world with documents: `python3 scripts/check-anchors.py`; `python3 scripts/check-goal-status.py` | exit 1, "only 2 documents carry a valid anchor header, below the floor of 22"; exit 1, "`dev-speed` is in UNARMED but is no current node slug of docs/features.md", and the same for `harness-ships-elsewhere`. READ: `FLOOR` in `check-anchors.py`, `UNARMED` in `check-goal-status.py`; the wave 3 checkers spec, Q1 and its status line ("APPROVED by the owner 2026-12-25, with every recommended answer"); a search of that spec for `check-goal-status` finds nothing |
| T23 | RUN-D | `ls .claude/commands` | `clean_gone.md`, `goal-tree.md`, `session-skills.md` |
| T24 | RUN in review round 3 (CL3-4) | world C2 with `done: 2026-12-31 09:00 "it is finished"` and `was: old-welcome` on a node; goals, features, goal tree | the goals card says "old-welcome Done 2026-12-31 09:00 it is finished"; the features page and the goal tree show neither |

**Not checked** (the branch `main` and git older than 2.47 were run later, for the plan: section 5): Linux; `--fragment-only`; the real `gh`; the
served pages in the two-node world (T20 is the first draft's run, with one node); G3's two example worlds, which do
not exist until the conventions page does; whether the first draft's rows still print the same at this commit, where
they were not run again.
