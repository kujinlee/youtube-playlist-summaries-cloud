# Backlog status facet Implementation Plan

> **Anchor:** `comprehensibility-suite` — **ADR:** 0010, 0016
> **Goal:** Each status and explainer page answers one question under one design, so the project can be understood from its pages.

**Status:** 🟠 current — DRAFT plan, written 2026-12-13 at `0e5ca1eb0` from backlog #471 and the approved specs
named below; review round 1 (both halves NOT CONVERGED) folded at `adbac7b58`. Slice S2 cannot start until the
owner answers the ask slice S1 writes.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan
> task-by-task (a NEW subagent per task, fold and review round). Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every backlog row states its state as the first word of its `Status` cell, one of four closed values,
and every page and check reads that word and nothing else.

**Architecture:** One new module, `scripts/backlog_status.py`, holds the four values and the one-time migration
tooling (classifier, owner-decides list, ask writer, migration, and a LEGACY reader that the migration reads the
unmigrated file through). `scripts/gen-backlog-page.py`'s `parse` stays the ONE row parser for everything that is
not the migration: it reads the facet into a new `state` key and the text after it into `prose`, derives `closed`
from `state`, and refuses a row whose first word is not one of the four. Every other reader either already goes
through `parse` (and inherits the change) or is switched to it, in the same slice as the data change it depends
on. After the migration lands the classifier, its word map and the pre-facet reader are deleted (architecture review
of 2026-11-02, decision A: normalisation is a one-time migration step, not a permanent parse).

**Tech stack:** Python 3 standard library only; each script's own `--self-test` and case helper; mutation manifests
under `scripts/mutations/`.

**Spec (governs; not re-litigated here):**
- `docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md` §4 (the facet, the migration rule, the
  falsifiers) and §10 Q1;
- `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` (the three things called needs-you; a
  backlog row waits on the owner when `goal-tree.needs_owner` is true, and that predicate becomes
  `status: needs-you` when backlog #471 lands);
- `docs/reviews/architecture-review-2026-11-02-spec-status-facet.md` (the spec carries rules and falsifiers, the
  build carries counts).
- ADRs it stands on, none re-opened: `docs/adr/0010-documents-declare-their-anchor.md` (the anchor above) and
  `docs/adr/0016-names-live-in-one-node-tree.md` (the anchor names a node of `docs/features.md`).

**The row's FAILS IF (backlog #471), each mapped to the task that carries it:**

| The row says it fails if | Carried by |
|---|---|
| a row carries a facet value no registry declares and the parser accepts it | Task 6 (cases 6.2, 6.3; mutations there) |
| a fifth facet appears | already refused today by `TABLE_SCHEMAS` (an unknown header) and `kind_mark` (an unknown `⟦…⟧` field); Task 6 case 6.9 pins both next to the new refusal so the three are read together |
| any page shows an item's state that differs from the backlog row's `status` | Task 7 (cases 7.1, 7.2 over every reader, each by its own projection; Tasks 4 and 5 switch the readers) |

---

## What was measured

Every number in this section was computed at commit `adbac7b58` (branch `plan-471-status`) by running a throwaway
classifier over the real `docs/backlog.md` through `gen-backlog-page.parse`, with Decision 2's word map, the
`first_word` algorithm of Task 1 and the five reasons of Task 1. `docs/backlog.md` and `scripts/` are byte-identical
between `0e5ca1eb0` (the draft's commit) and `adbac7b58` (`git diff --stat` prints nothing). **These counts are a
snapshot: the backlog gains rows on most merges, so Task 2 and Task 5 re-run the measurement at their own commit and
never copy a number from this table.**

| Measured at `adbac7b58` | Count |
|---|---|
| rows `parse` returns (907 in `Items`, 3 in `Found during testing (2026-06-19/20)`) | 910 |
| rows that read CLOSED today (`status_closed`) | 365 |
| rows whose Item cell leads with ✅ (`sev == "done"`) | 360 |
| rows the word map settles with no owner reason: `open` 515, `done` 302, `parked` 3 | 820 |
| rows on the owner-decides list | 90 |
| — first reason `unmapped` (31 read closed today, 25 read open) | 56 |
| — first reason `contradicted-by-tick`: maps to `open`/`parked`, carries a ✅ (all read closed today) | 25 |
| — first reason `done-word-reads-open` (backlog #822, backlog #845) | 2 |
| — first reason `needs-you-candidate` (`goal-tree.needs_owner` true) | 0 |
| — first reason `item-tick-without-severity` (backlog #13, #231, #335, #382, #434, #589, #610) | 7 |
| rows carrying `item-tick-without-severity` at all (the 7 above, and backlog #291, #322, #326, which also carry an `unmapped` reason) | 10 |
| rows for which `goal-tree.needs_owner` is true | 0 |
| open rows carrying a `NEEDS-OWNER` marker (backlog #2, #86, #306, #307, #384), every one followed by `answered` | 5 |
| rows whose `Status` already begins with an exact lowercase value (all ten say `open`; none carries a ✅ in its Status or leading its Item) | 10 |
| rows with an empty `Status` cell | 0 |
| rows with no first word (the first letter-or-digit after decoration is a digit; inside the 56) | 12 |

First words, most frequent first (910 rows): OPEN 368, CLOSED 136, FILED 121, DONE 90, FIXED 68, PENDING 50,
BUILT 16, no word 12, MERGED 9, PARTLY 6, RESOLVED 5, SHIPPED 3, SPEC 2, HALF 2, FIX 2, DEFERRED 2, and one each of
ADOPTED, SCOPE, FUNCTION, NARROWED, BLOCKED, TIER, REOPENED, OWNER, SUPERSEDED, DECIDED, PARKED, X, MOOT, S,
REVIEW, BUILD, REAP, WAIT. Of the 12 no-word rows, 9 are `✅ <date> (…)` closed rows (backlog #836–#914); the other
three open `⟳ <date> …`.

Item cells (910 rows): 360 lead with ✅; of those, 350 read `✅ (was <one severity glyph>)`, 2 carry other
`(was …)` text (backlog #231, backlog #335), 8 carry no `(was`. 38 Item cells hold a ✅ after their first
character; 19 of those do not lead with one (Decision 7: such a ✅ is prose, left alone, and not listed).

Readers that disagree with `parse` today (each measured at `adbac7b58`):
- `check-group-claims.load_rows` (open iff no ✅ in the Status cell) reads OPEN 8 rows `parse` reads closed:
  backlog #110, #143, #343, #354, #428, #465, #941, #950 (their ✅ leads the Item cell only).
- `check-backlog-closure.row_markers` (closed iff the Item cell leads with ✅) reads OPEN 5 rows `parse` reads
  closed: backlog #14, #31, #34, #35, #297; it reads no row closed that `parse` reads open.
- `goal-tree.row_fates` finds a fate on 6 rows; prepending `done ` to each Status cell changes 0 of the six
  (each writes ✅ before its marker, which `FATE_RE`'s second alternative matches anywhere).

Self-test totals at `0e5ca1eb0` (not re-run at `adbac7b58`; `scripts/` is identical): `gen-backlog-page.py` 265,
`goal-tree.py` 784, `check-backlog-closure.py` 20, `check-docs.py` 22, `check-group-claims.py` 31. Mutation pins
in `scripts/mutations/expected_mutations.py` at `0e5ca1eb0`: `gen-backlog-page.py` 90, `goal-tree.py` 756,
`gen-features-page.py` 99, `check-group-claims.py` 12, `check-backlog-closure.py` 6, `check-docs.py` 5.

**INFERRED, not measured:** fixture rows inside `scripts/*.py` self-tests that the facet will break. A static
count of lines shaped like a table row with a status cell found 135 lines in 13 files (`gen-backlog-page.py` 52,
`check-features.py` 18, `batch-ci.py` 14, `goal-tree.py` 8, `check-reference-namespace.py` 7,
`check-plan-leak.py` 7, `check-docs.py` 7, `gen-features-page.py` 5, `check-spend-log.py` 5,
`check-backlog-closure.py` 5, `mkt_seed_repo.py` 3, `check-group-claims.py` 3, `check-closing-table.py` 1). That
is a grep, not a run: which of them reach `parse` is found by Task 5 Step 1's red run, which is the measurement.

---

## Every reader of the Status column or the Item cell's ✅

Listed so that Task 7's cross-reader case has a closed set to walk, and so each switch sits in the slice that
changes the reader's input. "Via `parse`" means the script calls `gen-backlog-page.parse` and reads the row dict.

| File : symbol | What it reads today | After this plan | Switches in |
|---|---|---|---|
| `gen-backlog-page` : `SEVERITY` | `✅` → `"done"` as a severity | the `✅` entry removed | Task 5 (S2) |
| `gen-backlog-page` : `OPEN_MARKS`, `status_closed` | ✅ and open marks in the Status prose, or `sev == "done"` | deleted; `closed` is `state in CLOSED` | Task 5 (S2) |
| `gen-backlog-page` : `parse` | builds `sev`, `was`, `status`, `closed` | adds `state` and `prose`; drops `was`; Task 6 adds the refusal | Tasks 5, 6 (S2) |
| `gen-backlog-page` : `contradiction_errors` | rows not closed whose Item leads ✅ | deleted with its cases | Task 5 (S2) |
| `gen-backlog-page` : `card`, `build`, filter buttons `data-k="state"` | `closed`, `sev == "done"` | `data-state` is the facet value, the badge shows it, counts from `state`; `open` shows `open`, `parked`, `needs-you` | Task 5 (S2) |
| `goal-tree` : `NEEDS_OWNER`, `needs_owner` | marker in the Status prose not followed by `answered` | `row["state"] == NEEDS_YOU` | Task 5 (S2) |
| `goal-tree` : `needs_from_backlog`, `ACTION_SUFFIX`, `settled_in_prose` | the text after the last marker | `prose`; kind from the marker when present (Task 5's rule) | Task 5 (S2) |
| `goal-tree` : `row_fates`, `fate_text`, `FATE_RE` | the whole Status cell, `FATE_RE` anchored at its start | `fate_text(row["prose"])`, so a leading marker still leads | Task 5 (S2) |
| `goal-tree` : `closed_rows` | via `parse`, `r["closed"]` | inherits | — |
| `check-backlog-closure` : `ROW`, `CLOSED_MARKER`, `row_markers` | its OWN reader: the Item cell's first character | calls `parse`, reads `closed` | Task 4 (S2) |
| `check-group-claims` : `load_rows` | its OWN reader: open iff no ✅ in the last cell | calls `parse`, open iff not `closed` | Task 4 (S2) |
| `check-docs` : `backlog_marker_errors`, `check_backlog_closed_markers` | ✅ in Status with a bare severity leading the Item | inverted: a ✅ leading an Item cell is the error | Task 5 (S2) |
| `check-docs` : `backlog_shape_errors` | row shape only | unchanged; listed because it walks the same rows | — |
| `gen-features-page` (`closed`, `sev`, `was` at its row readers) | via `parse` | `was` no longer exists; reads `sev` and `state` | Task 5 (S2) |
| `gen-goals-page`, `check-features`, `check-page-types`, `regen-pages`, `brief-compose`, `check-publishability`, `check-shipping-sets`, `check-reference-namespace`, `check-review-recorded`, `check-goal-status`, `ci-capacity` | via `parse` (or a fixture row passed to it) | inherit; their fixtures gain a facet word | Task 5 (S2) |
| `batch-ci` | merges backlog row LINES as text | INFERRED agnostic; Task 5 Step 1's red run confirms or refutes | Task 5 (S2) |
| CI declarations: `docs/marketplace/components.json`, `docs/marketplace/shipping-sets.json`, `check-explain-wave1.TARGETS` (`closure-generator`, `closure-runner`), `check-fixture-variation`'s per-script key sets and its population pin | the files and parameters this plan adds, imports or deletes | updated in the task that adds, imports or deletes them | Tasks 1, 4, 5, 7 |
| prose: `docs/backlog.md:16-17`, `docs/dev-process.md:157`, `docs/process-checklists.md:1187`, `.agents/skills/needs-you/SKILL.md:60-64` | the `✅ (was 🔴)` convention, and the `NEEDS-OWNER answered` instruction | rewritten (Task 5 Step 8's list) | Task 5 (S2) |

---

## Decisions

1. **The vocabulary is defined ONCE**, in `scripts/backlog_status.py`: `STATUSES = ("open", "parked", "needs-you",
   "done")`, `CLOSED = frozenset({"done"})`, `NEEDS_YOU = "needs-you"`. Every other script reads them as
   attributes of the imported module AT CALL TIME (`_BS.STATUSES`, never `from backlog_status import STATUSES`),
   so a case can rebind them and see the reader follow (case 6.8). Places that would otherwise state it:
   - `gen-backlog-page.parse` — membership and its refusal message read `_BS.STATUSES`;
   - the page's filter and badge — iterate `_BS.STATUSES`;
   - `goal-tree.needs_owner` — compares with `_BS.NEEDS_YOU`, never the literal;
   - the migration and the ask writer — the same module;
   - `docs/backlog.md`'s preamble and `CONTEXT.md` — prose that NAMES the four; Task 7 case 7.3 reads each and
     compares the words found with `STATUSES`, so prose cannot drift from the tuple.
   Case 1.2 enforces it over non-test code. **Test fixtures are expected to hold an independent literal of the four
   words** (this repository's rule for a case over a set: loop an independent copy, never the code's own set), so
   1.2 skips self-test functions. **A fifth VALUE is refused** by the parser (case 6.2) and by an identity case
   (1.1) comparing `STATUSES` with an independent literal, so adding one is a visible two-place edit.
2. **The one-time word map** (the spec gives the rule and no map; see Open question 1). Case-insensitive, after
   `first_word`: `open` ← OPEN, FILED, PENDING, REOPENED; `done` ← CLOSED, DONE, FIXED, MERGED, RESOLVED, SHIPPED;
   `parked` ← PARKED, DEFERRED; `needs-you` ← nothing (every needs-you row is the owner's, spec §4). Every other
   first word, and no word, is UNMAPPED and goes to the owner. A Status cell whose first token is ALREADY exactly
   one of `STATUSES` is taken as that value with no reason (a row filed after the facet exists, or the 10 rows
   that already say `open`), unless its Item cell needs a decision (Decision 7).
3. **No default, anywhere; every listed row answered on its own line.** The ask SHOWS a proposed value per row
   (what the row reads as today) and never applies one. The migration refuses unless every row on the list the
   owner was shown has its own answer line, and refuses an answer line for a row not on that list. The list's
   identity is pinned in the ask itself, ROW BY ROW: each listed row's number and a pin of its row text
   (`row_pin`, Task 2), plus the commit it was computed at (informative). At migration time a listed row whose pin
   no longer matches (edited or closed since), and a row that is not listed but has a reason now (filed since),
   are both refused by name and go to a REVISED ask (`--owner-list --revise`, Task 2) listing only those rows; the
   revised ask's answers join the first ask's. There is no other way to answer an unlisted row: a row the owner
   wants to make needs-you that the list does not hold is named in the owner's reply, and a revised ask lists it,
   so every answered row passes the same reasons, the same `item` requirement and the same pin.
4. **`parse` returns the facet as `state` and the rest as `prose`**; the raw cell stays `status`. `prose` is the
   cell after its first token and the white space after it. `closed` stays as a derived key (`state in CLOSED`)
   because eleven scripts read it. `status_closed` is deleted, not kept as a fallback: a fallback is a second
   reader of state.
5. **The exact token.** The facet is the cell's first whitespace-delimited token, compared exactly (lowercase, no
   emphasis, no glyph, no trailing punctuation). `Open`, `**open**`, `open:` and `done.` are refused, each naming
   the row and the four values.
6. **Reader order: no reader ever reads data in a shape it was not written for, on any commit of any slice.**
   - S1 changes no reader and no data.
   - In S2, Task 4 first moves the two readers that have their OWN state rule onto `parse`'s `closed`
     (data-agnostic: correct before and after the migration, because `parse` changes underneath them).
   - Task 5 is ONE commit holding the real-file migration (the facet word prepended AND the Item ✅ removed, one
     whole-file rewrite of the shared ledger), `parse`'s new `state`/`prose`, and every reader of the Item tick or
     the Status prose switched, with every fixture given a facet word. In this commit a first token outside the
     four reads as `state = None` (`closed` false) and is NOT yet refused; nothing in the migrated real file has
     one.
   - Task 6, after the migration, turns `None` into the refusal.
   So the strict refusal is in the same slice as, and after, the real-file migration, and every self-test that
   reads the real backlog is green on every commit of S2. **The migration reads through `parse` as it stands
   BEFORE Task 5's parser change** — Task 5 Step 1 runs the migration first, then edits the readers, then commits
   once — so the parser it reads with is the one S1's owner list was computed with, and no archived or second
   reader exists. `--migrate` refuses when the rows `parse` returns already carry a `state` key (it is being run
   after the parser change; case 1.16). It is never run again after Task 5: rows filed later are new rows (below).
   - **A row filed after the migration.** After S2 merges, its filer writes its facet word, as every future row
     will, and the strict parser in that PR's CI refuses it until they do; a filer writes `open`, `parked` or
     `done`, never `needs-you` (every needs-you row is the owner's, spec §4). A row that reaches S2 from master
     BEFORE S2 merges (Task 6 Step 5's merge) has no word and is refused there; it goes to an ADDENDUM ask (Task 6
     Step 5), never a default and never a re-run of the migration.
7. **What replaces a removed Item ✅** (Open question 2; this is the plan's proposal): `✅ (was 🟡) **Title**`
   becomes `🟡 **Title**` — the severity the row had, with no owner reason. A leading ✅ with no single-glyph
   `(was …)` (10 rows measured) puts the row on the owner list under `item-tick-without-severity`, and its answer
   line names the replacement (`item 🟡`, or `item none` for no severity glyph). A ✅ that is not the cell's first
   character is prose and is left alone and not listed.
8. **The pinned counts** (spec §4: "row 2's test pins the per-value counts its code computed on its build
   commit"). A pin over the live file would redden unrelated PRs, so the pin is over the MIGRATION's output.
   `scripts/backlog-status-migration.json` records `read_commit` (the commit the migration read), `answers` (every
   owner-decided row with its value) and `counts` per value. **The pin is a ONE-TIME check of a one-time
   migration.** `count_check(text, record)` counts the facet words of a migrated text and compares them with
   `counts`; case 3.9 drives it over `migrate`'s output in a fixture, and Task 5 Step 4 runs it over the real
   migrated file in the migration's own commit, where CI sees it. Task 7 deletes `count_check` and case 3.9 with
   the classifier. **BOUND, stated:** after Task 7 nothing re-checks the counts; the record stays in the repository
   as history (what was read, what the owner answered, what was counted), and later edits to `docs/backlog.md`
   legitimately change the live counts, so a permanent pin over the live file would redden unrelated PRs and a
   permanent pin over a stored blob depends on that object surviving every clone (review round 2). The migration
   commit is where the property is checkable, and it is checked there.

## Global constraints

- **`docs/backlog.md` is not edited by slice S1.** S1's diff holds no line of it; Task 2 Step 5 checks with
  `git diff --stat origin/master -- docs/backlog.md` printing nothing.
- **The old cell is kept verbatim** after the prepended value (spec §4). The migration changes a Status cell only
  by inserting `<value> ` at its start, and an Item cell only by Decision 7. Case 3.4 asserts it byte for byte.
- **Never a bare number sign** in prose, a commit subject or a case name: `backlog #N`, `PR #N`.
- **A mutation is a two-file edit**: a task that edits a manifested script edits `scripts/mutations/<script>.json`
  and its pin in `scripts/mutations/expected_mutations.py`, then runs `python3 scripts/check-plan-code.py --anchors`.
- **Local mutation runs are `--only <script>`** and stay under the 10-minute local refusal; a manifest that does
  not fit goes to CI on a draft PR. No brief passes `--allow-long-local`. **Killing only some entries of a large
  manifest** (`check-plan-code.py` has no entry filter; `--help` offers `--only SCRIPT` and `--shard I/N`): `git
  worktree add <scratch>/mut471 HEAD`; in THAT worktree replace the manifest with only the new entries and set its
  pin in `expected_mutations.py` to their count; run `python3 scripts/check-plan-code.py --mutate <scratch>/mut471
  --only scripts/<script>.py` from the branch's own worktree; read that every entry is reported killed; then `git
  worktree remove --force <scratch>/mut471`. (Not run while folding; `--help` confirms `--mutate ROOT` reads
  `ROOT/scripts/mutations/` and `--only` takes the manifest's `file`.)
- **A new self-test is registered** in `scripts/check-selftest-counts.py` and gets a step in
  `.github/workflows/ci.yml`; `scripts/check-ratchet-contract.py` must pass (a caller, or a `NO-CALLER:` sentence).
- **`check-fixture-variation` follows every parameter change**: a new self-tested script is pinned in its
  population, a new PURE function's parameters each get a key set entry (varied by two cases, or exempted with a
  reason), and a deleted or renamed function's keys leave the same commit. Each task with such a change runs
  `python3 scripts/check-fixture-variation.py` in its verification step.
- **Each docstring's `--self-test  # N cases` moves in the step that adds the cases.**
- **The shared ledgers** (`docs/backlog.md` rows other than the migration itself, `expected_mutations.py`,
  `scripts/sweep-growth.jsonl`) are the coordinator's at landing.
- **No agent waits on CI.** A builder reports and stops; the coordinator polls.

## Slices

| Slice | Tasks | Branch | Mergeable alone because |
|---|---|---|---|
| S1 the list | 1, 2 | `status-s1-classify` | a new module nothing imports, registered in CI and the component map, and one new file under `docs/asks/`; `docs/backlog.md` and every reader are untouched |
| ⛔ OWNER GATE | — | — | the owner answers the ask (`## Answer`, one line per listed row). Nothing in S2 starts before it |
| S2 the migration | 3, 4, 5, 6 | `status-s2-migrate` | Task 3 is inert code; Task 4 moves two readers onto `parse` with the data unchanged; Task 5 migrates the data and switches every reader of what it changed in one commit; Task 6 then refuses anything else. Every commit green against the real file |
| S3 the falsifier and the clean-up | 7 | `status-s3-agree` | reads only what S2 produced: the cross-reader case lands, the one-time classifier and pre-facet reader are deleted, the row closes |

**Deviation from the brief, stated so it is not silent.** The brief put `check-backlog-closure`, the goal tree's
owner predicate and the group-claims reader in its third slice. Here every one of them moves into S2, because S2
changes what each reads (the Item ✅, the Status prose, the marker's meaning) and review round 1 measured what a
window between S2 and S3 would show: `check-group-claims` counting migrated `done` rows open, and the goal tree's
NEEDS YOU missing a row the owner answered `needs-you`. S3 keeps only the cross-reader falsifier and the deletion.

Tasks 1 then 2. In S2, Task 3 (backlog_status.py only) and Task 4 (check-group-claims, check-backlog-closure)
touch disjoint files and may run in parallel; Task 5 follows both, and Task 6 follows Task 5. Task 5's builders may
split by file (`gen-backlog-page`/`check-docs`/`gen-features-page` and the fixtures one builder; `goal-tree` the
other), but the work lands as ONE commit with the migration, reviewed as one.

**S2 must land in one sitting.** Between the migration's run and the merge, another PR that adds a backlog row
adds one without a facet word, which the parser refuses after Task 6. The migration is NOT re-run for it (review
round 2: a re-run would recompute reasons over cells it already rewrote). Task 6 Step 5 merges master and runs the
strict parser: each refused row goes to an addendum ask and is written by hand from its answer (Decision 6,
*a row filed after the migration*). The coordinator lands S2 through `batch-ci.py` with nothing else touching
`docs/backlog.md` in that batch, which keeps that list empty in the ordinary case.

## Review focus

Inputs the row implies and its FAILS IF does not name. Each has a case in the task that owns the code.

1. **A row added or changed between the ask and the migration.** A row filed since the ask takes its mapped value
   only if it has no reason; a row with a reason that the ask does not pin, and a pinned row whose text changed
   (edited, or closed) since, are refused by name and go to a revised ask (cases 3.3, 3.11) — never a silent
   default.
2. **A Status cell that already begins with a value** (10 rows today say `open`; all future rows will). Expected:
   the migration leaves it exactly as it is when the value equals its decided value, and refuses when it differs
   (cases 3.5, 3.6), so a cell can never become `open open …`.
3. **A near-miss token**: `Open`, `**done**`, `done.`, `needs you`, `needs-you:`, `closed`. Expected: each refused,
   the message naming the row and the four values (case 6.3). `closed` is the likeliest slip, since the page's
   filter says "closed".
4. **An answer line that names a row twice, a value outside the four, a row not on the list, or a listed row left
   unanswered.** Expected: a row answered twice refuses (naming both lines — the owner said two things); an
   unknown value refuses; a line for an unlisted row refuses (the owner's way to name another row is a revised
   ask); an unanswered listed row refuses, naming every such row (cases 3.2, 3.3).
5. **A Status cell holding a pipe inside code or a `(was …)` parenthetical holding a nested parenthesis.**
   Expected: the classifier reads the cell `pre_facet_rows` returns, never its own split, and the skip stops at
   the matching parenthesis (cases 1.6, 1.7).
6. **A row in the second table** (`Found during testing`, three columns). Expected: classified, migrated and
   refused by the same rule; counted in the same pin (cases 1.9, 6.6).
7. **A needs-you row with and without its old marker.** `needs-you NEEDS-OWNER-ACTION — run X`,
   `needs-you NEEDS-OWNER — pick A`, `needs-you — pick A`. Expected: kinds `action`, `decision`, `decision`; the
   displayed text never contains `NEEDS-OWNER` (case 5.10).

---

### Task 1: the vocabulary, the pre-facet reader and the one-time classifier (slice S1)

**Files:**
- Create: `scripts/backlog_status.py`, `scripts/mutations/backlog_status.json`
- Modify: `scripts/mutations/expected_mutations.py`, `scripts/check-selftest-counts.py`, `.github/workflows/ci.yml`,
  `scripts/check-fixture-variation.py` (population pin and key sets), `docs/marketplace/components.json` and
  `docs/marketplace/shipping-sets.json` (the new file and its manifest, beside `gen-backlog-page`'s entries)

**Interfaces:**
- Consumes: `gen-backlog-page.parse` as it stands before Task 5 (loaded by path, as `goal-tree._sibling` loads
  siblings), whose rows carry `num`, `section`, `status`, `sev`, `was`, `closed`; the caller raises if its
  `unread` list is non-empty.
- Produces:
  - `STATUSES: tuple[str, ...] = ("open", "parked", "needs-you", "done")`; `NEEDS_YOU = "needs-you"`;
    `CLOSED: frozenset[str] = frozenset({"done"})`;
  - `pre_facet_rows(root: Path, text: str) -> list[Row]` — ONE-TIME (deleted in Task 7). Calls the working
    tree's `parse`; RAISES if any row it returns has a `state` key (the parser has already been changed, so the
    unmigrated reading is gone) or `unread` is non-empty. The only reader the classifier and the migration use;
  - `WORD_MAP: dict[str, str]` — Decision 2's map, keys upper case. ONE-TIME;
  - `first_word(cell: str) -> str` — PURE, as an algorithm: from position 0, repeat: if the character is `(` and
    `(was` or `(filed` (case-insensitive, then a word boundary) starts there, skip to the MATCHING `)` by depth
    counting (an unclosed one returns `""`); else if it is a letter or digit, stop; else advance one character.
    Then `re.match(r"[A-Za-z][A-Za-z'-]*")` AT that position — anchored, so a cell whose first letter-or-digit is a
    digit has no word and returns `""` (12 rows measured; a `re.search` reading would find a later word instead);
  - `classify(cell: str) -> str | None` — the cell's first token if it is exactly in `STATUSES`, else
    `WORD_MAP.get(first_word(cell).upper())`;
  - `Row = dict` as `pre_facet_rows` returns it; `reasons(row: Row, needs_owner) -> list[str]` — PURE, the owner
    reasons that apply, in this fixed order, from the closed set `REASONS = ("unmapped", "contradicted-by-tick",
    "done-word-reads-open", "needs-you-candidate", "item-tick-without-severity")`:
    `unmapped` when `classify` is `None`; `contradicted-by-tick` when it maps to `open` or `parked` and (`"✅"` is
    in the Status cell or `sev == "done"`); `done-word-reads-open` when it maps to `done` and `closed` is false;
    `needs-you-candidate` when `needs_owner(row)` is true — the caller passes `goal-tree.needs_owner` (one rule,
    one place: the marker not followed by `answered`, on an open row); `item-tick-without-severity` when `sev ==
    "done"` and `was` is not exactly one of 🔴🟠🟡🟢. A row with an empty list is CLEAN.

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 1.1 | `the four values are these four, in this order` | `STATUSES` against the independent literal `("open", "parked", "needs-you", "done")`; `CLOSED` against `{"done"}`; `NEEDS_YOU in STATUSES` | equal; equal; true |
| 1.2 | `no other script states the four values` | AST walk of every `scripts/*.py` but this one, skipping the bodies of functions named in `check-fixture-variation.SUITE_NAMES` (and defs nested in them) and docstrings. Inputs: the real tree; a temp tree with one file per form — a tuple literal, a dict whose keys or values hold the four, a string holding all four as whole words (`"open parked needs-you done".split()`, `"open\|parked\|needs-you\|done"`), and four separate module-level string constants one per value; and a file holding the tuple only inside `_self_test` | none found; each form's file named; the `_self_test` file not named |
| 1.3 | `every mapped word maps to one of the four` | `set(WORD_MAP.values()) <= set(STATUSES)`; no key maps to `needs-you` | true; true |
| 1.4 | `the first word is read past glyphs and emphasis` | `🟡 **OPEN** — x`, `✅ CLOSED 2026-10-01`, `*filed* 11-02` | `OPEN`, `CLOSED`, `filed` |
| 1.5 | `a leading was or filed parenthetical is skipped` | `(was OPEN) DONE — x`, `🟢 (filed 11-02) **PARKED**` | `DONE`, `PARKED` |
| 1.6 | `the skip stops at the matching parenthesis` | `(was OPEN (see PR 12) then BUILT) FIXED`; `(was OPEN FIXED` (never closed) | `FIXED`; `""` |
| 1.7 | `a parenthetical that is not was or filed is not skipped` | `(partly) DONE` | `partly` |
| 1.8 | `a cell with no word has none` | `""`, `✅`, `— 2026`, `✅ 2026-12-10 (branch x)` | `""` each |
| 1.9 | `the map is read without regard to case, in both tables` | rows `Open`, `fixed`, `Deferred`, `BUILT`, `parked x` in the six-column table and one `pending` in the three-column table, through `pre_facet_rows` over a fixture text | `open`, `done`, `parked`, `None`, `parked`, `open` |
| 1.10 | `an unmapped first word is the owner's` | Status `BUILT 12-01`, open | `["unmapped"]` |
| 1.11 | `an open word beside a tick is the owner's` | Status `OPEN ✅ landed`; Status `OPEN`, Item `✅ (was 🟡) …`; Status `OPEN`, Item `🟡 …` | `["contradicted-by-tick"]` twice; `[]` |
| 1.12 | `a done word on a row that reads open is the owner's` | Status `🟢 fixed on branch, ⏳ not merged` (reads open) | `["done-word-reads-open"]` |
| 1.13 | `only an unanswered owner marker makes a candidate` | through the real `goal-tree.needs_owner`: an open row `OPEN — NEEDS-OWNER pick A`; an open row `OPEN — NEEDS-OWNER answered — the owner chose A`; the first text on a row that reads closed | `["needs-you-candidate"]`; `[]`; no such reason |
| 1.14 | `reasons stack in a fixed order` | Status `BUILT — NEEDS-OWNER pick`, open, Item `✅ **T**` | `["unmapped", "needs-you-candidate", "item-tick-without-severity"]` |
| 1.15 | `an item tick without one recorded severity is the owner's` | Items `✅ **T**`; `✅ (was 🟡, then 🔴) **T**`; `✅ (was 🟡) **T**`; `🟡 **T** ✅ later`, each with Status `DONE`, closed | `["item-tick-without-severity"]` twice; `[]`; `[]` |
| 1.16 | `the classifier refuses a parser that already reads the facet` | `pre_facet_rows` with a stub `parse` whose rows carry `state`; with one whose rows do not; with one that fills `unread` | `ValueError` naming `state`; rows returned; `ValueError` naming the unread line |

- [ ] **Step 1: Write the failing cases** 1.1–1.16 in a new `scripts/backlog_status.py` holding only the suite, a
  `case(name, got, want=True)` helper as in `check-group-claims.py`, a docstring line `--self-test  # 16 cases`
  (or the helper-call count written), and a `main` that runs it. Run `python3 scripts/backlog_status.py
  --self-test`. Expected: FAIL, each for a missing name.
- [ ] **Step 2: Implement** the names above. No case opens `docs/backlog.md`.
- [ ] **Step 3: Run** the suite. Expected: all pass. Register the script in `scripts/check-selftest-counts.py`, add
  a `ci.yml` step beside `check-group-claims`'s, pin it in `check-fixture-variation`'s population with its key
  sets, and add it and its manifest to `docs/marketplace/components.json` and `shipping-sets.json`. Run, each
  expected to pass: `python3 scripts/check-selftest-counts.py`, `python3 scripts/check-ratchet-contract.py`,
  `python3 scripts/check-fixture-variation.py`, `python3 scripts/check-shipping-sets.py --map
  docs/marketplace/components.json`, `python3 scripts/check-shipping-sets.py --closure
  docs/marketplace/shipping-sets.json`.
- [ ] **Step 4: Add 8 mutations** in `scripts/mutations/backlog_status.json`, each `expect` the exact case title:

| name | edit | expect |
|---|---|---|
| a fifth value is added | `"done")` → `"done", "blocked")` in `STATUSES` | `the four values are these four, in this order` |
| a word maps to needs-you | add `"WAIT": "needs-you"` to `WORD_MAP` | `every mapped word maps to one of the four` |
| the parenthetical skip is removed | the skip branch's condition → `False` | `a leading was or filed parenthetical is skipped` |
| the skip stops at the first closing parenthesis | the depth test `d == 0` → `True` | `the skip stops at the matching parenthesis` |
| the tick is not read from the Item cell | drop `or row["sev"] == "done"` | `an open word beside a tick is the owner's` |
| the answered test is bypassed | `reasons` tests `"NEEDS-OWNER" in row["status"]` instead of calling `needs_owner` | `only an unanswered owner marker makes a candidate` |
| an unmapped word defaults to open | `classify` returns `"open"` for a miss | `an unmapped first word is the owner's` |
| the case walk reads self-tests | drop the `SUITE_NAMES` skip in 1.2's walker | `no other script states the four values` |

  Checked by hand while folding: with the first-`)` mutant, 1.6's first input returns `then`, not `FIXED`. Pin
  `scripts/backlog_status.py` at **8** in `expected_mutations.py`; run `python3 scripts/check-plan-code.py
  --mutate . --only scripts/backlog_status.py`; run `python3 scripts/check-plan-code.py --anchors`.
- [ ] **Step 5: Commit:** `Backlog status facet: the four values in one place, and the one-time classifier (backlog #471)`.

**FAILS IF:** `python3 scripts/backlog_status.py --self-test` reports a red case, a mutation above survives, or any
Step 3 command fails.

---

### Task 2: the owner-decides list, written as an ask (slice S1)

**Files:**
- Modify: `scripts/backlog_status.py`, `scripts/mutations/backlog_status.json`, `scripts/mutations/expected_mutations.py`,
  `scripts/check-fixture-variation.py` (key sets)
- Create: `docs/asks/<date of the run>-backlog-status-facet.md` (by running the script, never by hand)

**Interfaces:**
- Consumes: Task 1's names; `goal-tree.needs_owner` (loaded by path, as `goal-tree._sibling` loads siblings);
  `scripts/check-ask-store.py`'s rules (a `# ` question, `**Decide:**` with at least two `- ` options and at most
  one `[recommended]`, an answer only after the exact line `## Answer`, at most 64 KiB, no bare number sign, an
  optional `decision: backlog #N` line); the format in `.agents/skills/needs-you/SKILL.md`.
- Produces:
  - `owner_list(rows: list[Row], needs_owner) -> list[dict]` — PURE. One dict per row with a non-empty `reasons`:
    `num`, `section`, `reasons` (the FULL list, every reason the row has, in `REASONS` order), `first_word`,
    `proposed` (SHOWN only: `"done"` if the row reads closed today, else `"open"`), `needs_item` (true iff
    `item-tick-without-severity` is ANY of its reasons, not only the first), `proposed_item` (when `needs_item`:
    the first severity glyph in `was`, or `none`), `pin` (`row_pin` of its line), `status_head` (the cell's first 80 characters, pipes and backticks neutralised). Sorted by first
    reason in `REASONS` order, then `num`;
  - `counts(rows, needs_owner) -> dict` — PURE: `rows`, `clean` per value, `owner` per first reason;
  - `row_lines(text) -> dict[tuple[str, int], str]` — PURE. Walks lines tracking `## ` sections; each line matching
    `^\|\s*(\d+)\s*\|` keyed by `(section, num)`. The one way `row_pin`, `decide` and `migrate` find a row's line;
  - `row_pin(line: str) -> str` — PURE: the first 12 hex digits of the SHA-256 of the line's bytes, trailing
    whitespace stripped. Any edit to the row — its Status, its Item, a closing ✅ — changes it;
  - `ask_text(rows, needs_owner, commit: str) -> str` — PURE. The ask: a question; the measured counts with
    `measured at <commit>`; the word map; `decision: backlog #471`; a `**Decide:**` block (`- answer every listed
    row on its own line [recommended]`, `- change the word map first and re-run the list`); the LIST IDENTITY as
    `list-commit: <commit>` (informative) and one exact line per listed row, `pin: backlog #N <row_pin>`, in list
    order; one table per FIRST reason with each row's proposal SHOWN, its full reason list, and `item required`
    on every row whose `needs_item` is true (whichever table it sits in); a sentence stating that no row is
    needs-you unless the owner answers it so, that today's rule found the candidates it found (zero at
    `adbac7b58`), and that to make any other row needs-you the owner names it in their reply and a revised ask
    lists it; and the answer grammar: after `## Answer`, exactly one line per listed row, `- backlog #N: <value>`,
    and for a row whose `needs_item` is true `- backlog #N: <value>; item <🔴|🟠|🟡|🟢|none>`;
  - `--owner-list [--revise ASK ...] [--write PATH]` — reads `docs/backlog.md` in the working tree through
    `pre_facet_rows` and `git rev-parse --short HEAD`, prints `counts` and, with `--write`, writes `ask_text` to
    PATH. With `--revise`, the list is only the rows `decide` would refuse against those asks (a pinned row whose
    pin changed, a row with a reason that no ask pins, or a row the owner's reply named, given as
    `--name backlog #N`), and the ask declares `revises: <each ask>`. Refuses if PATH exists (an ask only grows)
    or if the text would exceed 64 KiB, in which case it prints the size and stops.

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 2.1 | `a clean row is not on the list` | rows `OPEN`, `DONE ✅`, `PARKED`, `open x` | `owner_list` empty; `counts` clean `open` 2, `done` 1, `parked` 1 |
| 2.2 | `each reason puts its row on the list` | one row per reason (1.10–1.13's and 1.15's rows), with a stub `needs_owner` true for the candidate row only | five entries, one per reason; proposals shown `open`, `done`, `open`, `open`, `done`; `proposed_item` set only on the item row |
| 2.3 | `the list is grouped by first reason then row number` | six rows out of order across two reasons | the order named |
| 2.4 | `the counts add up to the rows read` | 2.2's rows plus 2.1's | `sum(clean) + sum(owner) == rows` |
| 2.5 | `the ask is one the ask store accepts` | `ask_text` of 2.2's rows written to a temp store, read by `check-ask-store`'s reader | accepted; it declares `backlog #471`; it holds no `## Answer` |
| 2.6 | `the ask pins each listed row's text` | `ask_text(rows, stub, "abc1234")` at two row sets | holds `list-commit: abc1234` and one `pin:` line per listed row, in order, each equal to `row_pin` of that row's line; every count in the text equals `counts(rows)` |
| 2.7 | `a status holding a pipe or a backtick cannot break the ask's table` | a row whose `status_head` holds both | each table line has the header's cell count |
| 2.8 | `the ask offers no blanket answer` | `ask_text` of 2.2's rows | holds no line matching `all proposed` (any case) and its grammar names one line per row |
| 2.9 | `an existing ask is never overwritten` | `--write` to a path that exists | refused, the file's bytes unchanged |
| 2.10 | `producing the list does not write the backlog` | run `--owner-list --write` in a temp repo; hash `docs/backlog.md` before and after | equal |
| 2.11 | `an item answer is asked for whichever reason the item tick stacks under` | a row with reasons `contradicted` and `item-tick-without-severity` (first reason `contradicted`), and a row with the item reason alone | both entries `needs_item` true; the ask's line for each says `item required` and its grammar line shows the `; item` form |
| 2.12 | `a revised ask lists only the rows that changed or were named` | a first ask over rows 2, 3; then row 3's text edited, a row 4 filed with a reason, and `--name backlog #5` for a clean row 5 | the revised ask pins 3, 4 and 5 only, declares `revises:` the first, and pins 3 at its NEW text |

- [ ] **Step 1: Write the failing cases** 2.1–2.12; move the docstring's case count. Run the suite. Expected: FAIL
  for the missing names.
- [ ] **Step 2: Implement.** **Step 3: Run** the suite, `python3 scripts/check-selftest-counts.py` and `python3
  scripts/check-fixture-variation.py`. Expected: PASS.
- [ ] **Step 4: Add 7 mutations**, each `expect` the exact case title: the item reason does not set `proposed_item`
  (`each reason puts its row on the list`); the sort drops the reason key (`the list is grouped by first reason
  then row number`); the `pin:` lines omit the last row (`the ask pins each listed row's text`); the pipe is not
  neutralised (`a status holding a pipe or a backtick cannot break the ask's table`); the exists check is removed
  (`an existing ask is never overwritten`); `needs_item` reads only the FIRST reason (`an item answer is asked for
  whichever reason the item tick stacks under`); `--revise` lists every row with a reason, not only the changed ones
  (`a revised ask lists only the rows that changed or were named`). Pin `scripts/backlog_status.py` at **15** (8 + 7);
  sweep `--only scripts/backlog_status.py`; `--anchors`.
- [ ] **Step 5: Produce the ask.** Run `python3 scripts/backlog_status.py --owner-list --write
  docs/asks/$(date +%F)-backlog-status-facet.md`. Then: commit, and run `python3 scripts/check-ask-store.py --base
  origin/master` (it reads the COMMITTED tree; its message must begin `ok — `); `git diff --stat origin/master --
  docs/backlog.md` prints nothing; the printed counts are copied into the commit message with their commit.
  **The counts in this plan's table are NOT reused**: if the run's counts differ from them, that is expected (the
  backlog moved) and the run's are the ones recorded.
- [ ] **Step 6: Commit:** `Backlog status facet: the owner-decides list, as an ask (backlog #471)`. The coordinator
  then notifies the owner; S2 does not start.

**FAILS IF:** a listed case is red; or `docs/backlog.md` differs from `origin/master`'s on the S1 branch; or the
ask's stated counts or `pin:` lines differ from what `owner_list` gives over the committed tree.

---

### Task 3: the migration, as pure functions over the pre-facet reader (slice S2, after the owner's answer)

**Files:**
- Modify: `scripts/backlog_status.py`, `scripts/mutations/backlog_status.json`, `scripts/mutations/expected_mutations.py`,
  `scripts/check-fixture-variation.py` (key sets)
- Created later by Task 5 Step 3 running the script: `scripts/backlog-status-migration.json`

**Interfaces:**
- Consumes: Task 1 and Task 2's names; each ask file (the first and any revisions), its `pin:` lines and its
  `## Answer`.
- Produces:
  - `read_answers(ask_text: str) -> Answers` — PURE. Reads only lines AFTER the exact line `## Answer`. Returns
    `values: {row: value}`, `items: {row: glyph-or-"none"}`, `pins: {row: pin}` (from the `pin:` lines, which sit
    above `## Answer`; the one exception to "only after the heading", and they are read only from the exact
    `pin: backlog #N <12 hex>` form). Several asks are merged by `merge_answers(list)`: a row in a later ask
    (a revision) replaces that row's pin and answer from an earlier one; a row answered in two asks neither of
    which revises the other RAISES.
    RAISES `ValueError`, naming the line, on: a value outside `STATUSES`; a row answered twice (both lines named);
    an `item …` part that is not one of 🔴🟠🟡🟢/`none`; a line in no recognised form after `## Answer`;
  - `decide(rows, lines, answers, listed: list[dict]) -> dict[int, Decision]` — PURE. `listed` is `owner_list`
    over the CURRENT rows, `lines` is `row_lines` of the current text. Collecting every problem before raising
    once: a pinned row whose `row_pin(lines[row])` differs from its pin is refused as `changed since the ask`
    (edited, or closed, or gone — each named); a row in `listed` that no ask pins is refused as `not on the list`
    (filed or given a reason since); a pinned row with no answer line is undecided; an answer line for a row with
    no pin is refused; an `item` part on a row whose `needs_item` is false, or a missing one on a row whose
    `needs_item` is true (over its FULL reason list), is refused; every other row takes `classify`. RAISES
    `ValueError` naming every problem (never the first only), each refused row with the words `revise the ask`.
    A `Decision` is `(value, item)`;
  - `migrate_line(line: str, decision) -> str` — PURE. Rewrites one table row line: the Status cell gains
    `<value> ` at its start unless its first token already equals `value` (a first token that is a DIFFERENT
    member of `STATUSES` raises); the Item cell follows Decision 7 (`✅ (was <g>) ` → `<g> `; a decided `item`
    replaces the leading `✅` and any `(was …)` after it with `<glyph> ` or nothing). Every other byte is kept;
    cells are located with `gen-backlog-page.CELL_SPLIT` (a constant, not the parser);
  - `migrate(text: str, decided) -> str` — PURE. Walks lines tracking `## ` sections; a line matching
    `^\|\s*(\d+)\s*\|` whose `(section, num)` is in `decided` goes through `migrate_line`; every other line is
    untouched. It RAISES if the number of rewritten lines differs from `len(decided)` (completeness against the
    reader, not against itself);
  - `record(...)` and `--migrate --ask PATH [--ask PATH ...] [--write]` — reads the working tree through
    `pre_facet_rows` (so it refuses once the parser reads the facet, case 1.16), refuses on any `ValueError`,
    prints the per-value counts, and with `--write` rewrites `docs/backlog.md` and writes
    `scripts/backlog-status-migration.json` (`read_commit`, `answers`, `counts`, per Decision 8);
  - `count_check(text, record) -> list[str]` — ONE-TIME (Decision 8). Counts the first token of every Status cell
    of `text` (located by `row_lines` and `CELL_SPLIT`, not by a parser), returns one sentence per value whose
    count differs from `record["counts"]`, and `CANNOT RUN: <why>` when a row's first token is not in `STATUSES`
    or no row is found (never `[]`).

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 3.1 | `only lines after the answer heading are answers` | an ask whose body holds `- backlog #5: done` above `## Answer` and `- backlog #6: parked` below | `values == {6: "parked"}` |
| 3.2 | `a repeated answer, an unknown value, or a stray line refuses` | `#7` answered `open` then `done`; `- backlog #8: closed`; `- backlog #9: done; item 🟣`; `yes all` | `ValueError` naming both lines; naming the line; naming the line; naming the line |
| 3.3 | `every pinned row needs its own answer, and only pinned rows take answers` | pins `[2, 3]`: answers for neither; for `2` only; for `2`, `3` and `4` (unpinned); and both answered with a row `5` filed after the ask whose word is unmapped | `ValueError` naming `2` and `3`; naming `3`; naming `4`; naming `5` with `revise the ask`; nothing written in any refusal |
| 3.4 | `the old cell is kept verbatim after the value` | `🟡 **OPEN** — a \| b in code` decided `open` | the new cell is `open ` + the old cell, byte for byte; every other cell identical |
| 3.5 | `a cell already starting with a different value refuses` | cell `open — x` decided `done` | `ValueError` naming the row |
| 3.6 | `migrating twice changes nothing the second time` | `migrate(migrate(text, d), d)` at two texts | equals `migrate(text, d)` |
| 3.7 | `the item tick becomes the severity it replaced` | `✅ (was 🟡) **T**`; `🟡 **T** — fixed ✅ 12-01`; `✅ **T**` decided `item 🟢`; `✅ (was 🟡, then 🔴) **T**` decided `item none`; `✅ **T**` with no item decision | `🟡 **T**`; unchanged; `🟢 **T**`; `**T**`; `ValueError` |
| 3.8 | `a clean row takes the map's value and a listed row takes its answer` | rows `FIXED` (clean), `BUILT` listed and answered `done`, `OPEN ✅` listed and answered `open` | `done`, `done`, `open` |
| 3.9 | `the recorded counts are the facet words of the file the migration wrote` | `migrate` a fixture, then `count_check(out, record)` with: the record as written; one count changed; the output with one Status cell's word replaced by `blocked` | `[]`; the value and both counts named; `CANNOT RUN` naming the row |
| 3.10 | `the open set changes only for rows the owner decided` | before (`pre_facet_rows`' `closed`) and after (`state in CLOSED`) sets of not-closed rows over a fixture with clean and owner rows | the symmetric difference is a subset of the owner-decided rows |
| 3.11 | `a pinned row changed since the ask is refused, naming it` | pins over rows 2, 3, 4, all answered; then row 2's Status edited, row 3 closed by a ✅ appended to its Item, row 4 deleted | `ValueError` naming `2`, `3` and `4` each as `changed since the ask`; and with a revised ask pinning 2, 3 at their new text and answering them, decided |
| 3.12 | `an item answer is required wherever a row's reasons include the item reason` | 2.11's stacked row answered without `; item`; then with it; the item-alone row answered with it | `ValueError` naming the stacked row; decided; decided |

- [ ] **Step 1: Write the failing cases** 3.1–3.12; move the case count. Run. Expected: FAIL for missing names.
- [ ] **Step 2: Implement.** **Step 3: Run** the suite, `check-selftest-counts.py` and `check-fixture-variation.py`.
  Expected: PASS.
- [ ] **Step 4: Add 8 mutations**, each `expect` the exact case title: answers read from the whole file (3.1's);
  a repeated answer keeps the last (3.2's); an unlisted ordinary line is applied (3.3's); the old cell is
  re-normalised instead of kept (3.4's); the already-migrated check removed (3.6's); `count_check` returns `[]` when
  a token is outside `STATUSES` (3.9's); the pin comparison removed (3.11's); the item requirement reads only the
  first reason (3.12's). Pin at **23** (15 + 8); sweep
  `--only`; `--anchors`.
- [ ] **Step 5: Commit:** `Backlog status facet: the migration refuses an unanswered row and keeps each cell verbatim (backlog #471)`.

**FAILS IF:** a listed case is red; a mutation survives; or `--migrate` exits 0 while any listed row lacks its own
answer line, or while a pinned row's text differs from its pin.

---

### Task 4: the two readers with their own state rule read `parse` (slice S2, before the migration)

**Files:**
- Modify: `scripts/check-group-claims.py`, `scripts/check-backlog-closure.py`, their manifests and pins,
  `scripts/check-fixture-variation.py` (their key sets: `load_rows.text`, `row_markers.text`)

**Interfaces:**
- Consumes: `gen-backlog-page.parse` (loaded by path, as `goal-tree._sibling` does), its `num`, `closed`.
- Produces: `check-group-claims.load_rows(text) -> (all numbers, open numbers)`, open iff not `closed`;
  `check-backlog-closure.row_markers(text) -> dict[str, bool]` (row → closed); `ROW` and `CLOSED_MARKER` deleted
  from `check-backlog-closure`. Both are correct before and after the migration, because `closed`'s meaning
  changes inside `parse` (Task 5), not here.

| # | Case title (exact) | Script | Trigger → expected |
|---|---|---|---|
| 4.1 | `a row closed by its item tick alone is closed` | check-group-claims | Item `✅ (was 🟡) **T**`, Status `FIXED` with no ✅ → not open (today's rule reads it open: backlog #110's shape) |
| 4.2 | `group claims read rows through the one parser` | check-group-claims | a row whose Item cell holds a pipe inside code, and a three-column row → each read, at two group sizes |
| 4.3 | `closure is read from the one parser` | check-backlog-closure | a row closed by ✅ in its Status cell with a bare-severity Item (backlog #14's shape) → closed; a merged subject closing it → not warned |
| 4.4 | `closure reads rows the old regex missed` | check-backlog-closure | a row with a pipe inside code in its Item cell → read |

- [ ] **Step 1: Write the failing cases**; move each count. Run. Expected: FAIL.
- [ ] **Step 2: Implement.** **Step 3: Run** both suites, and on the real file `python3 scripts/check-group-claims.py`
  and `python3 scripts/check-backlog-closure.py`; `check-selftest-counts.py`; `check-fixture-variation.py`.
  Expected: PASS. Measured at `adbac7b58`, the switch changes the group-claims reading of 8 rows (listed under *What
  was measured*) and the closure reading of 5; if the real-file group-claims check now reports a claim, that is a
  claim the old rule hid, and it is fixed in its group's prose in this task, named in the commit.
- [ ] **Step 4: Mutations**, each `expect` the exact case title: `load_rows` re-reads ✅ in the Status cell
  (4.1's); `row_markers` reads the Item cell's first character (4.3's). Remove entries anchored in deleted code,
  counting them; re-pin each script by count; sweep `--only`; `--anchors`.
- [ ] **Step 5: Commit:** `Backlog status facet: group claims and closure read the one row parser (backlog #471)`.

**FAILS IF:** a listed case is red; or either real-file run fails.

---

### Task 5: migrate the file and switch every reader of what it changed, in ONE commit (slice S2)

**Files:**
- Modify: `docs/backlog.md` (by the script); `scripts/gen-backlog-page.py`, `scripts/check-docs.py`,
  `scripts/gen-features-page.py`, `scripts/goal-tree.py`, their manifests and pins; the self-test FIXTURES of every
  script Step 1's red run names; `scripts/check-fixture-variation.py` (remove `contradiction_errors.rows`,
  `backlog_marker_errors.*` as renamed, `needs_owner.row` as changed, `row_fates.text` as changed);
  `scripts/check-explain-wave1.py` (`TARGETS`: the `closure-generator` and `closure-runner` expects gain
  `backlog-status`, their component counts move by one, with a ⟳ line saying why); the prose Step 8 lists.
- Create: `scripts/backlog-status-migration.json` (by the script).

**Interfaces:**
- Consumes: Task 3's `--migrate`; `backlog_status` as `_BS`.
- Produces:
  - `parse` rows gain `state` (the first token if in `_BS.STATUSES`, else `None` — `None` lives only until Task 6)
    and `prose`; `closed` is `state in _BS.CLOSED`; `status_closed`, `OPEN_MARKS` and the `was` key no longer
    exist; `SEVERITY` has no `✅`; `contradiction_errors` deleted;
  - `card`'s `data-state` is `state`, its badge shows it, its text shows `prose`; `build` counts from `state`;
  - the page's state filter is a named function in the emitted script, `stateShown(filter, state)`, and the
    Python side holds the same rule as `state_shown(filter: str, state: str) -> bool` from which the emitted JS
    table is generated (one rule, emitted); case 5.2 EXECUTES the emitted function with `node` (CI's unit job has
    Node 22), and a missing `node` makes the case print `CANNOT RUN` and fail — never a pass;
  - `check-docs.backlog_marker_errors` reports an Item cell that LEADS with ✅;
  - `goal-tree.needs_owner(row) = row["state"] == _BS.NEEDS_YOU`; the `NEEDS_OWNER` constant is kept ONLY as the
    marker text `needs_from_backlog` reads for the kind; `needs_from_backlog`: let `p = row["prose"]` and `i =
    p.rfind("NEEDS-OWNER")`; if `i >= 0`, kind is `action` when `p[i + len("NEEDS-OWNER"):]` starts with
    `ACTION_SUFFIX`, else `decision`, and the text is what follows the marker (and the suffix) with ` —-` stripped;
    if `i < 0`, kind is `decision` and the text is `p` with ` —-` stripped. `settled_in_prose` reads the same tail
    (the whole `prose` when there is no marker — today's `rfind` of `-1` would read only the last character);
  - `goal-tree.row_fates` reads `fate_text(row["prose"])`, so a marker that led the cell before the facet word
    still leads it.

| # | Case title (exact) | Script | Trigger → expected |
|---|---|---|---|
| 5.1 | `a card's state is the row's status word` | gen-backlog-page | four rows, one per value → each card's `data-state` equals it, its text is the prose |
| 5.2 | `the open filter shows open, parked and needs-you` | gen-backlog-page | `state_shown` over the four values × `open`/`closed`/`all` → `open` true for three, `closed` for one, `all` for four; and the emitted page's `<script>` text, run by `node -e` with a driver calling `stateShown` over the same 12 pairs, prints the same 12 answers; with `node` absent from `PATH`, `CANNOT RUN` and a failure |
| 5.3 | `the counts on the page are counted from the status word` | gen-backlog-page | 2 open, 1 parked, 1 needs-you, 3 done → the built page's counts say so, at a second input with different numbers too |
| 5.4 | `the item cell no longer carries a state` | gen-backlog-page | Item `🟡 **T**` with status `done` → card drawn closed, severity still `med` |
| 5.5 | `a tick leading an item cell is refused` | check-docs | Item `✅ (was 🟡) **T**`; Item `🟡 **T** ✅ later` → error naming the row; none |
| 5.6 | `a feature's open gaps are the rows that are not done` | gen-features-page | rows `open`, `parked`, `needs-you`, `done` under one feature → three counted open |
| 5.7 | `a row whose status is needs-you waits on the owner` | goal-tree | `needs-you — pick A or B` → listed, its text `pick A or B` |
| 5.8 | `an open row that only mentions the owner marker does not wait` | goal-tree | `open — NEEDS-OWNER pick A` and `open NEEDS-OWNER answered` → neither listed |
| 5.9 | `a done or parked row never waits on the owner` | goal-tree | `done NEEDS-OWNER pick`, `parked NEEDS-OWNER pick` → neither listed |
| 5.10 | `a needs-you row's kind and text come from its marker when it has one` | goal-tree | `needs-you NEEDS-OWNER-ACTION — run X`; `needs-you NEEDS-OWNER — pick A`; `needs-you — pick A` → `action` `run X`; `decision` `pick A`; `decision` `pick A`; no item's text contains `NEEDS-OWNER` |
| 5.11 | `needs-you rows are listed at two inputs` | goal-tree | a backlog with one such row, and with three → one, three, in row order |
| 5.12 | `a fate marker is read after the status word` | goal-tree | `done **SUPERSEDED by backlog #9**`; `done ✅ **WITHDRAWN**`; `done — once **SUPERSEDED** was proposed` (not leading, no ✅) → superseded → backlog #9; withdrawn; None |
| 5.13 | `settled prose is read from the whole prose when there is no marker` | goal-tree | `settled_in_prose("pick A — DECIDED 12-01")` → a flag; `settled_in_prose("pick A")` → None |

- [ ] **Step 0: Migrate the real file FIRST, before any reader changes** (Decision 6: the migration reads through
  `parse` as S1 knew it). `git merge origin/master` first. Run `python3 scripts/backlog_status.py --migrate --ask
  docs/asks/<the ask> [--ask <each revision>] --write`. If it refuses (a row changed or filed since the ask, an
  unanswered row), STOP: run `--owner-list --revise <the asks> --write docs/asks/<date>-backlog-status-facet-r<N>.md`,
  commit it, and the coordinator notifies the owner — never an edit to make it pass. On success leave the result
  UNCOMMITTED (Step 7 makes ONE commit), and record the printed per-value counts for the commit message.
- [ ] **Step 1: Write the failing cases** 5.1–5.13 in their scripts; delete the `status_closed` cases, the
  `contradiction_errors` cases and the marker-rule cases of `goal-tree` (`an open row marked NEEDS-OWNER waits on
  the owner` and its siblings), each with its mutations; move each docstring count. Run each suite. Expected:
  FAIL. Then implement `state`/`prose` in `parse` and run the self-test of EVERY script in
  `scripts/check-selftest-counts.py`'s list; write down each suite that goes red. That list is the measurement the
  *INFERRED* line above could not give; put it in the commit message.
- [ ] **Step 2: Implement** the reader changes above, and repair each red fixture by giving its rows a facet word
  that says what the fixture meant (a row the case treats as closed gets `done`). A case asserting the OLD reading
  of state (a ✅ in the prose closes a row) is deleted with its mutation in this step, never left red. Real-file
  cases are NOT edited to pass: they are green because Step 0 migrated the file.
- [ ] **Step 3: The one-time count check.** A one-off `python3 -c` calls `backlog_status.count_check` over the
  migrated `docs/backlog.md` and `scripts/backlog-status-migration.json`; it prints nothing. Its output goes in
  the commit message (Decision 8: this commit is where the pin is checked).
- [ ] **Step 4: Verify on the real file**, each a command with its expected output: `python3
  scripts/gen-backlog-page.py` exits 0; a one-off `python3 -c` over `parse` prints no row whose `state` is `None`;
  `python3 scripts/backlog_status.py --self-test` passes;
  `git diff --stat` shows only `docs/backlog.md`, the record and this task's files; a one-off check prints the
  set of rows whose open/closed reading changed against `origin/master` and it is a subset of the record's
  `answers` rows (case 3.10's property, on the real file); `python3 scripts/goal-tree.py --snapshot --print`'s
  NEEDS YOU section lists exactly the rows whose status is `needs-you` (cross-check by eye with `grep -c "| needs-you "
  docs/backlog.md`; the grep is not the gate).
- [ ] **Step 5: Run every registered self-test**, `python3 scripts/check-docs.py`, `python3 scripts/check-test-counts.py`,
  `python3 scripts/check-fixture-variation.py`, `python3 scripts/check-shipping-sets.py --map
  docs/marketplace/components.json`, `python3 scripts/check-shipping-sets.py --closure
  docs/marketplace/shipping-sets.json`, `python3 scripts/check-explain-wave1.py --run --require
  closure-generator,closure-runner`. Expected: PASS.
- [ ] **Step 6: Mutations**, each `expect` the exact case title: gen-backlog-page — `data-state` written from
  `closed` (5.1's), `state_shown` treats `parked` as closed (5.2's), counts read `sev` (5.3's); check-docs — the
  leading test becomes a contains test (5.5's); gen-features-page — `needs-you` counted closed (5.6's); goal-tree —
  `needs_owner` falls back to the marker (5.8's), `needs_owner` returns `row["state"] != "open"` (5.9's: a `parked`
  row then waits), the kind ignores the marker (5.10's), `needs_from_backlog` returns the first match only (5.11's),
  `row_fates` reads `status` instead of `prose` (5.12's). Remove every entry anchored in deleted code, counting
  them (at `0e5ca1eb0` nine lines of `scripts/mutations/goal-tree.json` mention `needs_owner` or `NEEDS-OWNER`;
  re-count entries at the build commit). Re-pin each script by count. The `gen-backlog-page` manifest's full sweep
  does not fit locally (measured 12-12: 67.8 minutes): kill the new entries by the worktree procedure under
  *Global constraints* and leave the full sweep to CI. `--anchors`.
- [ ] **Step 7: Commit nothing until Steps 1–6 are green; then ONE commit.**
- [ ] **Step 8: Rewrite the prose, in the same commit.** The convention grep, broadened (run at `adbac7b58`):
  `grep -rnE "✅" docs/backlog.md docs/process-checklists.md docs/dev-process.md docs/portable-practices.md
  CONTEXT.md AGENTS.md .claude/skills .agents/skills .claude/commands | grep -iE "backlog|clos|\(was"`, then
  `grep -rniE "NEEDS-OWNER answered|row closed" .agents/skills`. Its instruction hits at `adbac7b58`, each to be
  rewritten: `docs/backlog.md:16-17` (the preamble: "On close, replace the marker with ✅ … `✅ (was 🔴)`" →
  the rule once, naming the four values and `scripts/backlog_status.py`); `docs/dev-process.md:157` (the
  `check-backlog-closure` row: "lacks `✅`" → "whose status is not `done`"); `docs/process-checklists.md:1187` (the
  same row's long form); `.agents/skills/needs-you/SKILL.md:60-64` (an answered ask's row gets `NEEDS-OWNER
  answered` or is closed → its status word changes from `needs-you` to the answer's state). Hits that only
  DESCRIBE a ✅ elsewhere (`CONTEXT.md:129` merged PRs, `.claude/commands/goal-tree.md:47` the goal tree's own
  glyphs, `docs/portable-practices.md:667`, `.agents/skills/shared/explainer-delivery.md:67`,
  `docs/process-checklists.md:336`, `:854`) are not instructions and stay. `check-backlog-closure`'s warning text
  says `done`, not ✅. Excluded: frozen `docs/dashboard-entries.md` and review records.

**FAILS IF:** `gen-backlog-page.py` refuses the real file or a real row reads `state is None`; or a row's
open/closed reading changed that the owner did not decide; or an Item cell in `docs/backlog.md` leads with ✅; or
the goal tree lists a row whose status is not `needs-you`, or omits one that is; or a listed case is red.

---

### Task 6: the parser refuses anything else (slice S2, after the migration)

**Files:**
- Modify: `scripts/gen-backlog-page.py`, `scripts/mutations/gen-backlog-page.json`,
  `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Produces: `ShapeError` for a row whose Status cell's first token is not in `_BS.STATUSES`, the message naming
  `backlog #N`, the token found (or `nothing`) and the four values read from `_BS.STATUSES` at call time; `state`
  is never `None`.

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 6.1 | `each of the four values is read as the row's state` | four rows, one per value, prose after each | `state` equals each; `closed` true only for `done` |
| 6.2 | `a status word outside the four is refused, naming the row` | `blocked — waiting`, at two rows | `ShapeError` naming each row, the word and the four values |
| 6.3 | `a near miss is refused, not repaired` | `Open`, `**done**`, `done.`, `needs you`, `needs-you:`, `closed` | each refused |
| 6.4 | `a missing status word is refused` | an empty cell; a cell holding only `✅` | each refused, the message saying `nothing` or the token |
| 6.5 | `the prose after the value does not change the state` | `open ✅ merged in PR 12`; `done — ⏳ still open upstream` | `open`; `done` |
| 6.6 | `the three-column table is held to the same rule` | a `Found during testing` row with `parked x`; one with `PARKED x` | `parked`; refused |
| 6.7 | `parked and needs-you are not closed` | one row each | `closed` false twice |
| 6.8 | `the refusal follows the one vocabulary` | rebind `_BS.STATUSES` (restored in `finally`) to `("open", "parked", "needs-you", "done", "zz-test")`; parse a row `zz-test x` and a row `blocked x` | the first row parses with `state == "zz-test"`; the second's message holds `zz-test` |
| 6.9 | `a fifth facet is refused three ways` | a seventh header column; an unknown `⟦x:…⟧` field; a fifth status value | `ShapeError` each (the first two are today's refusals, pinned beside the new one) |

- [ ] **Step 1: Write the failing cases** 6.1–6.9; move the docstring count. Run. Expected: FAIL.
- [ ] **Step 2: Implement.** **Step 3: Run** every registered self-test; `python3 scripts/gen-backlog-page.py` on
  the real file exits 0 (it was migrated in Task 5). Expected: PASS.
- [ ] **Step 4: Mutations** in `scripts/mutations/gen-backlog-page.json`, each `expect` the exact case title: the
  membership test accepts any word (6.2's); the token is lower-cased before the test (6.3's); an empty token
  defaults to `open` (6.4's); `closed` also true for `parked` (6.7's); the message and membership use a literal
  tuple instead of `_BS.STATUSES` (6.8's: the rebind then has no effect and both assertions fail). Re-pin by
  count; kill the new entries by the worktree procedure; `--anchors`.
- [ ] **Step 5: Immediately before the push**, `git merge origin/master`, then `python3 scripts/gen-backlog-page.py`
  (the strict parser) and Task 5 Step 4. The migration is NOT re-run (review round 2). Each row the parser refuses
  came from master without a facet word: the coordinator writes an ADDENDUM ask (`docs/asks/<date>-backlog-status-
  facet-addendum.md`, by hand through `/needs-you`) listing each refused row with its Status head and a proposed
  word, notifies the owner, and on the answer writes each cell's word by hand (`<value> ` prepended, every other
  byte kept), in a commit naming the addendum. A row the owner answers `needs-you` is no different from any other.
  Then this step runs again from the merge.
- [ ] **Step 6: Commit:** `Backlog status facet: the parser reads one of four words and refuses anything else (backlog #471)`.

**FAILS IF:** `parse` returns a row whose `state` is not in `STATUSES`; or any registered self-test is red.

---

### Task 7: no page shows a different state; the one-time code is deleted; the row closes (slice S3)

**Files:**
- Modify: `scripts/backlog_status.py` (delete `WORD_MAP`, `first_word`, `classify`, `reasons`, `owner_list`,
  `counts`, `ask_text`, `--owner-list`, `read_answers`, `decide`, `migrate_line`, `migrate`, `--migrate`,
  `pre_facet_rows`, `row_lines`, `row_pin`, `merge_answers`, `count_check` and `record`; keep the vocabulary and
  `scripts/backlog-status-migration.json` as history), its manifest and pin; `scripts/check-fixture-variation.py` (the deleted functions' keys); `CONTEXT.md`;
  `docs/backlog.md` (backlog #471's own row to `done`); `docs/roadmap-to-launch.md` if it names the row.

**Interfaces:**
- Consumes: every reader in the inventory table above.
- Produces: `backlog_status.readers_agree(text: str) -> list[str]`. It first parses `text` with `parse`, passing
  `unread`; a raised `ShapeError` or a non-empty `unread` returns `["CANNOT RUN: <why>"]` — never `[]`. Then, for
  each reader, its PROJECTION of `state` and its UNIVERSE (the rows it must account for), and one sentence per row
  where the reader's answer differs or the row is missing from a reader that must return it:

| Reader | Projection asserted | Universe — a row absent from it is reported |
|---|---|---|
| `gen-backlog-page` cards (`data-state` per card in the built page) | four-state: equals `state` | every row |
| `check-backlog-closure.row_markers` | binary: closed iff `state == "done"` | every row (its keys) |
| `check-group-claims.load_rows` | binary: open iff `state != "done"` | every row (its `all`) |
| `goal-tree.closed_rows` | binary: in the set iff `state == "done"` | every Items row, taken from `goal-tree.row_fates`'s keys (which name every Items row) — so an omission is a missing key there, and absence from `closed_rows` means open only for a row `row_fates` named |
| `goal-tree.needs_from_backlog` | binary: listed iff `state == "needs-you"` | rows with `state == "needs-you"` (a listed row with another state is reported too) |
| `gen-features-page` open-gap rows | binary: counted open iff `state != "done"` | rows carrying a feature area; rows with none are outside its universe, stated in the docstring |

  Nothing asserts that a binary reader distinguishes `open` from `parked`: none of them can show it.

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 7.1 | `every reader reports the state the row states` | a fixture with one row per value, each row's prose carrying the OTHER values' old signals (`open ✅`, `done ⏳ NEEDS-OWNER pick`, `parked ✅`, `needs-you ✅`); second input: the same with two rows swapped; third: each reader stubbed in turn to the old prose rule; fourth: each reader stubbed in turn to DROP a row inside its own universe (for `needs_from_backlog`, the `needs-you` row; for `gen-features-page`, a row carrying an area; for the rest, any row); fifth: `needs_from_backlog` stubbed to ADD the `open` row and `gen-features-page` to count a row with no area | `[]` at the first two; for each stub, that reader and that row named (fourth: as missing; fifth: as wrongly included) |
| 7.2 | `the real backlog's readers agree, and an unreadable one is not agreement` | `readers_agree` over `docs/backlog.md` in the working tree; and over a text holding a row `blocked x` | `[]`; one sentence beginning `CANNOT RUN` |
| 7.3 | `the prose that names the four values names exactly those four` | the value list in `docs/backlog.md`'s preamble and `CONTEXT.md`'s entry, each read by a marker line | equal to `STATUSES` |
| 7.4 | `the one-time code is gone` | `hasattr(module, name)` for each deleted name; an AST walk of `scripts/*.py` for a call to any of them | none |

- [ ] **Step 1: Write the failing cases**; move the count. Run. Expected: 7.1, 7.3, 7.4 FAIL.
- [ ] **Step 2: Implement** `readers_agree`; delete the one-time code with its cases (1.3–1.16, 2.x, 3.x) and
  their mutations; write the `CONTEXT.md` entry (*status facet*: the four
  words, defined in `scripts/backlog_status.py`; *needs-you* the facet value vs the goal tree's NEEDS YOU section).
- [ ] **Step 3: Run** every registered self-test, `python3 scripts/check-docs.py`, `python3 scripts/check-anchors.py`,
  `python3 scripts/check-ratchet-contract.py`, `python3 scripts/check-fixture-variation.py`, `python3
  scripts/check-shipping-sets.py --map docs/marketplace/components.json`. Expected: PASS.
- [ ] **Step 4: Mutations**, each `expect` the exact case title: `readers_agree` compares a reader with itself
  (7.1's); it skips rows a reader does not return (7.1's, the dropped-row stub); it ignores rows a reader returns
  outside its universe (7.1's, the added-row stub); a refused file returns `[]`
  (7.2's: its second input then reads `[]`). Re-pin `backlog_status.py` by count; sweep `--only`; `--anchors`.
- [ ] **Step 5: Close the row**: backlog #471's status becomes `done` with the three PR numbers; tick the roadmap.
- [ ] **Step 6: Commit:** `Backlog status facet: every reader agrees with the row; the one-time code is deleted (backlog #471)`.

**FAILS IF:** `readers_agree` over the real backlog is non-empty; or a deleted name is still callable.

---

## Open questions — forks the spec did not settle

Each has the plan's working answer so the build is not blocked on S1; each is for the reviewers and, where it
changes what the owner is asked, the owner. None is decided silently. (Settled by review round 1 and removed:
whether a proposal may be applied — no, every listed row is answered on its own line, Decision 3; who is a
needs-you candidate — `goal-tree.needs_owner`, zero at `adbac7b58`, Task 1. Settled by review round 2 and removed:
what the count pin pins — a one-time check at the migration commit, Decision 8; how the owner names an unlisted
row — a revised ask, never an `add` line, Decision 3.)

1. **The word map.** Spec §4 says "map the first word to a value" and gives no map. Decision 2's map sets the
   size of the owner list: with PENDING and FILED read as `open` the list is 90 rows (measured at `adbac7b58`);
   reading BUILT (16 rows) as `done` would shorten it, reading PENDING (50 rows) as unmapped would lengthen it. A
   step that skips a leading ISO date would give 9 of the 12 no-word rows a word. The ask shows the map and offers
   changing it first.
2. **What replaces the removed Item ✅.** The spec says the tick is removed and not what stands in its place.
   Working answer: the severity it recorded (Decision 7); the 10 rows with no single recorded severity are the
   owner's, by an `item` answer. Alternatives: keep `(was 🟡)` as text; drop severity on done rows.
3. **Whether "a later ✅ contradicts the first word" also covers the reverse** — a done word on a row that reads
   open today (2 rows). Working answer: yes, listed under its own reason.
4. **Is `parked` shown as open?** Spec §4 says the filter treats `open`, `parked`, `needs-you` as not closed;
   whether the page also offers a filter per value is not stated. Working answer: the three buttons stay; the
   badge shows the value.
## Self-review

- **Spec coverage.** Four closed values, first word, prose after: Tasks 1, 5, 6. Migration rule (strip, map,
  prepend, keep verbatim): Tasks 1, 3. Owner decides unmapped / contradicted / every needs-you, no default: Tasks
  2, 3. Item ✅ removed: Tasks 3, 5. Parser refuses: Task 6. Counts checked once at the migration commit: Task 3 case 3.9,
  Task 5 Step 3, Decision 8 (the bound stated there). Filter semantics: Task 5 case 5.2. Goal tree predicate (12-02 spec): Task 5. No page differs: Task 7.
  Normaliser deleted after migration (architecture review, decision A): Task 7.
- **Reader order.** Every row of the inventory names the task that switches it; each switch sits in or before the
  commit that changes its input (Decision 6).
- **Gap, stated:** the generated pages on disk (`docs/explainers/*.html`) are rebuilt by `regen-pages.py`; Task 7
  case 7.2 checks the readers' functions, not the HTML files a browser has open. A stale built page is backlog
  work of the page pipeline, not of this row.
- **Types.** `state`, `prose` (row keys), `STATUSES`, `CLOSED`, `NEEDS_YOU`, `pre_facet_rows`, `reasons`,
  `owner_list`, `row_lines`, `row_pin`, `read_answers`, `merge_answers`, `decide`, `migrate_line`, `migrate`, `record`, `count_check`, `state_shown`,
  `readers_agree` are each defined in one task's Interfaces and used under the same name later.
- **Numbers.** Every count in *What was measured* was computed at `adbac7b58` except the self-test totals and pins,
  which are `0e5ca1eb0`'s (`scripts/` identical). Pins after removals are written as "count, do not estimate"
  because the number of entries anchored in deleted code was not measured. New-entry totals for
  `backlog_status.py` (8, 15, 23) are sums of the entries this plan lists.
