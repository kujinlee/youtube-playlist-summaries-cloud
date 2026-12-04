# The comprehensibility suite, re-baselined — the pages that exist today, what is settled, and five open choices

> **Anchor:** `comprehensibility-suite` — **ADR:** 0010, 0016
> **Goal:** Each status and explainer page answers one question under one design, so the project can be understood from its pages.

**Status:** 🟠 current — APPROVED by the owner 2026-12-03 20:44 on the walkthrough page, Q1–Q5 each answered A (the
recommended option; §6 records the answers). Adversarial review rounds 1 and 2 are FOLDED (round 1: Codex
CX1–CX7, Claude H1–H2, M1–M7, L1–L4; round 2: Codex R2-1–R2-8, every one caused by round 1's fold, so round 2's
fold uses the smallest mechanism the repository already has, and states a BOUND where a check would need a new
one; `docs/reviews/codex/comp-suite-spec-r1-codex.md`, `docs/reviews/claude/comp-suite-spec-r1-claude.md`,
`docs/reviews/codex/comp-suite-spec-r2-codex.md`); the review is IN PROGRESS — later rounds run before the plan,
and a finding that would change an answer goes back to the owner (one has: M5, §6 Q5). Nothing here is built.
Written 2026-12-02 while the owner was away. The walkthrough page is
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
page, what is settled and by which document (§2, §3). It puts the **five things nobody had decided** to the
owner (§6), and §5 and §6 then say exactly what each answer requires. It designs nothing new beyond those five.

**Vocabulary used below.** `status: needs-you` is the backlog STATUS facet value (backlog #471, not built).
NEEDS YOU is the goal tree's section. The node `needs-you` is the renamed `dashboard-decisions` (§6 Q5). The
three are kept apart in writing on purpose (round 1, M5).

## 1. The pages today — read from code at `09b913d6`, not from the backlog row

The row names seven producers. Three are gone and one changed its job.

| In backlog #384's list | Today | Evidence |
|---|---|---|
| `gen-backlog-page` | live, registered | `REGENERABLE` in `scripts/regen-pages.py` |
| `gen-goals-page` | live, registered | same |
| `gen-features-page` | live, registered | same |
| `gen-work-lines` | page retired 2026-10-28; the script is only a plan reader for the goal tree | backlog #389; `RETIRED_FILES` in `scripts/explainer-serve.py`; `open_plans` in `scripts/goal-tree.py` |
| `gen-dashboard` | deleted (PR #644) | backlog #474's Status cell; `RETIRED_FILES` |
| `/brief` | skill removed 2026-11-23 (PR #627) | backlog #478's Status cell |
| the `explain-*` skills | one left, `explain-topic` | `PAGE_SKILLS` in `scripts/check-explainer-delivery.py` |
| (not in the list) the goal tree | live, registered, the home page | `REGENERABLE` |

So the suite is **four generated pages, two kinds of hand-written page, one store, two frozen archives and
the frozen hand-written pages written before the gate**:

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
| 9 | the legacy hand-written pages: the fragments `LEGACY_UNTYPED` lists (§5: its first contents are the gate's PR's `docs/explainers/` fragments) | frozen, untyped | none (old status briefs from the retired `/brief` skill, and topic and walkthrough pages written before page types existed) |

**What the file names say today (round 1, M1 — re-counted at `09b913d6`).** 42 page fragments. By the
date-prefix rule, 24 are named `<date>-brief-…` and 18 `<date>-topic-…`; by substring, 24 carry `-brief-` and
21 carry `-topic-` (3 `-brief-` names also contain `-topic-`). 10 carry `walkthrough`: 9 of them are
`-brief-` and 1 is `-topic-` (`2026-11-03-topic-review-q0-walkthrough`). So **15 `-brief-` fragments are
neither a walkthrough nor a topic page**: they are status briefs from the retired skill. The command:

```bash
F=$(git ls-tree --name-only HEAD docs/explainers/ | grep '\.fragment\.html$' | sed 's#.*/##')
echo "$F" | wc -l                                          # 42
echo "$F" | grep -cE '^[0-9]{4}-[0-9]{2}-[0-9]{2}-brief-'   # 24 (prefix)
echo "$F" | grep -cE '^[0-9]{4}-[0-9]{2}-[0-9]{2}-topic-'   # 18 (prefix)
echo "$F" | grep -c -- '-topic-'                           # 21 (substring)
echo "$F" | grep walkthrough                               # 10 names
```

## 2. Each page: role, reader, one question, source, links, and what it must NOT show

The questions for pages 1, 3 and 4 are **revised from** the 2026-11-23 spec's (its §3 table; round 1, L3):
`/goal-tree` adds "what waits on me" because NEEDS YOU is on it, and `/features` says "each part" for "it".
The others are the 2026-11-02 spec's (its §2), with the dashboard and brief rows removed. **The sentences
in this table are the ones §5's `PAGE_QUESTIONS` holds**, word for word.

The *Must NOT show* column is taken from the 11-23 spec §3 (*Does NOT show*) and the 11-02 spec §2 (*Must
NOT restate*), less the retired pages' cells (round 1, M4). A number another page owns may appear only as
§5's Q3 clause allows.

| Page | Role | Reader, moment | Its ONE question | Source of truth | Links out to | Must NOT show |
|---|---|---|---|---|---|---|
| `/goal-tree` (**home**) | activity and history | owner, any time | What is happening under each goal, what waits on me, and what happened? | `docs/goal-threads.md`, git and `gh`, the in-flight ledger, `docs/asks/`, the node tree, the backlog's rows waiting on the owner | a row → `/backlog-table`; a PR → GitHub; a node → `/goals`, `/features` | a row's detail (backlog); a node's purpose beyond one line, or its documents (`/goals`) |
| `/backlog-table` | the list of work | owner choosing next; agent filing or closing | What work exists that is not done, and what state is each item in? | `docs/backlog.md` | an item → its PR; an area → `/features` | progress on an item, or what changed since T (`/goal-tree`); how it was built (the PR); the NEEDS YOU count |
| `/features` | capability and gaps | anyone, before asking for something new | What can the system do, and what is open against each part? | `docs/features.md`, the rows its areas claim | a node → its rows, `/goals`, `/goal-tree` | a gap's detail (the row); intent, decisions, requests (`/goals`) |
| `/goals` | definition | owner when direction is in question; agent placing new work | What is this name for, and what was decided about it? | `docs/features.md`, spec and plan headers, ADRs, the owner's requests | a node → its documents, `/features`, `/goal-tree` | what is built, and the open-gap counts (`/features`); activity, what is in flight (`/goal-tree`) |
| a topic page | understanding | owner, wanting to understand, asking on the page | How does this one subject work? | the subject, read when written | its declared subject (backlog #475) | status (`/goal-tree` or `/backlog-table`) |
| a walkthrough page | approval | owner, deciding on one document | What must I decide for this document to be approved? | the document it walks, at a named commit | that document; each choice's subject | current state, and any count a generated page computes (the 11-02 *brief* row's cell, carried to its successor) |
| `docs/asks/` | — | — | (none of its own: it is a source of the goal tree's NEEDS YOU) | one file per ask | — | — |
| the two archives; the legacy hand-written pages | — | — | (none: frozen history) | — | — | — |

The legacy status briefs once had a question in the 11-02 spec §2 (*"Where did one body of work stand on
day D, and what decision did it need then?"*). Its skill is gone, so the question is **retired with it**
and no live page declares it (round 1, H2).

**Legacy pages are still readable, so the reader-level test covers them (round 2, R2-6).** A frozen page has
no question of its own, but a reader can still open one and take it as a current answer. Two rules, using what
exists:
- **The review reads them.** §5's architecture-review step reads every page TYPE and also every legacy page a
  live page links to (an `href` on a built generated page, or in a typed fragment, naming a `LEGACY_UNTYPED`
  file). **FAILS IF** an architecture review record after the plan names the types it read and not the linked
  legacy pages, or does not say none were linked.
- **BOUND, not built:** a legacy page carries no "historical" banner. Its file name starts with its date, and
  that is all that marks it. A legacy page opened directly (not through a link) is outside the review. The
  lagging observation is backlog #384's own: a reader takes a legacy page's answer as current and it differs
  from a live page's. Adding a banner is new work, not part of this spec.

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
| The dashboard | retired; it does not survive even as a change log | 11-24 spec §1.3 (O1 supersedes the 11-02 R3 *pure change log*) |
| Asks | one file each in `docs/asks/`, read by the goal tree | 11-24 spec §2.3 |
| Work-lines | absorbed by the goal tree; archived | 11-02 spec §1, D2 |
| Briefs as a skill | dropped | the owner 2026-11-23 20:01, recorded in backlog #478 |
| Every key is a link, drawn by one function | built: `key_link`, `link_keys` in `scripts/page_markup.py` | 11-02 spec §3; backlog #470 closed |
| Pages rebuild after a merge | built as an **attempted** rebuild, **for a merge a session runs as `gh pr merge`** only: `.claude/hooks/regen-pages.sh` fires on a Bash command whose text contains it and hands the payload to `scripts/regen-pages.py --hook`. It never blocks and always exits 0; each generator has its own timeout, one failing does not stop the others, and every page NOT rebuilt is named in the hook's output. A merge in the GitHub UI or another clone is not rebuilt (round 1, CX5; round 2, R2-7) | 11-02 spec §1 D3, and its §5 *A page being current* row, which states the limitation |
| Tags are four closed facets: goal, area, kind, status | goal and area built; **status not built** (backlog #471) | 11-02 spec §4; 11-23 spec for the goal facet |
| "What changed since T" is a query on the goal tree | decided, **not built** (backlog #392) | 11-02 spec §1, R3 |
| An explainer declares its subject | decided, **not built** (backlog #475, backlog #476) | 11-02 spec §1, R7 |
| A check that no two pages declare one question | decided, built last, **not built** (backlog #479) | 11-02 spec §8, choice 9 |
| Where the explain pages and the backlog page live when shipped to another project | a separate goal (`harness-ships-elsewhere`). **INFERRED**, not cited: that it moves producers and not page roles (the explain-plugin wave-1 spec §3 is a component scope list and does not say so; round 1, L4) | explain-plugin wave-1 spec §3 |

**FAILS IF (the freshness row, as built — an attempt, not a guarantee):** a session runs `gh pr merge`, and
afterwards a generated page is served that was built from a tree older than that merge **while the hook's
output for that merge did not name the page as not rebuilt**. A page the hook named as not rebuilt (a
generator failed or timed out) is the hook working as built: it is stale and said so, once, in a channel the
session reads. A merge outside a session is a stated limit, not a failure.

**BOUND (what `/_stale` does not see):** the server's `/_stale` banner compares a page with the files its
`PAGE_SOURCES` entry in `scripts/regen-pages.py` lists (a directory only where the server's `DIR_SOURCES`
admits it: `docs/asks`). A change to a page's input that is not listed — git or `gh` state for `/goal-tree`, the
in-flight ledger, a generator's own code — is not marked. The lagging observation: a served page that differs from a fresh build while no
banner shows.

**Which part of backlog #384 is superseded.** Its page list (§1 above). Its "consolidation decision": made
three times since, each by the owner — work-lines into the goal tree, the three goal pages into one tree,
the dashboard and briefs out. Its "five names in four vocabularies": ended by ADR-0016. What is left of the
row is §4's unbuilt rows and §6's five answers, made exact in §5 and §6.

## 4. Overlaps that remain, and what is proposed

No further page merge or retirement is proposed. The overlaps left are inside pages:

| Overlap | Where | Proposed |
|---|---|---|
| "What needs the owner" was designed as two sets from two sources; it was built as one list from the three `NEEDS_SOURCES` (`asks`, `ledger`, `backlog`) **plus a fourth input**, the tree's proposed names (`needs_from_tree`), merged by `consolidate` (round 1, CX7) | 11-02 spec D1 against `scripts/goal-tree.py` | ✍ §6 Q2, made exact in §6.1 |
| "How much is open under this goal": owned by `/features`; **already shown on `/goal-tree`** since backlog #768 closed 2026-12-02 (PR #683), as a link to `/features#goal-<slug>`, the count being `len` of a node's list from `gen-features-page`'s own `open_rows_by_node` (printed by `goal-tree.py`'s `open_rows_line`; §5 names the pipeline). The 11-02 falsifier (§7, *A page is a perspective*) already allowed a count drawn **as a link**; Q3-A adds the *same function* clause. Q3-B would have reverted PR #683, and the question as put did not say so (round 1, M2) | `/goal-tree` and `/features` | ✍ §6 Q3, made exact in §5 |
| Walkthrough pages, and the old status briefs, are named `brief` | §1's count: 9 of the 10 walkthroughs and all 15 status briefs carry `-brief-`; `brief-compose.py`'s `main` defaults its output to `<date>-brief-<slug>.html` | ✍ §6 Q4, made exact in §6.2 |
| The node `dashboard-decisions` names a page that is retired | `docs/features.md` | ✍ §6 Q5 |
| The 11-02 spec and this one both describe the suite | two documents, one subject | ✍ §6 Q1 |

**Mechanical corrections, proposed and not the owner's to decide.** Each is one edit, with its FAILS IF
(round 1, L2):

| Correction | FAILS IF |
|---|---|
| Backlog #392 drops "each change line links to its dashboard entry" | backlog #392's row still contains `dashboard entry` |
| Backlog #475's `goal:<slug>` and `feature:<slug>` subjects become one `node:<slug>` | backlog #475's row still contains `goal:<slug>` or `feature:<slug>` |
| Backlog #479's page list becomes §1's | backlog #479's row names `gen-dashboard`, the dashboard, or a brief page type |
| Backlog #473 is rewritten to §6.1 | backlog #473's row still contains `row: N`, `owner-wait` entries as its predicate, or `needs_from_dashboard` |
| `PAGE_SOURCES["goals"]` in `scripts/regen-pages.py` names `docs/features.md`, the file `gen-goals-page.py` reads; it names `docs/roadmap-to-launch.md` today, which that script never reads, so `/_stale` watches the wrong file (round 1, M7) | a path in `PAGE_SOURCES["goals"]` does not occur in `scripts/gen-goals-page.py`, or `docs/features.md` is not in it |

## 5. The gate — backlog #479, restated for today's pages

**Page types.** Six: the four `REGENERABLE` keys (`goal-tree`, `backlog-table`, `features`, `goals`), plus
`topic` and `walkthrough`. Section 1's row 9 is not a type: those pages are frozen and listed, below.

**Where each declaration lives (round 1, M6).**
- The four generated pages: `PAGE_QUESTIONS`, a module-level literal dict in the registered page runner
  (`scripts/regen-pages.py`), beside `REGENERABLE` and `PAGE_SOURCES`, keyed by the same keys; each value is
  `(question_id, sentence)`. It travels with the project's registration because these pages are the
  project's.
- `topic` and `walkthrough`: `PAGE_TYPES`, a module-level literal dict in `scripts/brief-compose.py`, their
  one producer, same value shape. They ship with the composer, so no project's runner re-declares them.
- **Reader: the new gate script only**, reading both literals from source with `ast`, as `register_pages`
  reads the runner. The server is unchanged: `_TABLES` in `scripts/explainer-serve.py` stays the three
  tables it fills.
- **FAILS IF** adding `PAGE_QUESTIONS` to the runner makes `register_pages` refuse it (the runner's own
  suite case over the real tables shows this).

**How a hand-written page declares its type (round 1, CX3 + H2; round 2, R2-1).** The type is a meta tag
in the page's FRAGMENT, `<meta name="page-type" content="topic|walkthrough">`, and the gate reads it there,
never from the file name (Q4-A keeps old names, so a name cannot carry it). `brief-compose.py` gains an
OPTIONAL `--type topic|walkthrough`, and has two modes, told apart by `--out`, which already exists:
- **A new hand-written page** — no `--out`, so the composer names the file itself. `--type` is REQUIRED here:
  without it the composer refuses and writes nothing. With it, the composer writes the meta into the fragment
  it saves beside the page (and so into the page) and names the default output `<date>-<type>-<slug>.html`
  (§6.2).
- **A composition with `--out`** — the four generators (`goal-tree.write_page`, `gen-backlog-page`,
  `gen-features-page`, `gen-goals-page`, each passing `--out` to lift the Ask tray) and the in-page answer's
  recompose (`ask_answerer.compose_with_brief_compose`). `--type` is optional: without it the composer writes
  the fragment's content as given, so a generated page gets no type meta (its type is its `REGENERABLE` key)
  and a recomposed typed page keeps the meta its fragment already carries. With it, the meta is written as
  above.

The plan lists every invocation by `grep -rn 'brief-compose.py' scripts .claude .agents` and states the mode
of each. Read at `bda42b5c`: the five above pass `--out`; two do not and gain `--type` — the composer
command in `.agents/skills/shared/explainer-delivery.md`, and the first-page case in
`scripts/check-explain-wave1.py` (`--slug first-page`, no `--out`).

**FAILS IF:** the composer writes a page when neither `--type` nor `--out` is given; any of the five `--out`
callers' existing self-test cases goes red, or its composed page loses its tray; a recompose of a fragment
carrying a `page-type` meta writes a page without it; a page composed with `--type walkthrough` has no
`page-type` meta in its fragment.

**BOUND:** a hand-written page composed with `--out` and no `--type` is untyped and the composer does not
refuse it. The gate below catches it when its fragment is committed to `docs/explainers/`, not before.

**Existing pages: a frozen list, ratcheted against the merge base (round 2, R2-4).** `LEGACY_UNTYPED` is a
literal list of fragment file names in the gate script. A listed fragment needs no meta.
- **Its first contents** are written by the plan's task that creates the gate: every `*.fragment.html` that
  `git ls-tree --name-only HEAD docs/explainers/` lists on that branch, generated by that command and committed
  with it, so the reviewers of that PR review the list as a diff. At `bda42b5c` that command lists 42.
- **It may only shrink**, checked the way `check-ask-store.f1_problems` checks the ask store: with `--base
  <ref>` the gate reads `LEGACY_UNTYPED` from the gate script at `git merge-base <ref> HEAD` (through `git
  show`, parsed with `ast`) and refuses any name at HEAD that is not in that set. CI runs it with `--base
  "origin/$GITHUB_BASE_REF"`, as it runs `check-ask-store.py`.
- **A rename** is a new name: refused, so a renamed legacy page must be typed. **A deletion** removes the name,
  which is a shrink and allowed.
- **No gate script at the merge base** (the PR that creates it): the ratchet has nothing to compare and says
  so in its output; that PR's list is checked by review only. **A merge base that cannot be read**, or a gate
  script there that cannot be parsed: CANNOT RUN, never a pass.

**Owned numbers (round 1, CX2 + M3; round 2, R2-3).** A literal `OWNED_COUNTS` in the gate script lists each
number one page owns and another page may show. Today it has ONE entry, and it is exactly this:
- **The quantity:** for one node of `docs/features.md`, the number of its open primary backlog rows — `len` of
  that node's list in `gen-features-page.open_rows_by_node(nodes, backlog_text)`; `None` when the node claims
  no area (`NO_AREA`), and absent when the slug is no node.
- **Owner page:** `/features`, whose card for that node lists those rows and prints their count
  (`gen-features-page.rendered_gap_counts` reads both back from the built page).
- **Borrower:** `/goal-tree`, in `p.open-rows`, as the text *"M open on /features"*, inside an `<a>` whose href
  is `/features#goal-<slug>`. Its producer pipeline today: `goal-tree.read_open_rows` calls
  `open_rows_by_node`; `_open_rows_for` passes each node's list to `open_rows_line`, which prints `len(gaps)`.
  The same line's *"N open backlog rows not shown here"* is `/goal-tree`'s OWN number (the rows no thread on
  the page names), and the per-severity tally beside it is `gap_counts` over that subset; neither is the
  borrowed number.

What the gate checks, for each `OWNED_COUNTS` entry: it builds both pages from ONE fixture tree and backlog,
at two fixtures with DIFFERENT counts for the same node, plus a node with 0 open rows, a `NO_AREA` node and a
slug that is no node. **FAILS IF:** the borrowed number for a node differs from the owner page's number for
that node; it is not inside an `<a>` whose href is on the owner page; a 0-row node's line is missing (a goal
with nothing open must read as 0); a `NO_AREA` node or a non-node slug draws a number rather than
`gen-features-page.NO_AREA` or `goal-tree.NOT_A_NODE`.

**BOUND, stated rather than gated:** the check is on rendered VALUES. A borrower that computes the same
number its own way passes it at these fixtures; "computed by the owner page's own function" (Q3-A) is read in
review, against the pipeline named above, not proven by the gate. The round 1 idea of an `ast` check for a
call in the borrowing module is dropped: an unused call beside an independent count passes it. The lagging
observation is a backlog shape the fixtures do not cover, where the two pages show different numbers.

**FAILS IF (the declarations and the pages)** any one of these holds:
- two page types declare the same id, or the same sentence;
- a `REGENERABLE` key, `topic` or `walkthrough` has no declaration, or a declaration names a type that is none
  of the six;
- a declared sentence does not occur, character for character, in §2's *Its ONE question* column of this
  spec (the gate reads this file; round 2, R2-5);
- a fragment in `docs/explainers/` that is not in `LEGACY_UNTYPED` has no `page-type` meta, has one naming an
  unknown type, or has two;
- with `--base`, `LEGACY_UNTYPED` holds a name its merge-base copy does not;
- a built generated page other than `/goal-tree` contains a `<section class="needs …">` (the NEEDS YOU
  section `goal-tree.needs_html` draws) or a `<section class="agenda…">` (the agenda);
- any input the gate reads — a declaration file, this spec, a fragment, a built page, the merge base — cannot
  be read or parsed: the gate says CANNOT RUN and exits non-zero, never passes.

**What the *Must NOT show* column contributes, made concrete (round 2, R2-5).** Only the two elements above
are observable today: each is a section one producer draws under a class no other producer uses. The other
cells (a row's detail, a node's documents, progress on an item, intent and decisions, current state, how
something was built) have no element that marks them, and the since-T control and the open-PR list are not
built (backlog #392). Those cells are a BOUND: read at each architecture review, below. When a build adds an
element that marks one of them (backlog #392's control, for one), that build adds it to this list.

**Negative cases the gate's self-test must hold** — one per independent condition above, each a fixture that
must fail: same id; same sentence; a missing declaration for each of the six; an unknown type; a sentence not
in §2; a fragment with no meta, with an unknown type, with two metas; a name added to `LEGACY_UNTYPED` with
its page in one commit (R2-4's case); a renamed legacy fragment; the NEEDS YOU section on `/features`; the
agenda on `/backlog-table`; each unreadable input; and, for `OWNED_COUNTS`, a borrower whose linked number is
off by one at the second fixture only, one whose number is unlinked, and one that drops the 0-row line.

**Bound:** the gate catches identical declarations, the two listed elements and the declared owned numbers.
A number not in `OWNED_COUNTS`, the *Must NOT show* cells above, and two differently worded questions that
overlap remain a review question: at each architecture review, the reviewer reads §2's question column
against every page type, and the linked legacy pages (§2), and records any pair one reader could take as the
same question.

**FAILS IF, for backlog #384 as a whole** (the row's own line, verbatim; round 1, CX4 + L1): *"after the
spec, a reader asks a status question and two pages give different answers, or a page exists whose stated
question another page also answers."* This is a reader-level observation; the gate above checks only its
textual part.

## 6. Questions for the owner — ANSWERED 2026-12-03

**The owner's answers (2026-12-03 20:43–20:44, on the walkthrough page) — each is the recommended option:**

| # | Answer |
|---|---|
| Q1 | A — this one; the 11-02 spec is kept as history |
| Q2 | A — two groups, re-sourced |
| Q3 | A — yes, when the same function computes it and it is a link to the owner page |
| Q4 | A — its own page type, named walkthrough |
| Q5 | A — rename to needs-you, old name kept as was |
| APPROVE | Approved with the answers above |

**Q5 is with the owner again.** The round-1 finding M5 (the slug `needs-you` is already the `status:
needs-you` facet value, a document state and a skill name) is with the owner as the ask
`docs/asks/2026-12-04-needs-you-node-name.md`, and this spec follows that ask's recommended option (keep
`needs-you`, and write every status use as `status: needs-you`) until the owner answers.

The questions as they were put to the owner follow. The one edit is Q2-A's status-sense *needs-you*,
qualified as `status: needs-you` under that ask.

| # | Question | Options | Recommended |
|---|---|---|---|
| **Q1** | Which document is the suite's current design? | **A** this one; the 11-02 spec gets a note at its top saying so and is kept as history. **B** the 11-02 spec, with a third amendment note pointing here. **C** neither changes; this is a status note only | **A** — a reader of the 11-02 spec must apply two notes to an unrewritten body to learn which pages exist; that is the two-answers failure, in documents |
| **Q2** | NEEDS YOU: the two sets you asked for on 11-02 (*blocking now* / *waiting until picked*), or the one list that was built? | **A** two groups, re-sourced: *blocking now* = open ask files + owner-wait ledger entries + proposed node names; *waiting until picked* = `status: needs-you` backlog rows that no live entry references. Backlog #473 is rewritten to that. **B** one list as built, items tagged by source; backlog #473 closes. **C** leave backlog #473 as written and decide at its build | **A** — the two concerns were your own distinction; only the sources moved when the dashboard retired |
| **Q3** | May a page show a number another page owns? | **A** yes, when it is computed by the owner page's own function AND drawn as a link to the owner page (backlog #768 as filed). **B** no: a link with no number. **C** no rule; judge each case | **A** — you asked for the count on 11-30; "same function, drawn as a link" is checkable, so it can join §5's gate |
| **Q4** | What is a spec walkthrough page? | **A** its own page type, `walkthrough`, with its own question; new files are named `-walkthrough-`; old files keep their names. **B** a kind of topic page; one type. **C** keep calling it `brief` | **A** — its reader is deciding, not learning, and the name `brief` is a retired skill's |
| **Q5** | The node name `dashboard-decisions` | **A** rename to `needs-you`, with `was: dashboard-decisions`. **B** keep the name. **C** merge the node into `goal-tree` | **A** — the name is yours to pick; the page it names is gone, and "needs you" is what the page says |

Each of the five is reversible: Q1, Q4 and Q5 are names and notes; Q2 and Q3 change two rows' text (#473 open;
#768 closed, its rule carried into §5).

### 6.1 Q2-A, made exact — the rewritten backlog #473 (round 1, CX1 + H1)

Nothing below changes Q2-A's two groups or their sources; it fixes each word the answer left open, using
mechanisms that exist today wherever one does.

**The sources and their predicates.**
- **An open ask:** an ask in `docs/asks/` that `check-ask-store.read_asks` returns, read through
  `goal-tree.needs_from_asks`.
- **An owner-wait ledger entry:** an in-flight entry that `session-state.waits_on_owner` accepts (`what`
  starts `WAITS-ON-OWNER:`), read through `goal-tree.needs_from_ledger`. NOT `session-state.entry_kind ==
  "owner-wait"`: `goal-tree.is_parked` reads that declared kind as parked work, not as a question.
- **A proposed node name:** `goal-tree.needs_from_tree`.
- **A backlog row waiting on the owner:** an open row for which `goal-tree.needs_owner` is true (the
  `NEEDS-OWNER` / `NEEDS-OWNER-ACTION` marker, not followed by `answered`). When backlog #471 builds the
  status facet, the predicate becomes `status: needs-you`; #471 is NOT a dependency of #473.
- **A live entry** is an open ask or an owner-wait ledger entry. Proposed names never reference a row.

**The reference (round 2, R2-2: defined as what `consolidate` actually merges).** A live entry REFERENCES a
row exactly when `consolidate` merges it into that row's item. Read from the code, that is when all of these
hold:
- the entry's text has exactly one DISTINCT `(row, kind)` pair matching `IDENTITY` (`decision: backlog #N` or
  `action: backlog #N`), read by `goal-tree.identity`, which collects the pairs into a set — so the same token
  written twice is one identity and still references; two different pairs reference nothing;
- that kind equals the entry's own kind, assigned by its source: an ask is always `decision`
  (`needs_from_asks`); a ledger entry is `action` when its text after `WAITS-ON-OWNER:` starts `ACTION:`, else
  `decision` (`needs_from_ledger`). When they differ, `goal-tree._item` drops the identity and records a
  `conflict`;
- a listed row's item has the same `(row, kind)`: the row's kind is `action` when its marker is
  `NEEDS-OWNER-ACTION`, else `decision` (`needs_from_backlog`). An entry naming a row of the other kind, or a
  row that is not waiting on the owner, matches no item.

The 11-02 spec's new `row: N` ledger field is NOT added. A bare `backlog #N` in prose is not a reference.

**An entry that names a row but does not reference it** — a kind conflict, a kind mismatch with the row, two
different identities, or a row not listed — stays its own item in *blocking now*, as `consolidate` leaves it
today; a kind conflict shows its `conflict` text, as `_item` records it. The row's own item is unaffected:
it stays in *waiting until picked* if it waits on the owner.

**The groups.** Over `consolidate`'s output:
- *blocking now* = every item whose own source is `asks`, `ledger` or the tree, and every row's item with at
  least one merged source in its `also`;
- *waiting until picked* = every row's item (source `backlog`) whose `also` is empty.

**Transitions.**
- When a live entry stops being live (the ask is answered, the ledger entry removed), its row's item returns
  to *waiting until picked* on the next build — if the row is still waiting on the owner.
- An answer to an ask that references a row is written to that row (`NEEDS-OWNER answered`, or the row
  closed) **in the same commit** as the ask's answer. So the row leaves both groups at once, and an answered
  item never shows as *waiting until picked*. This keeps the 11-02 spec's *answering is ordered* rule on the
  new sources.

**Unreadable sources.** As today, a source that cannot be read is NOT READ and named (`needs_not_read`),
never empty. An unreadable ask or ledger source makes BOTH groups NOT READ: a row's group depends on whether
an entry references it. An unreadable backlog makes *waiting until picked* NOT READ; *blocking now* is still
shown, with an ask's identity left unmerged.

**FAILS IF:**
- an item appears in both groups;
- an open ask, an owner-wait ledger entry, a proposed name or a row waiting on the owner appears in neither;
- a row appears in *waiting until picked* while a live entry references it (as defined above);
- a row leaves *waiting until picked* while no live entry references it and the row still waits on the owner —
  each of these must leave it there: an entry whose prose only mentions `backlog #N`; an ask declaring
  `action: backlog #N` (a kind conflict); a ledger `decision` naming a `NEEDS-OWNER-ACTION` row (a kind
  mismatch); an entry declaring two different rows;
- an entry that names a row without referencing it is in neither group, or a kind conflict is shown without
  its `conflict` text;
- an entry carrying the same identity token twice does not reference its row;
- an ask whose answer is recorded leaves its row in *waiting until picked*;
- a group whose source could not be read shows as empty rather than NOT READ;
- a page other than `/goal-tree` shows the NEEDS YOU count.

### 6.2 Q1, Q4 and Q5, each with its FAILS IF (round 1, L2 + CX6)

- **Q1-A.** The 11-02 spec's Status becomes `⛔ obsolete` (`check-goal-status.STATES`: the thread is dead,
  its question is not) with a pointer to this spec, and one note at its top saying this spec is the suite's
  current design. **FAILS IF** the 11-02 spec's Status is not `⛔ obsolete`; or its first 18 lines
  (`check-goal-status.HEAD_LINES`) carry no path to this file; or no line among those 18 holds both that path
  and the words `current design` (round 2, R2-8: a bare path, or a path under "see also", does not say which
  document is current).
- **Q4-A.** `brief-compose.py`'s `main` requires `--type topic|walkthrough` when it names the file itself
  (no `--out`; §5 gives both modes, round 2, R2-1) and then names its default output
  `<date>-<type>-<slug>.html`; `.agents/skills/shared/explainer-delivery.md`'s composer command gains
  `--type`. **FAILS IF** `brief-compose.py` writes a page when neither `--type` nor `--out` is given; or its
  default output name for `--type walkthrough` does not contain `-walkthrough-`; or a fragment added to
  `docs/explainers/` after the plan's merge carries `-brief-` in its name.
- **Q5-A**, under the ask above. **FAILS IF** `docs/features.md` has no node `needs-you` carrying
  `was: dashboard-decisions`; or `check-features.resolve` does not resolve `dashboard-decisions` to
  `needs-you`; or this spec uses the facet value as a bare `needs-you`.

## 7. What was measured, and what was inferred

| Claim | Status | Source |
|---|---|---|
| Four registered generated pages | READ | `REGENERABLE`, `scripts/regen-pages.py`, at `09b913d6` |
| Three NEEDS YOU sources, plus proposed node names | READ | `NEEDS_SOURCES`, `needs_from_tree`, `consolidate`, `IDENTITY`, `scripts/goal-tree.py`, same commit |
| Owner-wait predicate | READ | `session-state.waits_on_owner`; `goal-tree.is_parked` for the declared kind |
| 42 fragments; 24 `-brief-` and 18 `-topic-` by prefix; 10 walkthroughs | COUNTED | §1's command, at `09b913d6` |
| Backlog #768 is built, as a link, by the owner page's functions | READ | backlog #768's Status cell; `open_rows_line` and `read_open_rows` in `scripts/goal-tree.py` |
| `PAGE_SOURCES["goals"]` names a file `gen-goals-page.py` never reads | COUNTED | `grep -c roadmap-to-launch scripts/gen-goals-page.py` = 0 |
| The rebuild hook's trigger | READ | `.claude/hooks/regen-pages.sh`'s header |
| `brief-compose.py`'s default name | READ | `--out`'s help and the default in `main` |
| The composer's callers and which pass `--out` | READ | `grep -rn 'brief-compose.py' scripts .claude .agents` at `bda42b5c`; each call site named in §5 |
| What `consolidate` merges: one distinct `(row, kind)`, kinds by source, conflicts kept | READ | `identity`, `_item`, `needs_from_asks`, `needs_from_ledger`, `needs_from_backlog`, `consolidate` in `scripts/goal-tree.py`, same commit |
| The borrowed count's pipeline | READ | `read_open_rows`, `_open_rows_for`, `open_rows_line` in `scripts/goal-tree.py`; `open_rows_by_node`, `rendered_gap_counts` in `scripts/gen-features-page.py` |
| The merge-base ratchet pattern | READ | `check-ask-store.f1_problems` and its `--base` step in `.github/workflows/ci.yml` |
| The rebuild hook never blocks and names pages not rebuilt | READ | `.claude/hooks/regen-pages.sh`'s header |
| Which rows are open or closed | READ | each row's first and Status cells in `docs/backlog.md`, same commit; no row was re-verified against code |
| What each earlier spec decided | READ | the cited sections; the owner's words were not re-checked against a transcript |
| That no further page should merge | ARGUED | §2: no two questions coincide; not tested with a reader |
| The served pages | NOT LOOKED AT | no server was started and no page was opened |

## Out of scope

Building any open row; the explain-plugin waves; any new page; retagging rows; rewriting the 11-02 spec's
body (Q1-A adds a note and changes its Status only).
