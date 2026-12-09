# The comprehensibility suite — implementation plan (slices S1–S4)

> **Anchor:** `comprehensibility-suite` — **ADR:** 0010, 0016
> **Goal:** Each status and explainer page answers one question under one design, so the project can be understood from its pages.

**Status:** 🟠 current — DRAFT plan, written 2026-12-09 from the approved spec
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` at `0196e969` (owner approved 2026-12-03 20:44,
Q1–Q5 each A, spec §6; confirmed again 2026-12-09 10:37). Phase 2: dual adversarial review to convergence or the
round cap (`docs/review-method.md` §0 Q4c) before any task is dispatched. Nothing is built.

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax. Read the spec section each task
> names before writing code: the plan states decisions, the spec states reasons.

**Goal:** The five owner answers are true in the repository: one current suite spec, NEEDS YOU in two groups that
miss nothing waiting on the owner, the borrowed count gated, `walkthrough` a page type that shows its approval
state, the node renamed `needs-you`, and one gate over the six page types.

**Architecture:** The spec states properties; this plan picks each mechanism (spec Status line, Phase 6 direction
(b)). Three decisions carry the plan. (1) A NEEDS YOU item's group is DERIVED from `consolidate`'s output by one
pure function, never stored. (2) A hand-written page's type is declared ONCE, in its fragment, and the composer
only reads it. (3) A walkthrough's approval state is read from the walked document's `**Status:**` paragraph when
the page is VIEWED, by the explainer server, so approving a document needs no recompose and there is no second copy.

**Tech stack:** Python 3.12, standard library; each script's own `--self-test` with its `case(name, got, want)`
helper; mutation manifests in `scripts/mutations/*.json`, pinned in `scripts/mutations/expected_mutations.py`.

**Spec:** `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`. Filed review findings this plan
settles: backlog #813 (three items) — see *How the filed findings are settled*. Backlog #814 is NOT built here.

## What was measured for this plan (2026-12-09, at `0196e969`)

| Claim | Value | Source |
|---|---|---|
| Composed pages tracked under `docs/explainers/` | 84; 44 with no fragment; 42 fragments, 2 with no page | names from `git ls-files docs/explainers`, counted by the spec §1 rule (`*.html` less `*.fragment.html`) |
| Pages whose name contains `-brief-` / `walkthrough` | 55 / 10 | same listing |
| Living documents whose Status is `needs-you` | 4 of 214 | `check-goal-status.living_documents()`: three dated 2026-10-19 (`memory-recall-S1-worksheet`, `memory-recall-survey`, `rounds-to-convergence-is-rising-design`) and the 2026-11-02 suite spec |
| Documents whose Status paragraph matches the approval form of Task 9 | 3 of 214 | the regex of Task 9 over the first `HEAD_LINES` lines: the 11-09 observed-reach spec, the 11-24 dashboard-retire spec, this plan's spec |
| Specs whose Status opens `**Status: APPROVED by the owner <date> <time>` (bold not closed after the colon) | 2: the 12-02 explain-wave-2 spec and the 12-03 concurrency-control spec | `grep -n -i -m3 status` on each; `STATUS_LINE` does not match this form, so `parse_status` reads no state from them |
| Walkthroughs the owner answered again on 2026-12-09 | 3: comprehensibility-suite, explain-wave2, concurrency-control | the owner's messages of 10:38, 10:43 and 10:46 as the session capture records them (recorded, not proven) |
| Documents anchored to `dashboard-decisions` | 0 | `grep` for the `Anchor:` header naming it under `docs/` |
| `PAGE_SOURCES["goals"]` | still `docs/roadmap-to-launch.md` | `PAGE_SOURCES` in `scripts/regen-pages.py` |
| Mutation pins | `goal-tree.py` 702, `brief-compose.py` 150, `explainer-serve.py` 257, `page_markup.py` 87, `check-goal-status.py` 16, `check-features.py` 79, `regen-pages.py` 68 | `scripts/mutations/expected_mutations.py` |
| Mutation manifests | 113 | `ls scripts/mutations/*.json` |
| Self-test case counts of the scripts above | not measured | no suite was run for this plan |
| The served pages | NOT LOOKED AT | no server was started |

## Global constraints

- **Status-sense wording.** The facet value is always written `status: needs-you`; the node is `needs-you`; the
  section is NEEDS YOU (spec *Vocabulary*; the ask `docs/asks/2026-12-04-needs-you-node-name.md`, answered).
- **The six page types** are exactly `goal-tree`, `backlog-table`, `features`, `goals`, `topic`, `walkthrough`
  (spec §5). Their sentences are spec §2's question column, copied verbatim.
- **`goal-tree.consolidate` is the canon** for what references a row (spec §6.1). No task changes it or `identity`,
  `_item`, `needs_from_asks`, `needs_from_ledger`, `needs_from_backlog`.
- **The composer changes only where Task 8 says.** A call that passes `--out` and a fragment with no type
  declaration (the four generators, `ask_answerer.compose_with_brief_compose`, `--reship-seed`) writes the bytes
  it writes today.
- **No legacy page is rewritten** except the four Task 10 pages.
- **A quote is never rewritten:** owner request lines in `docs/goal-threads.md` keep their words.
- **A mutation is a two-file edit.** A task that edits a manifested script edits its manifest and its pin in the
  same commit; run the anchor resolve (`docs/superpowers/plans/2026-11-24-dashboard-retire.md` → *The anchor
  resolve*) over ALL manifests after every task.
- **After any edit to `docs/backlog.md`** run `python3 scripts/gen-backlog-page.py --self-test`.
- **Cite symbols, never line numbers.** No single command over about 270 seconds; sweep one script at a time
  (`python3 scripts/check-plan-code.py --mutate . --only <script>`). Each slice opens as a DRAFT PR at its first
  commit. Commit explicit paths with `git commit -F -`.

## Slices

| Slice | Tasks | Branch | Mergeable alone because |
|---|---|---|---|
| S1 names and notes | 1–3 | `comp-suite-s1-names` | documents, one node name, one table entry |
| S2 NEEDS YOU | 4–6 | `comp-suite-s2-needs` | additive source, then a regrouping of one section |
| S3 page types | 7–10 | `comp-suite-s3-types` | a registry, a composer read, a server endpoint |
| S4 the gate (built last, backlog #479) | 11–13 | `comp-suite-s4-gate` | reads what S1–S3 produced |

S1, S2 and S3 touch disjoint scripts and may run in parallel; S4 follows S3. The shared ledgers
(`docs/backlog.md`, `expected_mutations.py`) are the coordinator's at landing.

## Review focus

Five inputs the spec implies and no FAILS IF names. Each has a case in the task that owns the code.

1. **A document approved in other words** (`✅ approved — the owner walked every row`, the 11-23 spec's form; or
   a Status line `parse_status` cannot read, the 12-02 wave-2 spec's form).
   Expected: the walkthrough shows no APPROVED banner and says nothing false; the page is not marked approved by
   a looser match (Task 9, 9.4).
2. **A walkthrough whose walked document was moved or deleted.** Expected: the banner reads *approval state NOT
   READ* naming the path, never silence and never APPROVED (Task 9, 9.6).
3. **A document that says `status: needs-you` AND has an open ask about it.** Expected: both items are listed;
   they are not merged, since a document declares no `(row, kind)` identity (Task 4, 4.5).
4. **A fragment declaring two types, or a type no registry has.** Expected: the composer REFUSES, exit 2, naming
   both; no page is written (Task 8, 8.5 and 8.6).
5. **A legacy page deleted from the tree but left in the legacy list**, and the reverse. Expected: the first is a
   failure naming the line (the list is an inventory, not a wish); the second is the *untyped new page* failure
   (Task 11, 11.6 and 11.3).

## How the filed findings are settled (backlog #813)

| Item | Settled as | Task |
|---|---|---|
| (1) same-function is bounded only by differing numbers | the gate fails when `read_open_rows` no longer calls `open_rows_by_node` (a provenance check on the one known call), separately from the differing-number check; the architecture-review step records the provenance of every borrowed number | 12, 13 |
| (2) "nothing else the composer does changes" against the name change | the default NAME is exempt and stated: `<date>-<type>-<slug>.html` for a typed fragment; a topic page's default is `-topic-`; everything else is byte-identical | 8 |
| (3) are the two archives in the linked-legacy review | yes: they are untyped tracked pages, so they are lines of the legacy list and are read when a live page links to them | 11, 13 |

---

## S1 — names and notes

### Task 1: Q1-A — the 11-02 spec says it is history

**Files:**
- Modify: `docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md` (Status paragraph and one note; the
  body is not rewritten — spec *Out of scope*)

**Interfaces:**
- Consumes: `parse_status` and `HEAD_LINES` in `scripts/check-goal-status.py`.
- Produces: nothing a later task consumes.

The coordinator has said it will make this edit itself. This task is then a verification: run Step 1 first, and
edit only what it reports.

- [ ] **Step 1: Run the falsifier** (spec §6.2 Q1-A, three clauses): `parse_status` of the file returns
  `("obsolete", None)`; the first `HEAD_LINES` lines contain the path
  `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`; one of those lines holds both that path
  and the words `current design`. Expected today: the first clause FAILS (the state is `needs-you`).
- [ ] **Step 2: Edit.** Status becomes `⛔ obsolete — superseded 2026-12-03 by <path>, which is the suite's
  current design; kept as history.` on ONE line (path and `current design` together). Keep the rest of the old
  Status text below it as a paragraph beginning `History:`.
- [ ] **Step 3: Run** Step 1 again, then `python3 scripts/check-goal-status.py` and `python3
  scripts/check-anchors.py`. Expected: all pass.
- [ ] **Step 4: Commit:** `Suite spec 11-02: marked obsolete, points at the 12-02 spec as the current design (Q1-A)`.

**FAILS IF:** any clause of Step 1 is false.

### Task 2: Q5-A — the node is `needs-you`

**Files:**
- Modify: `docs/features.md` (the `dashboard-decisions` heading; add `was: dashboard-decisions`)
- Modify: `docs/goal-threads.md` (the `## GOAL dashboard-decisions` heading only)

**Interfaces:**
- Consumes: `resolve(nodes, slug)` and `parse_features` in `scripts/check-features.py`.
- Produces: the node slug `needs-you`.

- [ ] **Step 1: Run the falsifier:** `resolve(nodes, "dashboard-decisions") == "needs-you"` and a node `needs-you`
  whose `was` holds `dashboard-decisions`. Expected today: FAILS (`resolve` returns `dashboard-decisions`).
- [ ] **Step 2: Rename** the heading in `docs/features.md`, add the `was:` line under it; rename the GOAL heading
  in `docs/goal-threads.md`. Request lines under it are untouched.
- [ ] **Step 3: Search for the old name** in live inputs: the in-flight ledger and `.claude/executing-plan` (a
  ledger goal written before a rename resolves through `was:`; confirm with `python3 scripts/goal-tree.py
  --snapshot --print` that no thread reports an unknown goal). Past specs, plans and reviews keep the old name.
- [ ] **Step 4: Run** Step 1, `python3 scripts/check-features.py`, `python3 scripts/check-anchors.py`, `python3
  scripts/check-goal-status.py`, and `grep -n 'needs-you' docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`
  reading each hit: a facet use must read `status: needs-you`. Expected: all pass.
- [ ] **Step 5: Commit:** `Node dashboard-decisions renamed needs-you, old name kept as was (Q5-A)`.

**FAILS IF:** spec §6.2 Q5-A's three clauses.

### Task 3: the five mechanical corrections (spec §4)

**Files:**
- Modify: `docs/backlog.md` (rows backlog #392, #475, #479, #473)
- Modify: `scripts/regen-pages.py` (`PAGE_SOURCES["goals"]`), `scripts/mutations/regen-pages.json`,
  `scripts/mutations/expected_mutations.py`

**Interfaces:**
- Consumes: `PAGE_SOURCES` in `scripts/regen-pages.py`.
- Produces: nothing a later task consumes.

- [ ] **Step 1: Write the failing case** in `scripts/regen-pages.py`'s suite: `every path in PAGE_SOURCES["goals"]
  occurs in gen-goals-page.py, and docs/features.md is one of them` — reads the generator's source text. Run
  `python3 scripts/regen-pages.py --self-test`. Expected: FAIL on that case.
- [ ] **Step 2: Set** `"goals": ["docs/features.md"]`. Run the suite. Expected: PASS.
- [ ] **Step 3: Add one mutation** (`goals watches the roadmap again`: the new value → the old one, expecting the
  Step 1 case); pin `regen-pages.py` at 69; sweep that script.
- [ ] **Step 4: Edit the four rows**, each to its spec §4 FAILS IF: backlog #392 loses the sentence naming the
  `dashboard entry`; backlog #475's two subjects become `node:<slug>`; backlog #479's page list becomes the six
  types and its text takes the plan notes of spec §5; backlog #473 is rewritten to spec §6.1 (sources, the
  reference, the groups, transitions, FAILS IF) and names Tasks 4–6. Run `python3 scripts/gen-backlog-page.py
  --self-test`.
- [ ] **Step 5: Verify** with the four `grep`s the spec's table names. Commit: `Suite spec §4: four rows and
  PAGE_SOURCES["goals"] corrected`.

**FAILS IF:** any row of spec §4's correction table.

---

## S2 — NEEDS YOU

### Task 4: a document that says `status: needs-you` is in NEEDS YOU

Raised by the coordinator 2026-12-09: three specs dated 2026-10-19 have declared `🟠 needs-you` since before the
dashboard retired, were never moved to `docs/asks/`, and NEEDS YOU reads *nothing waits on you*. The spec did not
list this source; it is added under Q2-A's rule that nothing waiting on the owner is in neither group.

**Files:**
- Modify: `scripts/goal-tree.py` (`NEEDS_SOURCES`, a new reader beside `needs_from_asks`, its call where
  `needs_from_ledger` is called, the `needs_lines` all-clear sentence)
- Modify: `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`

**Interfaces:**
- Consumes: `living_documents(repo)` in `scripts/check-goal-status.py`; `_item` in `scripts/goal-tree.py`.
- Produces: `needs_from_documents(repo: pathlib.Path) -> tuple[list[dict], list[str]]` — one item per living
  document whose parsed state is `needs-you`: kind `decision`, source `documents`, ref the file's name, href its
  `/src/` path, text the document's first heading, no identity. The second value is the problems.
  `NEEDS_SOURCES = ("asks", "ledger", "backlog", "documents")`.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 4.1 | a spec saying needs-you makes NEEDS YOU non-empty | fixture repo, one spec with `**Status:** 🟠 needs-you — x`, no ask, no ledger entry, no row | 1 item, source `documents`; `needs_state` is `items` |
| 4.2 | a superseded spec does not | the SAME file with `**Status:** ⛔ obsolete — superseded` | 0 items; `needs_state` is `none` |
| 4.3 | a plan counts as a document | the 4.1 line in `docs/superpowers/plans/` | 1 item |
| 4.4 | current, shipped, parked and status-less documents add nothing | one of each | 0 items |
| 4.5 | a needs-you document and an open ask about it stay two items | 4.1 plus an ask naming the file | 2 items, neither in the other's `also` |
| 4.6 | an unreadable tree is NOT READ, never nothing | `living_documents` raises | `errors["documents"]` set; `needs_state` is `not-read`; the line names `documents` |
| 4.7 | the all-clear names four sources | everything read, nothing found | the sentence lists documents too |

4.1 and 4.2 are ONE case over one file at two Status values, so the case cannot pass for an ambient reason.

- [ ] **Step 1: Write the failing cases** 4.1–4.7. Run `python3 scripts/goal-tree.py --self-test`. Expected: FAIL,
  `needs_from_documents` is not defined.
- [ ] **Step 2: Implement** the reader (load `check-goal-status.py` the way `_CHECK_FEATURES` is loaded; never a
  second Status parser), add it to the assembly beside `needs_from_ledger`, record its failure under
  `errors["documents"]`.
- [ ] **Step 3: Run** the suite, then `python3 scripts/goal-tree.py --snapshot --print` on the real repository.
  Expected: PASS; NEEDS YOU lists the three 2026-10-19 documents, and the 11-02 spec only if Task 1 has not landed.
- [ ] **Step 4: Add 3 mutations** (the state test accepts `current`; the reader returns no items on an exception;
  `documents` dropped from `NEEDS_SOURCES`) expecting 4.4, 4.6, 4.6; pin `goal-tree.py` at 705; sweep.
- [ ] **Step 5: Commit:** `Goal tree NEEDS YOU: a spec or plan whose Status says needs-you is listed`.

**FAILS IF:** a living document's Status is `needs-you` and NEEDS YOU does not list it, or an obsolete one is listed.

### Task 5: the two groups (backlog #473, spec §6.1)

**Files:**
- Modify: `scripts/goal-tree.py` (`needs_lines`, `needs_html`, a new pure function)
- Modify: `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`

**Interfaces:**
- Consumes: `consolidate`, `needs_state`; `NEEDS_SOURCES` and `needs_from_documents` as Task 4 leaves them.
- Produces: `NEEDS_GROUPS = ("blocking", "waiting")`;
  `needs_group(item: dict) -> str` — `"waiting"` exactly when `item["source"] == "backlog"` and its `also` is
  empty, else `"blocking"`;
  `groups_not_read(not_read: list[str]) -> set[str]` — from the `needs_not_read` lines (each starts `<source>: `):
  `asks` or `ledger` gives both groups, `backlog` gives `{"waiting"}`, `documents` gives `{"blocking"}`.

The section is drawn as two headed groups, *Blocking now* then *Waiting until picked*. Inside a group the items
keep today's order, and each item shows its kind as a word (`decision` / `action`) where today the kind is the
heading. A group with no item and not in `groups_not_read` says *nothing*; one in it says NOT READ and never
*nothing*. The quiet all-clear (`Needs you — nothing`) is drawn only when both groups are empty and read.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 5.1 | an open ask, an owner-wait entry, a proposed name and a needs-you document are blocking | one of each | all four `blocking` |
| 5.2 | a row no live entry references is waiting | a `NEEDS-OWNER` row alone | `waiting` |
| 5.3 | a referenced row is blocking, and returns to waiting when the entry goes | the row plus an ask with `decision: backlog #5`; then the ask removed | `blocking`, then `waiting` |
| 5.4 | each non-reference leaves the row waiting and the entry blocking | prose-only `backlog #5`; an ask declaring `action: backlog #5`; a ledger `decision` naming a `NEEDS-OWNER-ACTION` row; an entry declaring two rows | row `waiting`, entry `blocking`, in all four |
| 5.5 | a kind conflict shows its conflict text | 5.4's second world | the text `_item` records is on the page |
| 5.6 | the same identity token twice still references | `decision: backlog #5` written twice | the row is `blocking` |
| 5.7 | no item is in both groups and none in neither | every world above | each item drawn exactly once |
| 5.8 | an unreadable ask or ledger source makes BOTH groups NOT READ | `needs_not_read = ["asks: …"]`, no items | neither group says *nothing* |
| 5.9 | an unreadable backlog makes only waiting NOT READ | `["backlog: …"]`, one open ask | blocking shows the ask; waiting says NOT READ |
| 5.10 | `--print` and the page agree | 5.3's world | the same items under the same two headings |

- [ ] **Step 1: Write the failing cases** 5.1–5.10; 5.3 drives `needs_group` at two inputs in one case. Run the
  suite. Expected: FAIL, `needs_group` is not defined.
- [ ] **Step 2: Implement** `needs_group`, `groups_not_read`, and the two drawings. Existing cases that assert the
  old `decision(s) only you can make` headings are updated in this commit; list each one changed in the commit
  message (count not measured).
- [ ] **Step 3: Check every other reader of the section's text:** `grep -rn "NEEDS YOU" scripts/ .claude/hooks/
  .agents/` and read each hit that parses a heading (the compaction snapshot and the `nothing needs you` reading
  in memory both quote the line). Any reader found is updated here and named in the commit.
- [ ] **Step 4: Run** the suite and `--snapshot --print` on the real repository. Expected: PASS; two headings.
- [ ] **Step 5: Add 4 mutations** (`also` ignored in `needs_group`; the source test accepts `asks`;
  `groups_not_read` returns empty; an unread group drawn as *nothing*) expecting 5.3, 5.1, 5.8, 5.9; pin at 709.
- [ ] **Step 6: Commit:** `Goal tree NEEDS YOU: blocking now and waiting until picked (backlog #473, Q2-A)`.

**FAILS IF:** spec §6.1's FAILS IF list, clause by clause (5.7, 5.1+5.2, 5.3, 5.4, 5.5, 5.6, 5.8–5.9).

### Task 6: an answered ask whose row still waits is said (spec §6.1 *Transitions*, the BOUND)

**Files:**
- Modify: `.agents/skills/needs-you/SKILL.md` (*Recording an answer*: when the ask declares `decision: backlog #N`
  or `action: backlog #N`, the same commit writes `NEEDS-OWNER answered` on that row, or closes it)
- Modify: `scripts/goal-tree.py`, its manifest and pin

**Interfaces:**
- Consumes: `answered(text)` in `scripts/check-ask-store.py`; `identity`, `needs_owner` in `scripts/goal-tree.py`;
  `needs_group` (Task 5).
- Produces: `answered_but_waiting(directory: pathlib.Path, rows: list[dict]) -> dict[int, str]` — row number to
  ask stem, for each ANSWERED ask whose one identity names a row for which `needs_owner` is still true.

- [ ] **Step 1: Write the failing cases:** `an answered ask naming a waiting row flags the row` (the row's item
  carries `flag` naming the stem and the remedy `NEEDS-OWNER answered`); `the flag goes when the row is marked
  answered` (same world, the row's marker followed by `answered`: no flag, and no item); `an answered ask with no
  identity flags nothing`. Run the suite. Expected: FAIL.
- [ ] **Step 2: Implement**; the flagged row stays in *waiting until picked* (it is still waiting by its own
  text; the flag is what the reader acts on).
- [ ] **Step 3: Edit the skill step.** Run `python3 scripts/check-ask-store.py --self-test` and the goal-tree suite.
- [ ] **Step 4: Add 1 mutation** (the `needs_owner` test dropped, expecting the second case); pin at 710; sweep
  `scripts/goal-tree.py`. Commit: `Goal tree: an answered ask whose row still waits is flagged; the skill writes both`.

**FAILS IF:** an answered ask references a row that still waits on the owner and the page does not say so.
**BOUND:** the same-commit rule itself is a skill instruction; only its lagging symptom is detected.

---

## S3 — page types

### Task 7: the registry of page types

**Files:**
- Modify: `scripts/page_markup.py`, `scripts/mutations/page_markup.json`, `scripts/mutations/expected_mutations.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `PAGE_TYPES: dict[str, str]` — the six types to their sentences (spec §2, verbatim);
  `HAND_TYPES = ("topic", "walkthrough")`; `TYPE_META = "page-type"`; `WALKS_META = "walks"`;
  `page_type(document: str) -> str | None` — the content of the one `<meta name="page-type">`, `None` when there
  is none; RAISES `ValueError` naming both on two declarations or on a value not in `HAND_TYPES`;
  `walks(document: str) -> str | None` — the content of `<meta name="walks">`, same rules, a repo-relative path.

- [ ] **Step 1: Write the failing cases:** `six types, each with a sentence ending in a question mark`; `no two
  sentences are equal after case and whitespace are folded`; `page_type reads one declaration` / `returns None for
  none` / `refuses two` / `refuses an unknown type`; `a declaration inside a comment or a script is not one`
  (parse with `html.parser`, never a regex over the text). Run `python3 scripts/page_markup.py --self-test`.
  Expected: FAIL.
- [ ] **Step 2: Implement.** **Step 3: Run.** Expected: PASS.
- [ ] **Step 4: Add 3 mutations** (two declarations accepted; unknown type accepted; a commented declaration
  read); pin `page_markup.py` at 90; sweep. Commit: `Page types: one registry of six questions (backlog #479)`.

**FAILS IF:** a listed case is red.

### Task 8: the composer reads the type (Q4-A; backlog #813 item 2)

**Files:**
- Modify: `scripts/brief-compose.py` (`main`, and where `compose` builds the head), its manifest and pin
- Modify: `.agents/skills/shared/explainer-delivery.md` (the one place the delivery loop is described)

**Interfaces:**
- Consumes: `page_type`, `walks`, `TYPE_META`, `WALKS_META`, `HAND_TYPES` (Task 7).
- Produces: a composed page whose `<head>` carries the fragment's `page-type` meta, and its `walks` meta, exactly
  once each; the default name `<date>-<type>-<slug>.html`.

Decisions: there is NO `--type` flag — the fragment is the one declaration. With no `--out`, an untyped fragment
is REFUSED (exit 2, naming the two types and the meta line to add), so a new page cannot be composed with no type.
With `--out`, an untyped fragment composes exactly as today. A `walkthrough` fragment must also declare `walks`,
naming a file that exists under `docs/` of the repository; a `topic` fragment must not declare `walks`.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 8.1 | a walkthrough's default name carries its type | typed fragment, `--slug x`, no `--out` | `<date>-walkthrough-x.html`; no `-brief-` |
| 8.2 | a topic's default name is `-topic-` | same, type `topic` | `<date>-topic-x.html` |
| 8.3 | the page carries the declaration once | 8.1's page | `page_type(page) == "walkthrough"`; `walks(page)` is the fragment's |
| 8.4 | a recompose leaves one declaration | compose 8.1's copied fragment again with `--out` | still exactly one of each meta |
| 8.5 | two declarations are refused | fragment with both types | exit 2, both named, no file written |
| 8.6 | an unknown type is refused | `page-type` `brief` | exit 2, no file written |
| 8.7 | no type and no `--out` is refused | untyped fragment | exit 2; the message names the meta line |
| 8.8 | no type with `--out` is byte-identical to today | the suite's existing `--out` fixtures | unchanged bytes |
| 8.9 | `--reship-seed` is unchanged | the existing case | `seed_now` bytes, as today |
| 8.10 | a walkthrough with no `walks`, or a missing file, is refused | two fragments | exit 2 each |

- [ ] **Step 1: Write the failing cases** 8.1–8.10. The suite's `rootcase` and `first` cases compose with no
  `--out`: give their fragments the `topic` declaration and assert `-topic-` (the one permitted change to
  existing cases — backlog #813 item 2). Run `python3 scripts/brief-compose.py --self-test`. Expected: FAIL.
- [ ] **Step 2: Implement.** **Step 3: Run** the suite, then each generator's composed page through `python3
  scripts/regen-pages.py --self-test`. Expected: PASS, no generator case changed.
- [ ] **Step 4: Edit `explainer-delivery.md`:** the fragment's first lines carry the type (and, for a
  walkthrough, the walked document); the compose command's default name. Run `python3
  scripts/check-explainer-delivery.py`.
- [ ] **Step 5: Add 4 mutations** (the untyped refusal dropped; the name ignores the type; the meta written twice
  on recompose; `walks` not required) expecting 8.7, 8.1, 8.4, 8.10; pin `brief-compose.py` at 154; sweep.
- [ ] **Step 6: Commit:** `Composer: a page takes its type from its fragment; walkthrough is a type (Q4-A)`.

**FAILS IF:** spec §5 *owned by the Q4-A work* and §6.2 Q4-A; 8.8 or 8.9 is red.

### Task 9: a walkthrough shows its approval state, read from the Status line

Raised by the owner 2026-12-09: an approved walkthrough carried no banner and its cards still invited answers, so
two approved walkthroughs were answered again a week later. The state has ONE source, the walked document's
`**Status:**` paragraph, read when the page is viewed.

**Files:**
- Modify: `scripts/check-goal-status.py` (the approval reader, beside `parse_status`), its manifest and pin
- Modify: `scripts/explainer-serve.py` (a `/_approval` route beside `/_stale`; the injected client `RELOAD_JS`),
  its manifest and pin
- Modify: `docs/process-checklists.md` (*Spec content requirements*: the approval sentence form)

**Interfaces:**
- Consumes: `page_type`, `walks` (Task 7); `STATUS_LINE`, `HEAD_LINES` in `scripts/check-goal-status.py`;
  `resolve_page` in `scripts/explainer-serve.py`.
- Produces: `APPROVAL = re.compile(r"\bAPPROVED by the owner (\d{4}-\d{2}-\d{2})(?: (\d{2}:\d{2}))?")`;
  `approval(text: str) -> str | None` — the date, with the time when written, from the Status PARAGRAPH (the
  `**Status:**` line through the line before the first blank line, inside the head the Consumes line bounds);
  `approval_verdict(page_html: str, repo: pathlib.Path) -> str` — one of `none` (not a walkthrough),
  `open <path>`, `approved <date[ time]> <path>`, `unread <path>: <why>`.

The client, on a verdict starting `approved`: draws a banner above the page content reading `APPROVED <date> —
<path>. This page is a record; its decision cards are closed.`, and disables every card button (the elements
`DECISION_JS` draws with class `ex-pick`), each card saying *closed — the document is approved*. On `unread`: a
warning banner *approval state NOT READ — <path>*; the cards stay as they are. On `open` and `none`: nothing.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 9.1 | the form with a time is read | `**Status:** 🟠 current — APPROVED by the owner 2026-12-03 20:44 on …` | `2026-12-03 20:44` |
| 9.2 | the form without a time is read | `… APPROVED by the owner 2026-11-09 (10:33, …` | `2026-11-09` |
| 9.3 | a continuation line of the paragraph is read; text after the blank line is not | the sentence on the paragraph's third line; then the same sentence two paragraphs down | the date; then `None` |
| 9.4 | other wordings are not approval | `✅ approved — the owner walked…`; `not APPROVED by the owner yet`; `spec approved` | `None`, `None`, `None` |
| 9.5 | the verdict follows the document, in one case at two values | a walkthrough page; its document open, then the sentence added | `open <path>`, then `approved 2026-12-03 20:44 <path>` — the page file untouched between |
| 9.6 | a missing or unreadable document is unread | `walks` names an absent file; a path leaving the repository | `unread …`; never `open`, never `approved` |
| 9.7 | a topic page, a generated page and a legacy page answer none | one of each | `none` |
| 9.8 | the client closes the cards on approved and not on open | `RELOAD_JS` run on a stub page with one card, both verdicts (the suite's existing JS-stub harness) | banner text and disabled button; then neither |
| 9.9 | the route answers for a page under the served root only | `/_approval?p=` an unknown page, and `%00` | `none`; no traceback |

9.4's second input (`not APPROVED by the owner yet`) matches the regex as written: the reader refuses a match
whose preceding word is `not` or `never`. The case pins it.

- [ ] **Step 1: Write the failing cases** 9.1–9.4 in `check-goal-status.py`, 9.5–9.9 in `explainer-serve.py`.
  Run both suites. Expected: FAIL.
- [ ] **Step 2: Implement** `approval`, then `approval_verdict` and the route (the server loads the gate file by
  path; it does not restate the regex), then the client.
- [ ] **Step 3: Run** both suites. Expected: PASS.
- [ ] **Step 4: Write the sentence form** into `docs/process-checklists.md`: an approved spec's Status paragraph
  says `APPROVED by the owner <YYYY-MM-DD> [HH:MM]`, because the walkthrough page reads exactly that. Run
  `python3 scripts/check-docs.py`.
- [ ] **Step 5: Add 6 mutations** (the paragraph bound dropped; the `not` test dropped; an unread document
  answers `open`; a non-walkthrough is read; the client ignores `approved`; the client closes cards on `open`)
  expecting 9.3, 9.4, 9.6, 9.7, 9.8, 9.8; pin `check-goal-status.py` at 18 and `explainer-serve.py` at 261; sweep
  each script on its own.
- [ ] **Step 6: Commit:** `Walkthrough pages show APPROVED and close their cards, read from the Status line`.

**FAILS IF:** a typed walkthrough whose document's Status paragraph carries the approval sentence is served with
no APPROVED banner, or with a card button that still sends an answer; or one whose document is not approved shows
the banner.
**BOUND:** a page opened as a file, or on GitHub, runs no client and shows no banner (no row; accepted). A
document approved in other words shows none: 3 of 214 documents match the form today, Task 10 adds two, and Step 4 is what makes
later ones match.

### Task 10: the approved walkthroughs that exist today

**Files:**
- Modify: the fragment and page of four walkthroughs under `docs/explainers/`:
  `2026-12-02-brief-comprehensibility-suite-spec-walkthrough`, `2026-12-02-brief-explain-wave2-spec-walkthrough`,
  `2026-12-03-brief-concurrency-control-spec-walkthrough`, `2026-11-24-brief-dashboard-retire-spec-walkthrough`
- Modify: `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` and
  `docs/superpowers/specs/2026-12-03-concurrency-control-design.md` (the Status line's FORM only)

**Interfaces:**
- Consumes: the composer as Task 8 leaves it; `approval`, `approval_verdict` (Task 9); `parse_status`.
- Produces: four typed walkthrough pages (they leave the legacy population before Task 11 counts it).

The first three are the pages the owner answered again on 2026-12-09; the fourth is the other existing
walkthrough whose document already matches the approval form. Names are kept (spec Q4-A: old files keep theirs).

- [ ] **Step 1: Run the falsifier:** for each of the four walked documents, `parse_status` returns a state and
  `approval` returns a date. Expected today: FAILS for the wave-2 and concurrency-control specs, whose Status
  opens `**Status: APPROVED by the owner …` — the one grammar reads nothing from it.
- [ ] **Step 2: Rewrite those two Status lines** to the house form, `**Status:** <mark> <state> — APPROVED by the
  owner <date> <time> …`, keeping every other word. The state is what is true at the build (read the roadmap and
  the commit history for each; do not copy one from here). Run Step 1 and `python3 scripts/check-goal-status.py`.
- [ ] **Step 3: Add** the `page-type` and `walks` declarations to each fragment, and set each valueless
  `data-decision` to the answer the walked document records (a click alone answers nothing). Where the owner's
  2026-12-09 answer differs from the recorded one, the recorded one stands (owner, 2026-12-09 10:44).
- [ ] **Step 4: Recompose** each with `--out` its existing page path. Expected: `page_type` of each page is
  `walkthrough`; each page's counter reads `0 remaining`.
- [ ] **Step 5: Verify:** `approval_verdict` of each page against the repository starts `approved`. Open all four
  through the server and look: banner present, no live button. Screenshots to `.screenshots/`.
- [ ] **Step 6: Commit:** `Four approved walkthroughs typed, so they show APPROVED; two Status lines made readable`.

**FAILS IF:** any of the four pages' verdicts does not start `approved`.
**Not covered:** the other six walkthrough pages (10 measured, less these four) stay legacy and show nothing;
backlog #814 owns them.

---

## S4 — the gate (backlog #479, built last)

### Task 11: declarations, new pages and the legacy list

**Files:**
- Create: `scripts/check-page-types.py` (with `--self-test`), `scripts/mutations/check-page-types.json`
- Create: `scripts/legacy-explainer-pages.txt` (one composed-page file name per line, sorted)
- Modify: `scripts/mutations/expected_mutations.py`

**Interfaces:**
- Consumes: `PAGE_TYPES`, `HAND_TYPES`, `page_type` (Task 7); `REGENERABLE`, found through the `runner` entry of
  `scripts/explainer-pages.json` — the way `register_pages` in `scripts/explainer-serve.py` finds it.
- Produces: `LEGACY_REL = "scripts/legacy-explainer-pages.txt"`;
  `problems(repo: pathlib.Path, base: str | None) -> list[str]`; exit 0 clean, 1 a problem, 2 CANNOT RUN.

The list is keyed by PAGE (a link names the composed page). At creation it is every tracked `docs/explainers/*.html`
that is not a fragment and declares no type: 84 today less Task 10's four, so 80 — re-count at build, never copy
this number. The two archives are lines of it (backlog #813 item 3).

| # | Property | Trigger | Expected |
|---|---|---|---|
| 11.1 | no two types share a question | a registry with one sentence twice | FAIL naming both types |
| 11.2 | every type has a declaration | a `REGENERABLE` key absent from `PAGE_TYPES`; a hand type absent | FAIL each |
| 11.3 | a new hand-written page needs a type | a tracked page, untyped, not in the list | FAIL naming it |
| 11.4 | a new page may not be named `-brief-` | a typed page whose name carries it, not in the list | FAIL |
| 11.5 | the list only shrinks | HEAD's list holds a line `base`'s does not | FAIL naming the line |
| 11.6 | a listed page that is gone is a failure | a line with no tracked file | FAIL naming the line |
| 11.7 | a listed page that has a type is a failure | Task 10's page left in the list | FAIL: remove the line |
| 11.8 | a missing list is a failure, never a skip | the list file absent | FAIL, exit 1 |
| 11.9 | an unreadable base is CANNOT RUN | `--base` naming no commit | exit 2, *treat this as NOT RUN* |
| 11.10 | the runner is found through the json | the json names a runner with no `REGENERABLE` | exit 2 |
| 11.11 | the real repository passes | this repo at the task's commit | exit 0 |

`--base` is compared at the fork point (`git merge-base HEAD <base>`, as `check-sweep-growth.py` does). When the
list does not exist at the base, 11.5 instead requires the list to equal the untyped pages tracked AT the base
less those typed since. 11.5 reads `LEGACY_REL` by path, so renaming the gate script cannot skip it; renaming
the LIST is 11.8.

- [ ] **Step 1: Write the failing cases** 11.1–11.10 over a fixture repository (`fixture_git`), one negative case
  per property (spec §5 plan note, round 2 R2-5). Run `--self-test`. Expected: FAIL.
- [ ] **Step 2: Implement.** **Step 3: Generate the list** from the tree; run the gate with `--base origin/master`.
  Expected: 11.11 passes.
- [ ] **Step 4: One mutation per property** (11 entries, each expecting its row); pin the new script at 11; sweep.
- [ ] **Step 5: Commit:** `Page-type gate: declarations, typed new pages, a legacy list that only shrinks`.

**FAILS IF:** spec §5's first three DECIDED clauses and §6.2 Q4-A's second clause.

### Task 12: the two section marks and the owned number

**Files:**
- Modify: `scripts/check-page-types.py`, its manifest and pin

**Interfaces:**
- Consumes: `needs_html`, `agenda_html`, `read_open_rows`, `open_rows_line`, `_open_rows_html` in
  `scripts/goal-tree.py`; `open_rows_by_node` in `scripts/gen-features-page.py`; `key_link` in
  `scripts/page_markup.py`; `problems` (Task 11).
- Produces: `SECTION_MARKS = ('<section class="needs', '<section class="agenda')`;
  `section_problems(pages: dict[str, str]) -> list[str]`; `owned_number_problems(repo) -> list[str]`.

Decisions. *Sections:* the gate reads BUILT pages — `--built <dir>` holding the four generated pages, plus every
typed hand-written page tracked — and fails on a mark in any page but `goal-tree`. Without `--built` the
generated pages are NOT CHECKED and the gate says so on its last line. *Owned number:* for every node, the gate
calls `open_rows_by_node` itself and compares `len` of the node's list with the number goal-tree draws after
`open on /features`, and requires the drawn element to be a link to `key_link("node", slug, view="features")`.
A node that draws no line (the quiet-node zero case, backlog #768) is skipped by rule; the zero line's own text
(`0 open backlog rows on /features`) is parsed as 0. *Provenance (backlog #813 item 1):* the gate parses
`read_open_rows` with `ast` and fails when its body holds no call named `open_rows_by_node`.

| # | Property | Trigger | Expected |
|---|---|---|---|
| 12.1 | NEEDS YOU off the goal tree fails | a built `features` page holding the first mark | FAIL naming page and mark |
| 12.2 | the agenda off the goal tree fails | a typed topic page holding the second mark | FAIL |
| 12.3 | the goal tree may hold both | the real section output of `needs_html` and `agenda_html` | no problem; and both marks ARE found in it |
| 12.4 | the number equals the owner's, at two inputs | fixture nodes with 2 and 5 open rows | no problem; then one row removed from the features side only | FAIL naming the node, both numbers |
| 12.5 | the number is a link to the owner page | the line drawn unlinked | FAIL |
| 12.6 | zero is handled both ways | a goal section with 0 rows; a quiet node with 0 | compared as 0; skipped |
| 12.7 | provenance | `read_open_rows` rewritten to count rows itself, same numbers | FAIL: does not call the owner's function |
| 12.8 | no `--built` is said, not passed | run without it | last line names the generated pages NOT CHECKED |

12.3's second half matters: if a generator renames its section element, the mark would match nothing and 12.1
could never fail.

- [ ] **Step 1: Write the failing cases** 12.1–12.8. Run. Expected: FAIL.
- [ ] **Step 2: Implement.** **Step 3: Run** the suite, then on the real repository after `python3
  scripts/regen-pages.py --all`, with `--built` the served root. Expected: PASS.
- [ ] **Step 4: One mutation per row** (8); pin at 19; sweep.
- [ ] **Step 5: Commit:** `Page-type gate: NEEDS YOU and the agenda on the goal tree only; the borrowed count checked`.

**FAILS IF:** spec §5's last two DECIDED clauses.
**BOUND (spec §5, kept):** a *Must NOT show* cell with no marking element; two differently worded questions that
overlap; a second borrowed number nobody registered. Each is read at the architecture review (Task 13).

### Task 13: CI, the review step, the rows

**Files:**
- Modify: `.github/workflows/ci.yml` (two steps: the gate with `--base "origin/$GITHUB_BASE_REF"` on a PR, and its
  `--self-test`), `docs/dev-process.md` (one pointer row in *What is mechanically enforced*),
  `docs/process-checklists.md` (the full row; the architecture-review items below), `docs/backlog.md`,
  `docs/roadmap-to-launch.md`

**Interfaces:**
- Consumes: `scripts/check-page-types.py` (Tasks 11–12).
- Produces: nothing.

- [ ] **Step 1: Add the CI steps.** CI builds no pages, so the step runs without `--built`; say so in the step's
  name. Run `python3 scripts/check-ratchet-contract.py`, `python3 scripts/check-python-pin.py`, `python3
  scripts/check-guard-coverage.py --self-test`.
- [ ] **Step 2: Add three items to the architecture-review step** (`docs/process-checklists.md` → *Architecture
  review*): the review reads every page TYPE and every legacy page a live page links to, the two archives
  included, and its record names them or says none were linked (spec §2); it records, for every number one page
  borrows from another, which function computes it, and a borrowed number not computed by the owner's function is
  a finding even when the two agree (backlog #813 item 1); it reads spec §2's question column for two questions
  one reader could take as the same.
- [ ] **Step 3: Rows.** Close backlog #479, #473 and #813 with this plan's PRs; backlog #384's Status names what
  is left (backlog #471, #392, #475, #476, #493, #814). Tick the roadmap. Run `python3
  scripts/gen-backlog-page.py --self-test`, `python3 scripts/check-docs.py`, `python3 scripts/check-test-counts.py
  --self-test`.
- [ ] **Step 4: Commit:** `Page-type gate in CI; the architecture review reads linked legacy pages and borrowed numbers`.

**FAILS IF:** a PR adding an untyped page under `docs/explainers/` is green; or an architecture review record
written after this task names neither the linked legacy pages nor that there were none.

---

## Self-review (run 2026-12-09, by the plan's author)

| Spec part | Task |
|---|---|
| §4 corrections (five) | 3 |
| §5 page types, the DECIDED clauses | 7, 11, 12 |
| §5 the Q4-A clause; §6.2 Q4-A; the Q4-A plan note | 8 |
| §5 BOUND; §2 the linked-legacy review | 13 |
| §5 plan notes for backlog #479 (runner through the json; shrink-only list keyed by page; the zero line; one negative per property) | 11, 12 |
| §6.1 groups, reference, unreadable sources | 5 |
| §6.1 *Transitions*, the BOUND | 6 |
| §6.2 Q1-A / Q5-A | 1 / 2 |
| Q3-A | 12 (gated half), 13 (reviewed half) |
| backlog #813 (1) (2) (3) | 12+13, 8, 11+13 |
| The owner's 2026-12-09 report (approved walkthroughs look open) | 9, 10 |
| The coordinator's 2026-12-09 report (needs-you documents missing from NEEDS YOU) | 4 |

**Not built by this plan:** backlog #471 (the status facet; Task 5 keeps the `NEEDS-OWNER` predicate, as spec §6.1
says), #392, #475, #476, #493 (the silent failed rebuild stays a BOUND), #814 (the legacy list of Task 11 is an
inventory of the pages; an owner for them and a historical banner are still open).

**Decisions this plan made that the spec left open** — each is restated where it bites:
1. Groups are the section's top level; decision/action becomes a word on each item (Task 5).
2. A needs-you document is *blocking now* and its source is every living spec AND plan (Tasks 4, 5).
3. The type is declared in the fragment; there is no flag; the untyped default name is refused, not kept (Task 8).
4. Approval is read at view time by the server, in one fixed sentence form (Task 9).
5. The legacy list is a file under `scripts/`, compared at the fork point (Task 11).
6. The section check reads built pages and is not run in CI (Tasks 12, 13).
7. The same-function half is gated for the one known borrowed number, by `ast` (Task 12).

**Pins are arithmetic, not measurements:** each "pin at N" is the measured pin above plus the mutations the task
adds; a task that adds a different number of mutations states its own.
