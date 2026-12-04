# The comprehensibility suite, re-baselined — the pages that exist today, what is settled, and five open choices

> **Anchor:** `comprehensibility-suite` — **ADR:** 0010, 0016
> **Goal:** Each status and explainer page answers one question under one design, so the project can be understood from its pages.

**Status:** 🟠 current — APPROVED by the owner 2026-12-03 20:45 on the walkthrough page, Q1–Q5 each answered A (the
recommended option; §6 records the answers). Written 2026-12-02 while the owner was away. ⚠ The adversarial
review has NOT run: it runs before the plan, and a finding that would change an answer goes back to the owner.
Nothing here is built.
Five choices in §6 are the owner's, each with options and a recommended one. The walkthrough page is
`docs/explainers/2026-12-02-brief-comprehensibility-suite-spec-walkthrough.html`. This is a Phase 1 artifact
for backlog #384.

Why this anchor: the node `comprehensibility-suite` in `docs/features.md` is the suite as a whole. The
earlier suite spec is anchored one level down, on `status-visibility`, which does not cover explainers.

## In plain words

Backlog #384 asked for one design over the status and explainer pages: a role, a reader and one question
per page, and a decision on which pages merge.

**Most of that is already decided.** A spec was walked through with the owner on 2026-11-02
(`docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md`). Since then three later decisions
changed the page set under it: the three goal pages became three views of one tree (2026-11-23), the
dashboard page was retired (2026-11-24), and the brief skill was dropped (2026-11-23). The 11-02 spec now
carries two amendment notes on a body that was not rewritten, so its page table lists pages that no longer
exist.

This document does three things. It lists the pages **as the code has them today** (§1). It says, per
page, what is settled and by which document (§2, §3). It puts the **five things nobody has decided** to the
owner (§6). It designs nothing new beyond those five.

## 1. The pages today — read from code at `585e7e79`, not from the backlog row

The row names seven producers. Three are gone and one changed its job.

| In backlog #384's list | Today | Evidence |
|---|---|---|
| `gen-backlog-page` | live, registered | `REGENERABLE` in `scripts/regen-pages.py` |
| `gen-goals-page` | live, registered | same |
| `gen-features-page` | live, registered | same |
| `gen-work-lines` | page retired 2026-10-28; the script is only a plan reader for the goal tree | backlog #389; `RETIRED_FILES` in `scripts/explainer-serve.py` |
| `gen-dashboard` | deleted (PR #644) | backlog #474's Status cell; `RETIRED_FILES` |
| `/brief` | skill removed 2026-11-23 (PR #627) | backlog #478's Status cell |
| the `explain-*` skills | one left, `explain-topic` | `PAGE_SKILLS` in `scripts/check-explainer-delivery.py` |
| (not in the list) the goal tree | live, registered, the home page | `REGENERABLE` |

So the suite is **four generated pages, two kinds of hand-written page, one store and two frozen records**:

| # | Page | Kind | Producer |
|---|---|---|---|
| 1 | `/goal-tree` | generated | `scripts/goal-tree.py` |
| 2 | `/backlog-table` | generated | `scripts/gen-backlog-page.py` |
| 3 | `/features` | generated | `scripts/gen-features-page.py` |
| 4 | `/goals` | generated | `scripts/gen-goals-page.py` |
| 5 | a topic page | hand-written, composed | the `explain-topic` skill, `scripts/brief-compose.py` |
| 6 | a walkthrough page | hand-written, composed | the coordinator, `scripts/brief-compose.py` |
| 7 | `docs/asks/` | a store, not a page | the `needs-you` skill; shown inside page 1 |
| 8 | `/work-lines-archive`, `/dashboard-archive` | frozen | none; `RETIRED_FILES` redirects the old urls |

## 2. Each page: role, reader, one question, source, links

The questions for pages 1, 3 and 4 are the 2026-11-23 spec's own (its §3 table). The others are the
2026-11-02 spec's (its §2), with the dashboard and brief rows removed.

| Page | Role | Reader, moment | Its ONE question | Source of truth | Links out to |
|---|---|---|---|---|---|
| `/goal-tree` (**home**) | activity and history | owner, any time | What is happening under each goal, what waits on me, and what happened? | `docs/goal-threads.md`, git and `gh`, the in-flight ledger, `docs/asks/`, the node tree | a row → `/backlog-table`; a PR → GitHub; a node → `/goals`, `/features` |
| `/backlog-table` | the list of work | owner choosing next; agent filing or closing | What work exists that is not done, and what state is each item in? | `docs/backlog.md` | an item → its PR; an area → `/features` |
| `/features` | capability and gaps | anyone, before asking for something new | What can the system do, and what is open against each part? | `docs/features.md`, the rows its areas claim | a node → its rows, `/goals`, `/goal-tree` |
| `/goals` | definition | owner when direction is in question; agent placing new work | What is this name for, and what was decided about it? | `docs/features.md`, spec and plan headers, ADRs, the owner's requests | a node → its documents, `/features`, `/goal-tree` |
| a topic page | understanding | owner, wanting to understand, asking on the page | How does this one subject work? | the subject, read when written | its declared subject (backlog #475) |
| a walkthrough page | approval | owner, deciding on one document | What must I decide for this document to be approved? | the document it walks, at a named commit | that document; each choice's subject |
| `docs/asks/` | — | — | (none of its own: it is the source of the goal tree's NEEDS YOU) | one file per ask | — |
| the two archives | — | — | (none: frozen history) | — | — |

**The suite's one principle** stands, in the owner's words (2026-10-28 20:47): *"pages provides a
perspective view which contains links to other pages."*

## 3. Settled — what, and by which document

| Subject | Settled as | By |
|---|---|---|
| One question per page; link, never copy | the principle above | 11-02 spec, *In plain words* |
| `/goal-tree` is the home page | yes | 11-02 spec §1, R-open-4 |
| The backlog is the only place an item's state is decided | yes | 11-02 spec §1, R2 |
| `/goals`, `/features`, `/goal-tree` | **three views of ONE tree of named nodes**, in `docs/features.md`; the questions in §2 | 11-23 spec, D2 and D3, §3; ADR-0016 |
| The agenda | a section on top of `/goal-tree`, not a page | 11-23 spec §3.4 |
| The dashboard | retired; no change-log page | 11-24 spec, O1 |
| Asks | one file each in `docs/asks/`, read by the goal tree | 11-24 spec §2.3 |
| Work-lines | absorbed by the goal tree; archived | 11-02 spec §1, D2 |
| Briefs as a skill | dropped | the owner 2026-11-23 20:01, recorded in backlog #478 |
| Every key is a link, drawn by one function | built: `key_link`, `link_keys` in `scripts/page_markup.py` | 11-02 spec §3; backlog #470 closed |
| Pages rebuild on every merge | built | 11-02 spec §1, D3 |
| Tags are four closed facets: goal, area, kind, status | goal and area built; **status not built** (backlog #471) | 11-02 spec §4; 11-23 spec for the goal facet |
| "What changed since T" is a query on the goal tree | decided, **not built** (backlog #392) | 11-02 spec §1, R3 |
| An explainer declares its subject | decided, **not built** (backlog #475, backlog #476) | 11-02 spec §1, R7 |
| A check that no two pages declare one question | decided, built last, **not built** (backlog #479) | 11-02 spec §8, choice 9 |
| Where the explain pages and the backlog page live when shipped to another project | a separate goal (`harness-ships-elsewhere`); it moves producers, not page roles | explain-plugin wave-1 spec §3 |

**Which part of backlog #384 is superseded.** Its page list (§1 above). Its "consolidation decision": made
three times since, each by the owner — work-lines into the goal tree, the three goal pages into one tree,
the dashboard and briefs out. Its "five names in four vocabularies": ended by ADR-0016. What is left of the
row is §4's unbuilt rows and §6's five choices.

## 4. Overlaps that remain, and what is proposed

No further page merge or retirement is proposed. The overlaps left are inside pages:

| Overlap | Where | Proposed |
|---|---|---|
| "What needs the owner" was designed as two sets from two sources; it was built as one list from three | 11-02 spec D1 against `NEEDS_SOURCES` in `scripts/goal-tree.py` | ✍ §6 Q2 |
| "How much is open under this goal" is asked on `/features`, and backlog #768 adds it to `/goal-tree` | the 11-02 falsifier forbids a count off its owner page; the owner asked for the count | ✍ §6 Q3 |
| Walkthrough pages are still named `brief` | 19 of 39 page fragments in `docs/explainers/` carry `-brief-`; the skill of that name is gone | ✍ §6 Q4 |
| The node `dashboard-decisions` names a page that is retired | `docs/features.md` | ✍ §6 Q5 |
| The 11-02 spec and this one both describe the suite | two documents, one subject | ✍ §6 Q1 |

Mechanical corrections to open rows, proposed and not the owner's to decide: backlog #392 drops "each
change line links to its dashboard entry"; backlog #475's `goal:<slug>` and `feature:<slug>` subjects
become one `node:<slug>`; backlog #479's page list becomes §1's.

## 5. The gate — backlog #479, restated for today's pages

Each page type declares a question id and its sentence in one table, `PAGE_QUESTIONS`, beside `REGENERABLE`
and `PAGE_SOURCES` in the registered page runner (`scripts/regen-pages.py`), keyed by the same keys plus
`topic` and `walkthrough`. The 11-02 spec put it in `page_markup`; the runner is proposed instead because
wave 1 made that file the one place a project registers its pages, so the declaration travels with the
registration.

**FAILS IF** two page types declare the same id or the same sentence; or a key of `REGENERABLE` has no
entry; or a generated page shows a NEEDS YOU count, an open-PR list or a since-T control and is not
`/goal-tree`; or (if Q3-A is taken) a number that another page owns appears on a page as plain text and
not as a link to its owner.

**Bound:** it catches identical declarations and the listed restatements. Two differently worded questions
that overlap remain a review question.

**FAILS IF, for backlog #384 as a whole** (the row's own line, kept): a reader asks a status question and
two pages give different answers, or a page exists whose declared question another page also declares.

## 6. Questions for the owner — ANSWERED 2026-12-03

**The owner's answers (2026-12-03 20:43–20:45, on the walkthrough page) — each is the recommended option:**

| # | Answer |
|---|---|
| Q1 | A — this one; the 11-02 spec is kept as history |
| Q2 | A — two groups, re-sourced |
| Q3 | A — yes, when the same function computes it and it is a link to the owner page |
| Q4 | A — its own page type, named walkthrough |
| Q5 | A — rename to needs-you, old name kept as was |
| APPROVE | Approved with the answers above |

The questions as they were put to the owner follow, unchanged.

| # | Question | Options | Recommended |
|---|---|---|---|
| **Q1** | Which document is the suite's current design? | **A** this one; the 11-02 spec gets a note at its top saying so and is kept as history. **B** the 11-02 spec, with a third amendment note pointing here. **C** neither changes; this is a status note only | **A** — a reader of the 11-02 spec must apply two notes to an unrewritten body to learn which pages exist; that is the two-answers failure, in documents |
| **Q2** | NEEDS YOU: the two sets you asked for on 11-02 (*blocking now* / *waiting until picked*), or the one list that was built? | **A** two groups, re-sourced: *blocking now* = open ask files + owner-wait ledger entries + proposed node names; *waiting until picked* = needs-you backlog rows that no live entry references. Backlog #473 is rewritten to that. **B** one list as built, items tagged by source; backlog #473 closes. **C** leave backlog #473 as written and decide at its build | **A** — the two concerns were your own distinction; only the sources moved when the dashboard retired |
| **Q3** | May a page show a number another page owns? | **A** yes, when it is computed by the owner page's own function AND drawn as a link to the owner page (backlog #768 as filed). **B** no: a link with no number. **C** no rule; judge each case | **A** — you asked for the count on 11-30; "same function, drawn as a link" is checkable, so it can join §5's gate |
| **Q4** | What is a spec walkthrough page? | **A** its own page type, `walkthrough`, with its own question; new files are named `-walkthrough-`; old files keep their names. **B** a kind of topic page; one type. **C** keep calling it `brief` | **A** — its reader is deciding, not learning, and the name `brief` is a retired skill's |
| **Q5** | The node name `dashboard-decisions` | **A** rename to `needs-you`, with `was: dashboard-decisions`. **B** keep the name. **C** merge the node into `goal-tree` | **A** — the name is yours to pick; the page it names is gone, and "needs you" is what the page says |

Each of the five is reversible: Q1, Q4 and Q5 are names and notes; Q2 and Q3 change two open rows' text.

## 7. What was measured, and what was inferred

| Claim | Status | Source |
|---|---|---|
| Four registered generated pages | READ | `REGENERABLE`, `scripts/regen-pages.py`, at `585e7e79` |
| Three NEEDS YOU sources, plus proposed node names | READ | `NEEDS_SOURCES` and `needs_from_tree`, `scripts/goal-tree.py`, same commit |
| 19 `-brief-` and 20 `-topic-` page fragments | COUNTED | file names in `docs/explainers/`, same commit |
| Which rows are open or closed | READ | each row's first and Status cells in `docs/backlog.md`, same commit; no row was re-verified against code |
| What each earlier spec decided | READ | the cited sections; the owner's words were not re-checked against a transcript |
| That no further page should merge | ARGUED | §2: no two questions coincide; not tested with a reader |
| The served pages | NOT LOOKED AT | no server was started and no page was opened |

## Out of scope

Building any open row; the explain-plugin waves; any new page; retagging rows; rewriting the 11-02 spec's body.
