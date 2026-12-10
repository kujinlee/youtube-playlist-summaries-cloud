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
| Living documents whose Status is `needs-you` | 4 of 214 (215 at `0b0fe123`: this plan is the 215th; no task copies the count) | `check-goal-status.living_documents()`: three dated 2026-10-19 (`memory-recall-S1-worksheet`, `memory-recall-survey`, `rounds-to-convergence-is-rising-design`) and the 2026-11-02 suite spec |
| Documents whose Status paragraph matches the approval form of Task 9 | 3 of 214 | the regex of Task 9 over the first `HEAD_LINES` lines: the 11-09 observed-reach spec, the 11-24 dashboard-retire spec, this plan's spec |
| Documents whose Status line opens `**Status: ` (bold not closed after the colon), so `STATUS_LINE` reads nothing | 8, of which 4 are APPROVED specs with a walkthrough page: 10-15 marketplace-inventory (`SPEC, APPROVED by the owner 2026-11-11 05:53`), 11-29 explain-plugin-wave-1 (`APPROVED 2026-11-29 by the owner` — the other word order), 12-02 explain-plugin-wave-2, 12-03 concurrency-control | `grep -rl '^\*\*Status: ' docs/superpowers/specs docs/superpowers/plans`, re-run at `0b0fe123` (round 1 fold; the first draft said 2, measured by hand — R1-CL-H1) |
| Approved documents with a walkthrough whose Status is readable but carries no approval sentence | 1: the 11-23 goal-node-tree spec (`✅ approved — the owner walked every ✍ row … on 2026-11-23 21:03–21:22`) | `parse_status` → `shipped`; Task 9's `APPROVAL` does not match |
| Walkthrough pages under `docs/explainers/` | 10; Task 10 types 7, the other 3 (09-25 backlog-117, 09-25 velocity-prespec, 11-03 topic-review-q0) stay legacy | `ls docs/explainers \| grep walkthrough \| grep -v fragment` |
| Living documents whose Status is malformed (`state None`, a `why`) | 68 of 215 at `0b0fe123`; 0 of them mention `needs you` in any spelling | `living_documents()`; `why` set; the Status text searched for `needs[\s_-]*you`, case folded |
| Walkthroughs the owner answered again on 2026-12-09 | 3: comprehensibility-suite, explain-wave2, concurrency-control | the owner's messages of 10:38, 10:43 and 10:46 as the session capture records them (recorded, not proven) |
| Documents anchored to `dashboard-decisions` | 0 | `grep` for the `Anchor:` header naming it under `docs/` |
| `PAGE_SOURCES["goals"]` | still `docs/roadmap-to-launch.md` | `PAGE_SOURCES` in `scripts/regen-pages.py` |
| Mutation pins | `goal-tree.py` 702, `brief-compose.py` 150, `explainer-serve.py` 257, `page_markup.py` 87, `check-goal-status.py` 16, `check-ask-store.py` 54, `check-features.py` 79, `regen-pages.py` 68, `ask_answerer.py` 66 | `scripts/mutations/expected_mutations.py` |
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
- **The composer changes only where Tasks 8 and 9 say.** An untyped fragment composed as a generated page (its
  `--slug` is a generated type, with `--out` — every generator's call today) or over an existing untyped page
  (Task 8's rules 2 and 3), and `--reship-seed`, writes the bytes it writes today — including a page with decision cards: Task 9's send gate is spliced into `DECISION_JS` only
  for a typed walkthrough, and its marker is replaced by the empty string otherwise.
- **No legacy page is rewritten** except the seven Task 10 pages.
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

S1, S2 and S3 touch disjoint scripts and may run in parallel, with ONE ordering: Task 9 (S3) consumes `NEGATED`
from `check-goal-status.py`, where Task 4 (S2) moves it, so S3's Task 9 starts after S2 has merged (R1-CL-M5).
S4 follows S3. The shared ledgers
(`docs/backlog.md`, `expected_mutations.py`) are the coordinator's at landing.

## Review focus

Five inputs the spec implies and no FAILS IF names. Each has a case in the task that owns the code.

1. **A document approved in other words** (`✅ approved — the owner walked every row`, the 11-23 spec's form;
   `APPROVED 2026-11-29 by the owner`, the wave-1 word order), **or a Status line `parse_status` cannot read**
   (`**Status: APPROVED …`, the 12-02 wave-2 spec's form). Expected: other wordings show no APPROVED banner
   (Task 9, 9.4); an unreadable Status is `unread`, never `open` (Task 9, 9.10). Task 10 normalises the four
   approved specs of these forms that have walkthroughs, and the 11-23 one.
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
  `needs_from_ledger` is called, the `needs_lines` all-clear sentence; `NEGATED` becomes a reference)
- Modify: `scripts/check-goal-status.py` (`NEGATED` moves here, beside `STATUS_LINE`; `NEEDS_WORDS`)
- Modify: `scripts/mutations/goal-tree.json`, `scripts/mutations/check-goal-status.json`,
  `scripts/mutations/expected_mutations.py`

**Interfaces:**
- Consumes: `living_documents(repo)` and `STATUS_LINE`, `HEAD_LINES` in `scripts/check-goal-status.py`; `_item`
  in `scripts/goal-tree.py`.
- Produces: `needs_from_documents(repo: pathlib.Path) -> tuple[list[dict], list[str]]` — one item per living
  document whose parsed state is `needs-you`: kind `decision`, source `documents`, ref the file's name, href its
  `/src/` path, no identity. **Text (R1-CL-L1):** `living_documents` returns no heading, so the reader reads each
  needs-you file once more for its first line starting `# `, cut by `_SS.clean(…, 160)`; a file with no such line
  uses its name. This is a read of the heading, not a second Status parse. The second value is the problems:
  `living_documents` RAISING `ValueError` (caught here, never propagated — the whole NEEDS YOU block must not
  fall), a needs-you file that cannot be re-read, and **a malformed Status that names the owner's wait
  (R1-CX-M2):** a document whose `state` is None with a `why`, and whose Status text (re-read through
  STATUS_LINE over the first HEAD_LINES (both consumed above)) matches `NEEDS_WORDS = re.compile(r"needs[\s_-]*you", re.I)`, is a
  problem naming the file and its `why` — so the source is NOT READ and the all-clear cannot be drawn. A
  malformed Status that does not mention it (68 today, e.g. `**Status:** Approved`) is not a problem: those are a
  different field under the same name (`check-goal-status.verdict`'s docstring), and making them NOT READ would
  make the source permanently unread. BOUND, stated: a malformed needs-you declaration in other words is missed.
  `NEEDS_SOURCES = ("asks", "ledger", "backlog", "documents")`; the problems join `errors["documents"]`.
- Produces (R1-CL-M5): `check-goal-status.NEGATED` — the regex `goal-tree.py` defines today, moved verbatim; in
  `goal-tree.py` the line becomes `NEGATED = _CHECK_GOAL_STATUS.NEGATED`, loaded the way `_CHECK_FEATURES` is.
  `settled_in_prose` is unchanged. Task 9's `approval` consumes the same object, so the goal tree and the banner
  cannot disagree about what negates a sentence.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 4.1 | a spec saying needs-you makes NEEDS YOU non-empty | fixture repo, one spec with `**Status:** 🟠 needs-you — x`, no ask, no ledger entry, no row | 1 item, source `documents`; `needs_state` is `items` |
| 4.2 | a superseded spec does not | the SAME file with `**Status:** ⛔ obsolete — superseded` | 0 items; `needs_state` is `none` |
| 4.3 | a plan counts as a document | the 4.1 line in `docs/superpowers/plans/` | 1 item |
| 4.4 | current, shipped, parked and status-less documents add nothing | one of each | 0 items |
| 4.5 | a needs-you document and an open ask about it stay two items | 4.1 plus an ask naming the file | 2 items, neither in the other's `also` |
| 4.6 | an unreadable tree is NOT READ, never nothing | `living_documents` raises | `errors["documents"]` set; `needs_state` is `not-read`; the line names `documents` |
| 4.7 | the all-clear names four sources | everything read, nothing found | the sentence lists documents too |
| 4.8 | a malformed needs-you Status is NOT READ, never the all-clear | ONE file at two Status values: `**Status:** 🟠 needs you — x` (no hyphen: `parse_status` → None + why), then `**Status:** Approved` | first: 0 items, `errors["documents"]` names the file, `needs_state` is `not-read`, the all-clear sentence absent; second: no error, `needs_state` is `none` |
| 4.9 | the item text is the heading | 4.1's file with `# The x design` as its first line; then with no `#` line | text `The x design`; then the file name |
| 4.10 | goal-tree's `NEGATED` IS check-goal-status's | load both | `goal_tree.NEGATED is check_goal_status.NEGATED` |

In `check-goal-status.py`'s suite, one case for the moved regex: `NEGATED reads "not yet" and "never" before the
word` — `NEGATED.search("it is not yet ")`, `NEGATED.search("it is never ")` truthy, `NEGATED.search("it is ")`
None.

4.1 and 4.2 are ONE case over one file at two Status values, so the case cannot pass for an ambient reason; so
is 4.8.

- [ ] **Step 1: Write the failing cases** 4.1–4.10 and the `NEGATED` case. Run `python3 scripts/goal-tree.py
  --self-test` and `python3 scripts/check-goal-status.py --self-test`. Expected: FAIL, `needs_from_documents` and
  `check_goal_status.NEGATED` are not defined.
- [ ] **Step 2: Implement** the reader (load `check-goal-status.py` as `_CHECK_GOAL_STATUS`, the way
  `_CHECK_FEATURES` is loaded; never a second Status parser), add it to the assembly beside `needs_from_ledger`
  inside the same `try` shape the backlog loop uses (an exception is `errors["documents"] = "<why> — NOT READ"`),
  and move `NEGATED`.
- [ ] **Step 3: Run** both suites, then `python3 scripts/goal-tree.py --snapshot --print` on the real repository.
  Expected: PASS; NEEDS YOU lists the three 2026-10-19 documents, and the 11-02 spec only if Task 1 has not landed;
  no `documents` NOT READ line (0 malformed needs-you declarations measured).
- [ ] **Step 4: Mutations.** MOVE the manifest entry `backlog #496: clause 1's negation drops \`not yet\`` from
  `goal-tree.json` to `check-goal-status.json`, its `file` now `scripts/check-goal-status.py` and its `expect` the
  new `NEGATED` case (two-file edit: the anchor moved with the line). Add 4 to `goal-tree.json` (the state test
  accepts `current`; the reader returns no items on an exception; `documents` dropped from `NEEDS_SOURCES`; the
  `NEEDS_WORDS` test dropped) expecting 4.4, 4.6, 4.6, 4.8. Pins: `goal-tree.py` 702 − 1 + 4 = **705**,
  `check-goal-status.py` 16 + 1 = **17**. Run the anchor resolve over all manifests; sweep each script.
- [ ] **Step 5: Commit:** `Goal tree NEEDS YOU: a spec or plan whose Status says needs-you is listed`.

**FAILS IF:** a living document's Status is `needs-you` and NEEDS YOU does not list it, or an obsolete one is
listed; or a malformed Status naming `needs you` leaves NEEDS YOU drawing its all-clear (4.8).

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
- Modify: `scripts/check-ask-store.py` (a sibling of `read_asks` over the same `_judge_asks`), its manifest and pin
- Modify: `scripts/goal-tree.py` (a pure annotator, its call after `consolidate`, `_item_line`, `needs_html`), its
  manifest and pin

**Interfaces (round 1 fold, R1-CL-H2 — the first draft had no input, no call site, no NOT READ path, and wrote a
`flag` slot another writer owns):**
- Input — ONE parser. `read_asks` returns OPEN asks only (`_judge_asks` skips any `answered(text)`), so
  `check-ask-store.py` gains `read_answered_asks(directory: pathlib.Path) -> tuple[list[dict], list[str]]`: the
  same listing and the same `_judge_asks`, given a `want="answered"` argument (default `"open"`, so `read_asks`
  and its callers are unchanged) that keeps the answered asks and skips the open ones. Same dict shape, plus ONE
  key for answered asks only: `asked` — the body lines BEFORE the answer line (R2-CX-M2: `body` is every line after
  the heading, the answer included). The boundary has ONE definition: `answered` is refactored onto a new
  `answer_line(text) -> int | None` (the index of the first unfenced `## Answer` line, the rule `answered` applies
  today), `answered(text)` becoming `answer_line(text) is not None`; `asked` is cut at that index.
- Rows — none are re-read. The items `needs_from_backlog` already built are exactly the rows for which
  `needs_owner` is true, each carrying `row` (the shape `consolidate`'s cases build: `dict(_item(…), row=5)`).
- Produces: `answered_waits(asks: list[dict], items: list[dict]) -> dict[int, list[str]]` — PURE: row number to
  the stems of the answered asks whose `identity(question + "\n" + asked)` names that row — never `body`, so an
  answer that mentions another row cannot make the declared identity ambiguous (R2-CX-M2), over the TOP-LEVEL items with a
  `row` key. Its caller sets `item["answered_by"] = stems` — a NEW key, never `flag` (`flag` stays
  `settled_in_prose`'s and the "may already be answered by" note's). `_item_line` and `needs_html` draw it after
  any flag: `⚠ answered in <stem> — if so, write NEEDS-OWNER answered`.
- Call site: in the NEEDS YOU assembly, immediately after `src["needs"] = consolidate(needs)`, inside a `try`:
  `read_answered_asks(root / ASKS_REL)`; its problems that the open read did not already name (string equality),
  or its exception (`answered asks NOT READ (<type>: <why>)`), are collected into `extra`. R2-CX-H2: the open
  read sets `errors["asks"]` ONLY when it has problems (`if problems: errors["asks"] = …` in the NEEDS YOU
  assembly), so the key is normally ABSENT and an append would raise `KeyError`. When `extra` is non-empty:
  `prior = errors.get("asks")`; `errors["asks"] = "; ".join(([prior.removesuffix(" — NOT READ")] if prior else [])
  + extra) + " — NOT READ"` — one suffix, the open read's message kept. Unreadable is NOT READ, never "nothing
  flagged".

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 6.1 | an answered ask naming a waiting row marks it | a `NEEDS-OWNER` row 5 plus an answered ask carrying `decision: backlog #5` | the row's item has `answered_by == [stem]`; `--print` and the page show the line |
| 6.2 | marked answered, the row and its mark go | 6.1's world, the row's marker followed by `answered` | no item for row 5 |
| 6.3 | no identity, or another row, marks nothing | the ask with no token; then with `decision: backlog #6` | no `answered_by` |
| 6.4 | both marks are drawn | 6.1 plus the row's status saying `DECIDED` after its marker | `flag` (settled) AND `answered_by` both on the page |
| 6.5 | an unreadable answered read is NOT READ, whether or not the open read had problems (R2-CX-H2) | (a) FIRST the control (R3-CL-L2): a fixture world in which the open read has no problems — a clean `docs/asks/`, a main checkout that can be named, no other-checkout copy — with `read_answered_asks` NOT raising; then the SAME world with it raising; (b) the open read with one problem AND `read_answered_asks` raising | (a) the control leaves `"asks" not in errors` (so the next line exercises the missing-key path); then collection completes (no `KeyError`), `needs_not_read` has an `asks:` line naming `answered asks`, `needs_state` is `not-read`. (b) ONE `asks:` line holding both messages and exactly one `— NOT READ`. (a) is RED against the round-1 draft's append |
| 6.6 | the two readers split one directory | `check-ask-store.py` suite: one open, one answered ask | `read_asks` → the open; `read_answered_asks` → the answered |
| 6.6b | `asked` stops at the answer line, by `answered`'s own rule | `check-ask-store.py` suite: `# Q?\nwhy\n## Answer\nyes\n`; then a body with a FENCED `## Answer` before the real one | `asked == "why"`; then `asked` holds the fenced block |
| 6.7 | an answer that names another row does not unmark the asked one (R2-CX-M2) | 6.1's world, the ask's answer adding the line `decision: backlog #6 is the follow-up` | row 5's item has `answered_by == [stem]`. RED against `identity(question + body)` (two tokens → `None`) |

- [ ] **Step 1: Write the failing cases** 6.1–6.5 and 6.7 in `goal-tree.py`, 6.6 and 6.6b in `check-ask-store.py`. Run both
  suites. Expected: FAIL.
- [ ] **Step 2: Implement**; the marked row stays in *waiting until picked* (it is still waiting by its own
  text; the mark is what the reader acts on).
- [ ] **Step 3: Edit the skill step.** Run `python3 scripts/check-ask-store.py --self-test` and the goal-tree suite.
- [ ] **Step 4: Add 7 mutations:** in `check-ask-store.json` (2), `want` ignored (the answered reader returns open
  asks) expecting 6.6, `asked` cut ignoring the fence (`answer_line` bypassed for a raw `## Answer` search)
  expecting 6.6b; in `goal-tree.json` (5), the row not compared (any answered ask marks every row) expecting
  6.3, `answered_by` not drawn expecting 6.1, the answered read's exception swallowed expecting 6.5, the open
  read's message overwritten instead of kept expecting 6.5(b), `body` read instead of `asked` expecting 6.7. Pins
  `check-ask-store.py` 54 + 2 = **56**, `goal-tree.py` 709 + 5 = **714**; sweep each script. Commit: `Goal tree: an
  answered ask whose row still waits is marked; the skill writes both`.

**FAILS IF:** an answered ask references a row that still waits on the owner and the page does not say so.
**BOUND:** the same-commit rule itself is a skill instruction; only its lagging symptom is detected. Only this
checkout's `docs/asks/` is read for answers — an answer recorded only on an unmerged branch or another worktree
(backlog #862's copies) is not seen here. A row merged into an open ask's `also` is not marked (the open ask is
already blocking, so the owner is looking at it).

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
  `walks(document: str) -> str | None` — the content of the one `<meta name="walks">`, `None` when there is none.
  Its OWN rules (round 1 fold, R1-CX-H3 — the first draft said "same rules", which would have rejected every path
  against `HAND_TYPES`): RAISES `ValueError` on two declarations, and on a value that is not a repository-relative
  document path — empty, absolute, containing a `..` or `.` segment, a backslash or a NUL, or not ending `.md`.
  It never touches the file system (existence is the composer's and the server's question);
  `walk_repo(served_root: pathlib.Path, fallback: pathlib.Path) -> pathlib.Path` (R1-CL-M4) — the repository a
  `walks` path resolves against: `served_root.parent.parent` when the served root is a project's
  `docs/explainers` (its name `explainers`, its parent's `docs` — the shape `brief-compose`'s served-root rule
  already recognises), else `fallback`. PURE, lexical, no resolve.

- [ ] **Step 1: Write the failing cases:** `six types, each with a sentence ending in a question mark`; `no two
  sentences are equal after case and whitespace are folded`; `page_type reads one declaration` / `returns None for
  none` / `refuses two` / `refuses an unknown type`; `a declaration inside a comment or a script is not one`
  (parse with `html.parser`, never a regex over the text); `walks reads docs/superpowers/specs/x.md` / `returns
  None for none` / `refuses two` / `refuses each of: "", "/etc/x.md", "docs/../x.md", "docs/x.txt", "docs\\x.md"`;
  `walk_repo: <p>/docs/explainers → <p>; ~/explainers → the fallback`. Run `python3 scripts/page_markup.py
  --self-test`. Expected: FAIL.
- [ ] **Step 2: Implement.** **Step 3: Run.** Expected: PASS.
- [ ] **Step 4: Add 5 mutations** (two declarations accepted; unknown type accepted; a commented declaration
  read; a `..` segment accepted by `walks`; `walk_repo` always returns the fallback); pin `page_markup.py` at
  **92**; sweep. Commit: `Page types: one registry of six questions (backlog #479)`.

**FAILS IF:** a listed case is red.

### Task 8: the composer reads the type (Q4-A; backlog #813 item 2)

**Files:**
- Modify: `scripts/brief-compose.py` (`main`, and where `compose` builds the head), its manifest and pin
- Modify: `.agents/skills/shared/explainer-delivery.md` (the one place the delivery loop is described)
- Modify: `scripts/ask_answerer.py` (`Composer`, `compose_with_brief_compose`, `write_into_page`, the suite's
  stand-in composers and its end-to-end fixture), its manifest and pin
- NOT modified (Phase 6): `scripts/goal-tree.py`, `scripts/gen-backlog-page.py`, `scripts/gen-features-page.py`,
  `scripts/gen-goals-page.py` — each already passes the `--slug` and `--out` rule 2 reads
- Modify (R2-CO-1): `scripts/check-explain-wave1.py` (`FIRST_FRAGMENT` gains `<meta name="page-type"
  content="topic">` — it composes with NO `--out`, so the untyped refusal would otherwise red Target 16 and the
  acceptance script; both find the page by the suffix `first-page.html`, which `<date>-topic-first-page.html` keeps)

**Interfaces:**
- Consumes: `page_type`, `walks`, `TYPE_META`, `WALKS_META`, `HAND_TYPES` (Task 7).
- Produces: a composed page whose `<head>` carries the fragment's `page-type` meta, and its `walks` meta, exactly
  once each; the default name `<date>-<type>-<slug>.html`.

Decisions: there is NO `--type` flag — the fragment is the one declaration — and NO option by which a caller
declares a fragment untyped (round 2's `--untyped` is withdrawn: Phase 6,
`docs/reviews/architecture-review-2026-12-09-comp-suite-composer.md`). A `walkthrough` fragment must also declare
`walks`, naming a file that exists under `docs/` of the repository; a `topic` fragment must not declare `walks`.

- **Which compose may run — ONE rule in `brief-compose.main`, tried in this order; the first that holds decides.**
  The spec's words, §5: *"A new hand-written page is given its type when it is composed, and nothing else the
  composer does today changes. FAILS IF a new page is composed with no type, or the composer's own suite or any
  generator's composed page changes otherwise."* It is a DECIDED clause (R2-CX-H1; round 1's rejection of
  R1-CL-M3 was WRONG), and each rule reads a fact where it already lives — none is a caller's statement about the
  fragment:
  1. **The fragment declares a type** (`page_type(fragment)` is `topic` or `walkthrough`) → that type. Nothing
     below is consulted, so no option can make a typed fragment fail (R3-CL-H1), and a recompose inherits the
     type because it composes the fragment.
  2. **Else `--slug` is a generated type and `--out` is given** → a generated page, composed exactly as today.
     The generated types are `PAGE_TYPES` minus `HAND_TYPES` — spec §5's *four `REGENERABLE` keys* — and every
     generator ALREADY passes its own: `goal-tree.write_page` `--slug goal-tree`, `gen-backlog-page.main` `--slug
     backlog-table`, `gen-features-page.main` `--slug features`, `gen-goals-page.main` `--slug goals`, each with
     `--out`. So NO generator is edited, its argv is today's, and there is no flag to forget (R3-CL-M1). With
     `--out` the slug reaches no composed byte (measured in the review).
  3. **Else a page exists at `--replaces`, and that page declares no type** → a recompose of an existing legacy
     page, which is not a NEW page; composed as today. `--replaces PAGE` is a new option whose default is `--out`
     (as `--exclude`'s is — backlog #847's lesson: what `--out` cannot mean for a caller composing into a private
     file gets its OWN option). "Exists" is a regular file; its type is `page_type(<its text>)`. A replaced page
     that DOES declare a type, or whose declaration `page_type` refuses, refuses the compose: a recompose never
     drops a type.
  4. **Else refused**, exit 2, naming the two types and the meta line to add, BEFORE anything is written (neither
     the page nor the `.fragment.html` copy).
  `--reship-seed` writes `seed_now`, never a fragment, and is outside the rule.
- **The one caller that passes `--replaces`: `ask_answerer`.** `write_into_page` composes the edited fragment into
  `<root>/.ask/tmp/<id>/` and then renames it over the real page, so `--out` is not the page being replaced.
  `Composer` becomes `Callable[[pathlib.Path, str, pathlib.Path, pathlib.Path | None], tuple[int, str]]`;
  `write_into_page` passes the `page` that `page_files` returned, and `compose_with_brief_compose` adds
  `--replaces <page>` whenever it is not `None` — unconditionally, with no read of the fragment (the composer is
  the one reader of the declaration). The suite's stand-in composers take the fourth argument.
- **BOUNDS, each with what is observed instead:**
  (a) a hand-written compose that names a generated type (`--slug goals --out x.html`) composes untyped — a wrong
  statement visible in the command; a page committed that way is failed by Task 11 (11.3).
  (b) Any untyped compose over a file that already exists is a recompose: a page whose content is swapped under a
  legacy name is seen by no check here.
  (c) A legacy fragment whose page is GONE is no longer recomposed by the answerer — nothing is replaced, so it is
  a new page with no type. The answer stays in the ledger panel, reason `brief-compose exit 2` (case A3).
  (d) A generator that later renames its `--slug` is refused in production: `gen-features-page.py` and
  `gen-goals-page.py` then say `FAILED — brief-compose did not write`, `gen-backlog-page.py` writes its page
  `WITHOUT the Ask tray` and exits 0. No suite composes those three through the real composer today
  (`regen-pages.py --self-test` launches fakes), so Step 3 observes them once by hand; nothing guards it after.
- **Filed against this task after round 4, open (not a fix here — the build may take them if cheap):** backlog
  #891 (R4-CX-H1: rule 3 admits an unrelated untyped `--replaces` with a fresh `--out`) and backlog #892
  (R4-CX-M1: case 8.8 has no baseline from today's composer).
- **Which repository `walks` names a file in (R1-CL-M4):** `page_markup.walk_repo(<served root>, <cwd>)`, the
  served root being `brief-compose`'s own served-root reading (`EXPLAINER_SERVE_ROOT`, else `~/explainers`). So a
  page for another project, served from `<project>/docs/explainers`, resolves `walks` against `<project>`; a page
  in `~/explainers` against the directory the composer was run from, as every other repository read in the
  composer does. The server uses the same function (Task 9).
- **One writer of the meta (R1-CL-M6):** the fragment. `compose` WRITES NO meta: the declaration passes through
  in the fragment's head text as every other head element does, so a page holds exactly what its fragment holds.
  Two declarations, in the head or after the first `</style>`, are refused before compose runs (`page_type` reads
  the whole fragment). A recompose is a compose of the fragment, never of the page, so it cannot add a second.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 8.1 | a walkthrough's default name carries its type | typed fragment, `--slug x`, no `--out` | `<date>-walkthrough-x.html`; no `-brief-` |
| 8.2 | a topic's default name is `-topic-` | same, type `topic` | `<date>-topic-x.html` |
| 8.3 | the page carries the declaration once | 8.1's page | `page_type(page) == "walkthrough"`; `walks(page)` is the fragment's |
| 8.4 | a recompose leaves one declaration | compose 8.1's copied fragment again with `--out` | still exactly one of each meta |
| 8.5 | two declarations are refused | fragment with both types | exit 2, both named, no file written |
| 8.6 | an unknown type is refused | `page-type` `brief` | exit 2, no file written |
| 8.7 | no type, no generated slug and no `--out` is refused | untyped fragment, `--slug x` | exit 2; the message names the meta line |
| 8.8 | a generated page composes as today, for each generated type | untyped fragment, `--out <fresh>`, `--source` the tray fixture, `--slug` looped over the suite's OWN literal `("goal-tree", "backlog-table", "features", "goals")`; plus an identity assertion: the composer's generated set `== set(PAGE_TYPES) - set(HAND_TYPES) ==` that literal | exit 0 each; the four pages are byte-equal to each other once the build time is cut, and the page holds no `page-type` meta |
| 8.9 | `--reship-seed` is unchanged | the existing case | `seed_now` bytes, as today |
| 8.10 | a walkthrough with no `walks`, or a missing file, is refused | two fragments | exit 2 each |
| 8.11 | `walks` resolves against the served project | two fixture repositories, each with `docs/superpowers/specs/x.md`, only the second's served root set; the file then deleted from the second only | composes; then exit 2 naming the second's path (the first's copy does not satisfy it) |
| 8.12 | a fragment declaring one type twice in two places is refused | `page-type walkthrough` in the head and `page-type topic` after `</style>` | exit 2, both named, no file written |
| 8.13 | a new hand-written page composed with `--out` and no type is refused; over an existing untyped page it is a recompose (R2-CX-H1) | untyped fragment, `--slug x`, `--out <tmp>/2026-12-09-x.html` in a fresh temporary directory outside any repository, `--source` the suite's tray fixture (R3-CL-L1: with no tray source the compose fails for an unrelated reason); then the SAME argv once an untyped page exists at that path | exit 2, the message names the meta line, neither the page nor its `.fragment.html` copy written; then exit 0 and the page rewritten. RED against the round-1 draft (untyped + `--out` composed) |
| 8.14 | a generated type with no `--out` is not a generated page | untyped fragment, `--slug goals`, no `--out`, `--source` the tray fixture | exit 2, no file written (a default-named page is a new hand-written page by construction) |
| 8.15 | `--replaces` names the page a private-folder compose replaces | untyped fragment, `--slug x`, `--out <tmp>/private/p.html` (fresh), `--source` the tray fixture, `--replaces PAGE` with PAGE (a) missing, (b) an existing untyped page, (c) an existing page declaring `topic`; then a TYPED `topic` fragment with each of the three | (a) exit 2; (b) exit 0, the page written at `--out`, PAGE's bytes untouched; (c) exit 2, the message names `topic` (a recompose never drops a type), nothing written; the typed fragment: exit 0 all three times (R3-CL-H1 — no option makes a typed fragment fail) |

`scripts/ask_answerer.py` suite — the recompose, through the REAL composer (R3-CL-H1):

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| A1 | an answer is written into a TYPED page | the end-to-end fixture (its `body.html` and `no-h2.html` now declare `topic`), `write_into_page` with `compose_with_brief_compose` | `written` is true; the page holds the answer and exactly one `page-type` meta. RED against the round-2 draft (`--untyped recompose` on a typed fragment exits 2) |
| A2 | an answer is written into a LEGACY page | A1's composed page and fragment copied under another name with the meta line removed from BOTH files; the same call | `written` is true; the page has no `page-type` meta. RED if `--replaces` is not passed |
| A3 | a legacy fragment whose page is gone is not recomposed | A2's fragment alone (`page_files` returns no page) | not written; the reason carries `brief-compose exit 2`; no page appears |

- [ ] **Step 1: Write the failing cases** 8.1–8.15 and A1–A3. The composer suite's `rootcase` and `first` cases
  compose with no `--out`: give their fragments the `topic` declaration and assert `-topic-` (backlog #813 item
  2). Its THREE untyped `--out` calls (enumerate them: `grep -n "main(\[" scripts/brief-compose.py | grep -- --out`)
  are each one of the three rules, and none gains an option: *main lifts from the OTHER page, not the one it is
  overwriting* composes over a page that exists (rule 3, argv unchanged); the `--exclude` case models goal-tree's
  private `--out`, so its `--slug` becomes `goal-tree` (rule 2); *following the remedy … --source the seed page* is
  a new hand-written page, so its fragment gains the `topic` declaration (rule 1). These three and the two above
  are the only permitted changes to existing cases. Run `python3 scripts/brief-compose.py --self-test` and
  `python3 scripts/ask_answerer.py --self-test`. Expected: FAIL.
- [ ] **Step 2: Implement** the rule in `brief-compose.main` and `--replaces` in `ask_answerer`; add the `topic`
  meta to `check-explain-wave1.FIRST_FRAGMENT` and to `ask_answerer`'s end-to-end fixtures. No generator and no
  line of `goal-tree.py` is edited.
- [ ] **Step 3: Run** both suites, then the suites of `goal-tree.py` and `check-explain-wave1.py`, then EACH real
  generator once through the real composer, since no suite does that for three of them (R3-CL-M1:
  `regen-pages.py`'s suite launches fakes; `gen-features-page.py`'s and `gen-goals-page.py`'s never compose):
  with `T=$(mktemp -d)` and `HOME` unchanged (so the served folder supplies the tray), run `python3
  scripts/gen-features-page.py --out $T/f.html`, `python3 scripts/gen-goals-page.py --out $T/g.html` and `python3
  scripts/gen-backlog-page.py --out $T/b.html`. Expected: exit 0 each; each page contains `id="qbox"`; the
  backlog generator's output says `Ask tray lifted` and not `WITHOUT the Ask tray` (it exits 0 on a refused
  compose, so the exit code alone proves nothing). If the served folder holds no tray page this run CANNOT RUN —
  record it NOT RUN, never passed. Then the anchor resolve over ALL manifests. Expected: PASS, no generator case
  changed. ⚠ This run is a one-time observation at build, not a standing guard (BOUND, above).
- [ ] **Step 4: Edit `explainer-delivery.md`:** the fragment's first lines carry the type (and, for a
  walkthrough, the walked document); the compose command's default name. Run `python3
  scripts/check-explainer-delivery.py`.
- [ ] **Step 5: Add mutations.** `brief-compose.json`, 8: the untyped refusal dropped; the name ignores the type;
  `compose` adding a `page-type` meta of its own; `walks` not required; `walks` checked against the cwd instead of
  `walk_repo`; ANY `--out` admits an untyped fragment (the round-1 rule); a generated slug admitted with no
  `--out`; the replaced page's own type not read — expecting 8.7, 8.1, 8.4, 8.10, 8.11, 8.13, 8.14, 8.15; pin
  `brief-compose.py` at 150 + 8 = **158**. `ask_answerer.json`, 1: `--replaces` not passed → A2; pin
  `ask_answerer.py` at 66 + 1 = **67**. Sweep each script on its own.
- [ ] **Step 6: Commit:** `Composer: a page takes its type from its fragment; walkthrough is a type (Q4-A)`.

**FAILS IF:** spec §5 *owned by the Q4-A work* and §6.2 Q4-A; 8.8 or 8.9 is red.

### Task 9: a walkthrough shows its approval state, read from the Status line

Raised by the owner 2026-12-09: an approved walkthrough carried no banner and its cards still invited answers, so
two approved walkthroughs were answered again a week later. The state has ONE source, the walked document's
`**Status:**` paragraph, read when the page is viewed.

⟳ 2026-12-09 (land-1209b): the Status grammar this task consumes and adds (`STATUS_LINE`, `HEAD_LINES`, `parse_status`,
`NEGATED`, `APPROVAL`, `approval`), with its cases and mutations, now lives in `scripts/page_markup.py`;
`check-goal-status.py` imports it back. The server ships in `explain-wave-1`, which does not ship that guard.

**Files:**
- Modify: `scripts/check-goal-status.py` (the approval reader, beside `parse_status`), its manifest and pin
- Modify: `scripts/explainer-serve.py` (a `/_approval` route beside `/_stale`; `approval_verdict`; the injected
  client `RELOAD_JS`), its manifest and pin
- Modify: `scripts/brief-compose.py` (the send gate spliced into `DECISION_JS` for a typed walkthrough), its
  manifest and pin
- Modify: `docs/process-checklists.md` (*Spec content requirements*: the approval sentence form)

**Interfaces:**
- Consumes: `page_type`, `walks`, `walk_repo` (Task 7); `STATUS_LINE`, `HEAD_LINES`, `parse_status` and `NEGATED`
  (moved there by Task 4) in `scripts/check-goal-status.py`; `resolve_page`, `ROOT`, `REPO` in
  `scripts/explainer-serve.py`; `DECISION_JS`, `send` in `scripts/brief-compose.py`.
- Produces: `APPROVAL = re.compile(r"\bAPPROVED by the owner (\d{4}-\d{2}-\d{2})(?: (\d{2}:\d{2}))?")`;
  `approval(text: str) -> str | None` — the date, with the time when written, of the first `APPROVAL` match in
  the Status PARAGRAPH (the `**Status:**` line through the line before the first blank line, inside the first
  HEAD_LINES, consumed above) for which `NEGATED.search(paragraph[:match.start()])` is None — the ONE negation regex the goal
  tree's `settled_in_prose` uses (R1-CL-M5), never a second copy.
- Produces: `approval_verdict(page_html: str, repo: pathlib.Path) -> str`, in `explainer-serve.py`, `repo` being
  `walk_repo(ROOT, REPO)` (R1-CL-M4). In order:
  1. `page_type` is not `walkthrough` → `none` (a `ValueError` from `page_type` or `walks` → `unread <page>: <why>`);
  2. the walked file is absent, unreadable, or resolves outside `repo` → `unread <path>: <why>`;
  3. parse_status (consumed above) returns no state — malformed `(None, why)` OR absent `(None, None)` → `unread <path>: Status not
     readable (<why, or "no **Status:** line in the first HEAD_LINES lines">)` (R1-CX-M1: an unreadable Status is
     never `open`; the 12-02 wave-2 form `**Status: APPROVED …` is the measured input);
  4. state `obsolete` → `obsolete <path>` (R1-CL-L3: whatever sentence it carries);
  5. `approval(text)` → `approved <date[ time]> <path>`; else `open <path>`.

**The client (rounds-1 fold, R1-CX-H2 + R1-CL-M2: closing buttons once is not enough).** Two parts, because the
buttons are drawn by `DECISION_JS` (composed into the page) and the verdict is fetched by `RELOAD_JS` (injected by
the server):
- `RELOAD_JS` fetches `/_approval?p=<this page>` once at load and sets the global `exApproval` to the verdict's
  first word. `approved`: a banner above the content, `APPROVED <date> — <path>. This page is a record; its
  decision cards are closed.`; `obsolete`: `OBSOLETE — <path> is superseded. This page is a record; its decision
  cards are closed.`; for both it disables every `.ex-pick button` (cosmetic only). `unread`: a warning banner
  `approval state NOT READ — <path>`. A failed fetch sets `exApproval = 'unread'` and draws that banner with
  `the server did not answer`. `open`, `none`: nothing.
- **The gate is at the send boundary.** `DECISION_JS` gains the marker `/*EX-WALK-GATE*/` as the first statement
  of `send` after its `exBusy` line. `compose` replaces it with `WALK_GATE_JS` when the fragment's type is
  `walkthrough`, and with the empty string otherwise — so every other page's bytes are today's (Global
  constraints; 8.8). `WALK_GATE_JS`: when `LIVE` and `globalThis.exApproval` is neither `'open'` nor `'unread'`,
  call `fail(box, …)` — `⚠ checking whether the document is approved — try again in a moment` while the verdict is
  undefined, `closed — the document is <verdict>` otherwise — and RETURN before any `fetch`. Every path that
  sends (the choice buttons, `offer`'s redraws, `✎ Other…`, a retry after `busy(box,false)`) goes through `send`,
  so no redraw can bring a live send back. Not `LIVE` (a file, no server): no gate — the BOUND below.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 9.1 | the form with a time is read | `**Status:** 🟠 current — APPROVED by the owner 2026-12-03 20:44 on …` | `2026-12-03 20:44` |
| 9.2 | the form without a time is read | `… APPROVED by the owner 2026-11-09 (10:33, …` | `2026-11-09` |
| 9.3 | a continuation line of the paragraph is read; text after the blank line is not | the sentence on the paragraph's third line; then the same sentence two paragraphs down | the date; then `None` |
| 9.4 | other wordings and negations are not approval, in one case with its positive control | `APPROVED by the owner 2026-12-03` (control); `not APPROVED by the owner 2026-12-03`; `never APPROVED by the owner 2026-12-03`; `not yet APPROVED by the owner 2026-12-03`; `APPROVED 2026-11-29 by the owner` (the wave-1 word order — R1-CL-H1: the one form is a decision, Task 10 rewrites wave-1); `✅ approved — the owner walked…`; `spec approved` | `2026-12-03`, then `None` ×6 |
| 9.5 | the verdict follows the document, in one case at two values | a walkthrough page; its document open, then the sentence added | `open <path>`, then `approved 2026-12-03 20:44 <path>` — the page file untouched between |
| 9.6 | a missing or escaping document is unread | `walks` names an absent file; a symlink in `repo` pointing outside it | `unread …`; never `open`, never `approved` |
| 9.7 | a topic page, a generated page and a legacy page answer none | one of each | `none` |
| 9.8 | the client closes the cards on approved and not on open | a NEW stub, `_run_approval_js(verdict, fail=False)`: `document.querySelectorAll('.ex-pick button')` returns two stub buttons with a `disabled` property, the banner host records what is inserted, and `fetch('/_approval…')` answers the given verdict text (R1-CL-M1: `_run_reload_js` returns `[]` for every selector and `'r1'` for every fetch, so it cannot see a button or a verdict) | `approved 2026-12-03 20:44 docs/x.md`: banner text, both `disabled`, `exApproval == 'approved'`; `open docs/x.md`: no banner, neither disabled, `exApproval == 'open'` |
| 9.8c | the stub is not vacuous (negative control) | `RELOAD_JS` with its approval block cut out, through the same stub, verdict `approved …` | the 9.8 approved assertions are FALSE — the case asserts that |
| 9.9 | the route answers for a page under the served root only | `/_approval?p=` an unknown page, and `%00` | `none`; no traceback |
| 9.10 | an unreadable Status is unread, never open (R1-CX-M1) | ONE walked file at three values: the real 12-02 form `**Status: APPROVED by the owner 2026-12-03 20:41 …`; no Status line; then `**Status:** 🟠 current — APPROVED by the owner 2026-12-03 20:41` | `unread <path>: Status not readable …` twice, then `approved 2026-12-03 20:41 <path>` |
| 9.11 | an obsolete document is closed, not approved (R1-CL-L3) | ONE file at two values: `**Status:** ⛔ obsolete — superseded …; APPROVED by the owner 2026-11-02`; then the marker `🟠 current` | `obsolete <path>`; then `approved 2026-11-02 <path>` |
| 9.12 | the verdict reads the served project's document (R1-CL-M4) | `REPO` = fixture A, served root = `<B>/docs/explainers`; A and B each hold `docs/superpowers/specs/x.md`, A's approved, B's open | `open docs/superpowers/specs/x.md` (B's) |
| 9.13 | a failed verdict fetch is NOT READ, never silence | the 9.8 stub with `fail=True` | `exApproval == 'unread'`; the warning banner names `the server did not answer` |
| 9.14 | no answer is sent before the verdict, or after an approved one (R1-CX-H2, R1-CL-M2) | `brief-compose.py` suite, the EXTENDED `page()` harness (below — R2-CX-M1), running the script extracted from a page composed from a `walkthrough` fragment with one card: click with `exApproval` unset; set `'approved'`, click every button the box offers, then `✎ Other…` and submit | `posts` empty throughout; the box shows the checking text, then `closed — the document is approved` |
| 9.15 | an open verdict sends, including one that arrives late | 9.14's page: click with `exApproval` unset (no post); set `'open'` and click again (1 post); the box now shows the sent answer and offers only `change` (`sent()` empties it), so tick, click `change`, set `'unread'`, and click a choice (R3-CL-L3) | 0, then 1, then 2 posts |
| 9.16 | an untyped page carries no gate | the same card in an untyped fragment composed as a generated page: `--slug goal-tree --out <tmp>/g.html --source <the suite's tray fixture>` (Task 8's rule 2), its script extracted the same way | `exApproval` unset, click → 1 post; the extracted script equals today's `DECISION_JS` with the marker removed |
| 9.17 | the walkthrough's script is the one under test (negative control, R2-CX-M1) | 9.14's script with the `WALK_GATE_JS` text removed (the splice undone), through the same harness | the pre-verdict click POSTs (1 post) — the case asserts that, so 9.14 cannot pass on a script that has no gate |

**The harness for 9.14–9.17 (R2-CX-M1: today's `page(protocol, kids, store, status, tray)` runs the RAW `DECISION_JS`
from `process.argv[2]` in a context it keeps local, so it can neither run a composed page's spliced script nor set
`exApproval`).** Two changes, in the `_harness` text of `brief-compose.py`'s suite: (1) `page` takes an optional
`script` (default the argv[2] source) and runs THAT in its `vm.runInNewContext`; (2) it returns `verdict: v => {
ctx.exApproval = v; }` beside `posts`, so `globalThis.exApproval` inside the script is what the case set (a
contextified object is the script's global). The Python side composes each fixture with `compose` (or `main`
into a temporary `--out`), extracts the ONE `<script>` element whose text starts with `DECISION_JS`'s text up
to `/*EX-WALK-GATE*/` — zero or two such elements fail the case, never skip it — and writes it to a file the
harness reads by path. `node` absent is the existing `buttons: CANNOT RUN` failure, never a pass.


- [ ] **Step 1: Write the failing cases** 9.1–9.4 in `check-goal-status.py`; 9.5–9.13 in `explainer-serve.py`;
  9.14–9.17 in `brief-compose.py`. Run the three suites. Expected: FAIL.
- [ ] **Step 2: Implement** `approval`, then `approval_verdict` and the route (the server loads the gate file by
  path; it does not restate the regex), then `RELOAD_JS`, then the marker and `WALK_GATE_JS`.
- [ ] **Step 3: Run** the three suites. Expected: PASS; 8.8 and 8.9 still green (bytes).
- [ ] **Step 4: Write the sentence form** into `docs/process-checklists.md`: an approved spec's Status paragraph
  says `APPROVED by the owner <YYYY-MM-DD> [HH:MM]`, on a line `**Status:**` opens with the bold closed after the
  colon, because the walkthrough page reads exactly that. Run `python3 scripts/check-docs.py`.
- [ ] **Step 5: Add 12 mutations.** `check-goal-status.json` (2): the paragraph bound dropped → 9.3; the
  `NEGATED` test dropped → 9.4. `explainer-serve.json` (8): an unread document answers `open` → 9.6; a
  non-walkthrough is read → 9.7; a Status with no state answers `open` → 9.10; the obsolete test dropped → 9.11;
  `walk_repo` replaced by `REPO` → 9.12; the client ignores `approved` → 9.8; the client closes cards on `open` →
  9.8; a failed fetch leaves `exApproval` unset → 9.13. `brief-compose.json` (2): the gate's `'open'` test
  inverted (sends while undefined, refuses a late `'open'`) → 9.14 and 9.15; the marker replaced by the empty
  string for a walkthrough → 9.14 (a pre-verdict POST appears).
  Pins: `check-goal-status.py` 17 + 2 = **19**, `explainer-serve.py` 257 + 8 = **265**, `brief-compose.py` 158 + 2
  = **160**. Sweep each script on its own.
- [ ] **Step 6: Commit:** `Walkthrough pages show APPROVED and refuse answers at the send, read from the Status line`.

**FAILS IF:** a typed walkthrough whose document's Status paragraph carries the approval sentence is served with
no APPROVED banner, or a card on it sends an answer (before or after the verdict arrives); or one whose document
is not approved shows the banner; or a walked document whose Status cannot be read is reported `open`.
**BOUND:** a page opened as a file, or on GitHub, runs no client, shows no banner and has no gate (no row;
accepted). A document approved in other words shows none: 3 of 214 documents matched the form at `0196e969`,
Task 10 brings five more, and Step 4 is what makes later ones match.

### Task 10: the approved walkthroughs that exist today

**Files:**
- Modify: the fragment and page of SEVEN walkthroughs under `docs/explainers/` (round 1 fold, R1-CL-H1 — the
  first draft typed four, leaving three approved walkthroughs inviting answers):
  `2026-12-02-brief-comprehensibility-suite-spec-walkthrough`, `2026-12-02-brief-explain-wave2-spec-walkthrough`,
  `2026-12-03-brief-concurrency-control-spec-walkthrough`, `2026-11-24-brief-dashboard-retire-spec-walkthrough`,
  `2026-10-15-brief-marketplace-inventory-walkthrough`, `2026-11-29-brief-explain-wave1-spec-walkthrough`,
  `2026-11-23-brief-goal-node-tree-spec-walkthrough`
- Modify, the Status paragraph's FORM only: `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md`,
  `2026-12-03-concurrency-control-design.md`, `2026-10-15-marketplace-inventory-design.md`,
  `2026-11-29-explain-plugin-wave-1-design.md`, `2026-11-23-goal-node-tree-design.md` (all under
  `docs/superpowers/specs/`)

**Interfaces:**
- Consumes: the composer as Task 8 leaves it; `approval`, `approval_verdict` (Task 9); `parse_status`.
- Produces: seven typed walkthrough pages (they leave the legacy population before Task 11 counts it).

The first three are the pages the owner answered again on 2026-12-09; the other four are every other walkthrough
whose walked document records the owner's approval (the measurement table: four `**Status: ` approved specs,
one `✅ approved` in other words). Names are kept (spec Q4-A: old files keep theirs).

- [ ] **Step 1: Re-measure, then run the falsifier.** `grep -rl '^\*\*Status: ' docs/superpowers/specs
  docs/superpowers/plans` and read each hit against the walkthrough list: a hit that is approved and has a
  walkthrough not named above is a STOP (the plan is stale). Then, for each of the seven walked documents,
  `parse_status` returns a state and `approval` returns a date. Expected today: FAILS for the five specs listed
  under *Modify* (four read no state; the 11-23 one reads `shipped` and no date).
- [ ] **Step 2: Rewrite the five Status paragraphs** — whole lines before and after, keeping every other word:
  - the four `**Status: …` paragraphs: the opening `**Status: ` becomes `**Status:** <mark> <state> — `, and the
    `**` that closed the original bold (the paragraph's LAST `**`, e.g. `Nothing here is implemented.**` in the
    marketplace spec) is removed (R1-CL-L2). Wave-1's `APPROVED 2026-11-29 by the owner` becomes `APPROVED by the
    owner 2026-11-29 21:10` (21:10 is the end of the span its own text records, `21:05–21:10 PST`); the other
    three already read `APPROVED by the owner <date> <time>`;
  - the 11-23 paragraph keeps `✅ approved — …` and gains `(APPROVED by the owner 2026-11-23 21:22)` after
    `approved "with your answers"`, the time being the end of the walk its own text records (`21:03–21:22`).
  The state is what is true at the build (read the roadmap and the commit history for each; do not copy one
  from here). Check per file: the paragraph's count of `**` is even, and Step 1 passes. Run
  `python3 scripts/check-goal-status.py`.
- [ ] **Step 3: Add** the `page-type` and `walks` declarations to each fragment, and set each valueless
  `data-decision` to the answer the walked document records (a click alone answers nothing). Where the owner's
  2026-12-09 answer differs from the recorded one, the recorded one stands (owner, 2026-12-09 10:44).
- [ ] **Step 4: Recompose** each with `--out` its existing page path. Expected: `page_type` of each page is
  `walkthrough`; each page's counter reads `0 remaining`.
- [ ] **Step 5: Verify:** `approval_verdict` of each page against the repository starts `approved`. Open all seven
  through the server and look: banner present, a click sends nothing. Screenshots to `.screenshots/`.
- [ ] **Step 6: Commit:** `Seven approved walkthroughs typed, so they show APPROVED; five Status paragraphs made readable`.

**FAILS IF:** any of the seven pages' verdicts does not start `approved`, or any of the five rewritten paragraphs
has an odd count of `**`.
**Not covered:** the other three walkthrough pages (10 measured, less these seven: 09-25 backlog-117, 09-25
velocity-prespec, 11-03 topic-review-q0) stay legacy and show nothing; backlog #814 owns them.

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
that is not a fragment and declares no type: 84 today less Task 10's seven, so 77 — re-count at build, never copy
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
3. The type is declared in the fragment; there is no `--type` flag and no option that declares a fragment untyped.
   An untyped fragment composes only as a generated page (its `--slug` is a generated type) or over an existing
   untyped page (`--replaces`, default `--out`) — the Phase 6 redesign
   (`docs/reviews/architecture-review-2026-12-09-comp-suite-composer.md`; Task 8).
4. Approval is read at view time by the server, in one fixed sentence form (Task 9).
5. The legacy list is a file under `scripts/`, compared at the fork point (Task 11).
6. The section check reads built pages and is not run in CI (Tasks 12, 13).
7. The same-function half is gated for the one known borrowed number, by `ast` (Task 12).

**Pins are arithmetic, not measurements:** each "pin at N" is the measured pin above plus the mutations the task
adds; a task that adds a different number of mutations states its own.
