# Backlog status facet Implementation Plan

> **Anchor:** `comprehensibility-suite` — **ADR:** 0010, 0016
> **Goal:** Each status and explainer page answers one question under one design, so the project can be understood from its pages.

**Status:** 🟠 current — DRAFT plan, written 2026-12-13 at `0e5ca1eb0` from backlog #471 and the approved specs
named below; review round 1 (both halves NOT CONVERGED) folded at `adbac7b58`; rounds 2 and 3 thrashed, and the
Phase 6 review `docs/reviews/coordinator/architecture-review-2026-12-13-backlog-status-migration.md` (design (c),
"a pending set that only shrinks") is folded here; redesign round 1 (both halves NOT CONVERGED, 26 findings,
`docs/reviews/coordinator/plan-471-status-redesign-r1-coordinator.md`) is folded on top of it; redesign round 2
(Codex half, 7 findings, all caused by the round-1 fold, `docs/reviews/coordinator/plan-471-status-redesign-r2-coordinator.md`)
is folded on top of that; redesign round 3 (Claude half, 7 findings,
`docs/reviews/coordinator/plan-471-status-redesign-r3-coordinator.md`: the strict probe now reads a migrated scratch
copy, so the probe's two groups are gone) is folded on top of that. **One owner gate:**
S2's merge is a HOLD until the owner confirms Open question 5 (design (c) departs from three sentences of the
approved spec, so it is a goal change, not a mechanical choice). After that the owner answers AFTER S2 lands, row
by row, and S3 waits on the pending set being empty. *History, so a grep for it finds this line and nothing
else:* the folds of rounds 1–3 built a pre-facet reader, a migrate-before-parser order, revised asks with
`revises:` chains and `list-commit:`, per-row `pin:` lines inside the ask, an addendum ask, an all-or-nothing
decide and a one-off count check; design (c) deleted all of them.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan
> task-by-task (a NEW subagent per task, fold and review round). Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every backlog row states its state as the first word of its `Status` cell, one of four closed values,
and every page and check reads that word and nothing else.

**Architecture:** One new module, `scripts/backlog_status.py`, holds the four values, the one-time migration tooling
(classifier, owner list, ask writer, migration, apply) and the **pending set**: the committed list of rows the rule
could not settle, each with the hash of its line, read from `scripts/backlog-status-migration.json`. A pending row's
bytes are frozen until its answer is applied or it is deleted. `scripts/gen-backlog-page.py`'s `parse` stays
the ONE row parser: for a row in the pending set (its number listed AND its line's hash equal to the recorded one)
it applies today's reading rule unchanged; for every other row it
reads the facet into a new `state` key and the text after it into `prose`, derives `closed` from `state`, and
refuses a first word that is not one of the four. Every other reader either already goes through `parse` (and
inherits the change) or is switched to it, in the same slice as the data change it depends on. The set only
shrinks — by the owner's answer, applied to its own row, or by the row's deletion — and when it is empty S3 deletes
the legacy reading, the classifier and its word map (architecture review of 2026-11-02, decision A: normalisation
is a one-time migration step, not a permanent parse).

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
snapshot: the backlog gains rows on most merges, so Task 5's migration classifies at its own commit and never
copies a number from this table.**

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

**Row numbers are globally unique** (measured at `fa78e7eec`, the redesign fold's base; R1-CX-4): `grep -cE
'^\|\s*[0-9]+\s*\|' docs/backlog.md` prints 910 (907 under `## Items`, 3 under `## Found during testing`), and
`grep -oE '^\|\s*[0-9]+\s*\|' docs/backlog.md | tr -dc '0-9\n' | sort -n | uniq | wc -l` prints 910 distinct
numbers; `uniq -d` prints none. `scripts/check-docs.py:check_backlog_ids` already refuses a repeated number across the
whole file on every CI run. So a row's key is its number alone (Decision 9), not its section.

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
is a grep, not a run: which of them reach `parse` is found by Task 5 Step 1's red run under the strict probe
(`BACKLOG_STATUS_PROBE=<dir>`, which turns on Task 6's refusal early over a migrated scratch copy), which is the
measurement.

---

## Every reader of the Status column or the Item cell's ✅

Listed so that Task 7's cross-reader case has a closed set to walk, and so each switch sits in the slice that
changes the reader's input. "Via `parse`" means the script calls `gen-backlog-page.parse` and reads the row dict.

| File : symbol | What it reads today | After this plan | Switches in |
|---|---|---|---|
| `gen-backlog-page` : `SEVERITY` | `✅` → `"done"` as a severity | the `✅` entry stays for pending rows, then removed | Task 7 (S3) |
| `gen-backlog-page` : `OPEN_MARKS`, `status_closed` | ✅ and open marks in the Status prose, or `sev == "done"` | read ONLY for a pending row; deleted when the set is empty | Task 5 (S2) narrows, Task 7 (S3) deletes |
| `gen-backlog-page` : `parse` | builds `sev`, `was`, `status`, `closed` | pending row (or no record at all): today's rule, `state` `None`, `prose` the whole cell; any other row: `state` and `prose`, `closed` from `state`; Task 6 adds the refusal | Task 3 (the branch, inert with no record), Task 6 (S2) |
| `gen-backlog-page` : `contradiction_errors` | rows not closed whose Item leads ✅ | runs over pending rows only; deleted with its cases | Task 5 (S2) narrows, Task 7 (S3) deletes |
| `gen-backlog-page` : `card`, `build`, filter buttons `data-k="state"` | `closed`, `sev == "done"` | `data-state` is the facet value (a pending row: `undecided-open` or `undecided-closed`, with an "undecided" badge), counts from `state`; the filter is the emitted `stateShown` | Task 5 (S2) |
| `goal-tree` : `NEEDS_OWNER`, `needs_owner` | marker in the Status prose not followed by `answered` | `row["state"] == NEEDS_YOU`; for a pending row, today's predicate under the name `legacy_needs_owner` | Task 5 (S2); `legacy_needs_owner` deleted in Task 7 |
| `goal-tree` : `needs_from_backlog`, `ACTION_SUFFIX`, `settled_in_prose` | the text after the last marker | `prose`; kind from the marker when present (Task 5's rule) | Task 5 (S2) |
| `goal-tree` : `row_fates`, `fate_text`, `FATE_RE` | the whole Status cell, `FATE_RE` anchored at its start | `fate_text(row["prose"])` (the whole cell for a pending row), so a leading marker still leads | Task 5 (S2) |
| `goal-tree` : `closed_rows` | via `parse`, `r["closed"]` | inherits | — |
| `check-backlog-closure` : `ROW`, `CLOSED_MARKER`, `row_markers` | its OWN reader: the Item cell's first character | calls `parse`, reads `closed` | Task 4 (S2) |
| `check-group-claims` : `load_rows` | its OWN reader: open iff no ✅ in the last cell | calls `parse`, open iff not `closed` | Task 4 (S2) |
| `check-docs` : `backlog_marker_errors`, `check_backlog_closed_markers` | ✅ in Status with a bare severity leading the Item | inverted: a ✅ leading an Item cell is the error, except on a pending row | Task 5 (S2); the exemption deleted in Task 7 |
| `check-docs` : `backlog_shape_errors` | row shape only | unchanged; listed because it walks the same rows | — |
| `gen-features-page` (`closed`, `sev`, `was` at its row readers) | via `parse` | `was` exists only on a pending row; reads `sev`, and `closed` for openness during the window (a pending closed row has `state` `None`; R1-CL-M5) | Task 5 (S2); the open-gap count moves to `state != "done"` in Task 7 |
| `gen-goals-page`, `check-features`, `check-page-types`, `regen-pages`, `brief-compose`, `check-publishability`, `check-shipping-sets`, `check-reference-namespace`, `check-review-recorded`, `check-goal-status`, `ci-capacity` | via `parse` (or a fixture row passed to it) | inherit; their fixtures gain a facet word; no suite binds anything (Decision 11: a fixture line that copies a real pending line is refused by `fixture_collisions` on every `--check`) | Task 5 (S2) |
| `batch-ci` | merges backlog row LINES as text | INFERRED agnostic; Task 5 Step 1's strict red run confirms or refutes | Task 5 (S2) |
| `backlog_status` : `PENDING`, `is_pending`, `--check`, `--verify` | — (new) | the pending set, its gate and the migration PR's count pin (Decisions 8–10) | Task 3 (S2); deleted in Task 7 |
| CI declarations: `docs/marketplace/components.json`, `docs/marketplace/shipping-sets.json`, `check-explain-wave1.TARGETS` (`closure-generator`, `closure-runner`), `check-fixture-variation`'s per-script key sets and its population pin | the files and parameters this plan adds, imports or deletes | updated in the task that adds, imports or deletes them (`check-explain-wave1.TARGETS` in Task 3, where `gen-backlog-page` first imports `backlog_status`) | Tasks 1, 3, 4, 5, 7 |
| prose: `docs/backlog.md:16-17`, `docs/dev-process.md:157`, `docs/process-checklists.md:1187`, `.agents/skills/needs-you/SKILL.md:60-64` | the `✅ (was 🔴)` convention, and the `NEEDS-OWNER answered` instruction | rewritten (Task 5 Step 7's list) | Task 5 (S2) |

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
3. **No default, anywhere; every answered row answered on its own line.** A row the rule settles (Decision 2, no
   owner reason) gets its word from the migration. A row the rule cannot settle gets NO word: it is left byte for
   byte and joins the **pending set** (Decision 9). The ask SHOWS a proposed value per pending row (what the row
   reads as today) and never applies one. Answers arrive in any number of asks, at any time, each applied alone by
   `--apply` (Task 3): an answer line reaches only a row that is still pending, that the ask listed, and whose text
   still matches the pin recorded for that ask in the record (never in the ask's text). **Precedence when two asks
   list one row** (R1-CL-L5): only the NEWEST ask listing it, by insertion order of `record["asks"]`, can settle it;
   an older ask's answer for that row is skipped as `asked again later`. Every new ask lists every pending row
   (Task 3's `ask_entries`), so writing ask B supersedes ask A for every row still pending. A row deleted while
   pending has its key removed and is named `deleted` (R1-CX-5). Every other answer line is skipped and named, and
   the row it names stays pending for the next ask. A row the owner wants to make needs-you that the set does not
   hold is an ordinary edit of a worded row by its filer, not an answer (see Open question 6); so is a change of mind
   about a row already decided (it has its word and has left the set).
4. **`parse` returns the facet as `state` and the rest as `prose`**; the raw cell stays `status`. `prose` is the
   cell after its first token and the white space after it. `closed` stays as a derived key (`state in CLOSED`)
   because eleven scripts read it. `status_closed` is deleted, not kept as a fallback: a fallback is a second
   reader of state.
5. **The exact token.** The facet is the cell's first whitespace-delimited token, compared exactly (lowercase, no
   emphasis, no glyph, no trailing punctuation). `Open`, `**open**`, `open:` and `done.` are refused, each naming
   the row and the four values.
6. **Which reader reads a row is decided by one committed set of row keys, each with its line's pin; a row leaves
   that set only by the owner's answer or by being deleted; nothing enters it after landing; while in it, its bytes
   do not change.**
   - **The parser** (`gen-backlog-page.parse`). For a row where `_BS.is_pending(num, line)` is true — read at call
     time, as Decision 1 reads `_BS.STATUSES` — today's rule applies unchanged (`status_closed`, the Item tick,
     `was`), `state` is `None`, `prose` is the whole Status cell and `closed` is today's value. `is_pending(num,
     line)` is `PENDING is EVERY_ROW or PENDING.get(num) == row_pin(line)`: the number must be listed AND the line
     must be byte-identical (trailing white space aside) to the line the record pinned. For every other row the
     first token must be one of the four (Task 6 turns a miss into `ShapeError`; until Task 6 it reads as `state =
     None`); `closed` is `state == "done"`. **The pending test comes FIRST**: a pending row that happens to begin
     `open ✅ landed` is read by today's rule, not as `open` (case 6.10). Every reader that asks "is it closed" keeps
     reading `closed` and needs no change for the window; only the card's `data-state` and `needs_owner` see
     `state`.
   - **With no record on disk, `PENDING` is `EVERY_ROW`**, so every row reads by today's rule: the branch is inert
     until the record exists (R1-CL-H2). That is why the branch can land in Task 3, before the migration.
   - **The classifier** reads through that same `parse` with `_BS.PENDING` rebound to `EVERY_ROW` (an object for
     which `is_pending` is always true). There is no second reader and no order between "migrate" and "change the
     parser".
   - **A pending row edited by hand** no longer matches its pin, so `parse` reads it strictly: from Task 6 a row
     without a word is refused, and a row edited to begin `done` reads `done`, so the page never contradicts the
     row's first word (R1-CL-M2). The gate refuses the edit itself on every CI run (Decision 10, clause 1).
   - **Slices.** S1 changes no reader and no data. In S2, Task 4 moves the two readers that have their own state rule
     onto `parse`'s `closed`; Task 3 adds the record tooling, the gate, the CLI and `parse`'s pending branch (inert
     with no record); Task 5 is ONE commit holding every reader switched, every fixture given a word, and the
     real-file `--migrate --write` that creates the record; Task 6 then refuses a non-pending first token outside
     the four.
   - **A row filed after the migration.** Its filer writes its facet word, and the strict parser in that PR's CI
     refuses it until they do; the pending set cannot grow (Decision 10, clause 4), and `--migrate` refuses to run
     once the migration has LANDED — judged against the fixed ref `LANDING_REF = "origin/master"`, whatever
     `--base` the caller gives (Task 3, R1-CX-9, R2-CX-3) — so no new row is ever the migration's. A row that reaches
     S2 from master BEFORE S2 merges is classified by re-running `--migrate --write --base origin/master` (Task 6
     Step 5): a clean row gets its word, any other row joins the set. Who may write `needs-you` on a new row is Open
     question 6.
7. **What replaces a removed Item ✅** (Open question 2; this is the plan's proposal): `✅ (was 🟡) **Title**`
   becomes `🟡 **Title**` — the severity the row had, with no owner reason. A leading ✅ with no single-glyph
   `(was …)` (10 rows measured) puts the row on the owner list under `item-tick-without-severity`, and its answer
   line names the replacement (`item 🟡`, or `item none` for no severity glyph). A ✅ that is not the cell's first
   character is prose and is left alone and not listed.
8. **The count pin** (spec §4: "row 2's test pins the per-value counts its code computed on its build commit"). On
   the PR that creates the record (its base has no `scripts/backlog-status-migration.json`), a PR-only CI step
   `python3 scripts/backlog_status.py --verify --base "origin/$GITHUB_BASE_REF"` asserts, row by row against the
   base file: (i) a pending row is byte-identical to its base row; (ii) a row that gained a word has a Status cell
   equal to the word, a space, and the base cell byte for byte, and an Item cell equal to the base cell with only
   the tick replaced (Decision 7); (iii) its word is `done` exactly when today's rule read the base row closed; (iv)
   the token counts of the head file, and its pending count, equal `record["counts"]`; and (v) every row of the
   head file is in the base file and vice versa (the creating PR adds and deletes no row). **There is no exclusion
   flag** (R1-CX-8): the creating PR edits no row for any other reason, so every row is held to (i)–(iii). A row
   that needs another edit gets it in its own PR, before or after. On any other PR the step prints `not a migration
   PR`.
   `--migrate --write` also re-reads the file it wrote through the parser and compares the per-value counts and
   the pending count with what it computed; a mismatch restores the file and exits non-zero. Check (iii) is
   independent of `classify` (measured by the Phase 6 review at `1c3281e71`: it holds for all 820 clean rows).
   **BOUND, stated:** a wrong map entry that keeps closedness (a word that should be `parked` mapped `open`) passes
   (iii); only the map's cases (Task 1) and the owner reading the map (Open question 1, shown in the ask) catch it.
   `record["counts"]` are the build commit's and `--apply` does not change them; after the creating PR nothing
   re-checks them, because later edits legitimately change the live counts.
9. **The record** `scripts/backlog-status-migration.json` has five fields: `build_commit`; `counts` (per value,
   plus `pending`); `pending` (`{row key: pin}`, sorted by key: each pending row and the pin of its line when the
   migration left it); `asks` (`{ask path: {row key: pin}}`, in insertion order, the rows that ask listed and the
   pins `--ask --write` copied from `pending`); `decided` (`{row key: ask path}`, the ask whose answer settled it).
   Because a pending row's bytes cannot change (Decision 10, clause 1), an ask's recorded pin always equals the
   row's `pending` pin; `--ask --write` refuses if it would not. A **row key** is the row's number as a decimal
   string (e.g. `"471"`; JSON object keys are strings), never its section: numbers are unique across the whole
   file (measured above; R1-CX-4), so moving a row to another section or renaming a heading changes no key.
   `row_lines` refuses a repeated number while building its index. A **pin** is `row_pin` of the row's line
   (Task 2). An **ask path** is repo-relative POSIX (`docs/asks/x.md`), normalised from whatever was typed, in
   every flag and clause that takes one (R1-CL-L2). **Inside the record every ask path is already canonical**
   (R2-CX-5): `load_record` refuses any key of `asks` and any value of `decided` that does not equal its own
   `norm_ask_path`, naming it. So two spellings of one ask (`./docs/asks/x.md` and `docs/asks/x.md`) can never both
   be keys — the non-canonical one is refused before any map is built — and the record's ask order is the order on
   disk, never one rebuilt by normalising. `load_record(path)` loads it with an `object_pairs_hook` that
   RAISES on a repeated key at any depth (Python's `json` keeps the last one in silence; case 3.15), which also
   refuses a row listed twice in `pending`.
   - **Where it is read from** (R1-CL-L7): `RECORD_PATH = pathlib.Path(__file__).resolve().parent /
     "backlog-status-migration.json"`, never the current directory.
   - **`backlog_status.PENDING`** is `{int(key): pin}` loaded from `RECORD_PATH` at import; `EVERY_ROW` when the
     record does not exist (Decision 6) — or, while Task 5's strict probe is set, the probe copy's pins (Task 5;
     the probe replaces this no-record default and nothing else); a record that cannot be read raises at import
     (never an empty set in silence).
   - **One module object** (R1-CL-H1). Every reader of `PENDING` reads it from the single
     `sys.modules["backlog_status"]`. The two scripts that import it, `gen-backlog-page` (for `is_pending`,
     `STATUSES`, `CLOSED`) and `goal-tree` (for `NEEDS_YOU`), use a plain `import backlog_status as _BS`; every other
     reader sees the pending test only through the row's `pending` field that `parse` sets (after putting their own directory first on
     `sys.path` if it is not there), never a load by path; a load by path would build a second module with its own
     `PENDING`. `backlog_status.py` begins with `sys.modules.setdefault("backlog_status", sys.modules[__name__])`,
     so when it runs as `__main__` the import inside `gen-backlog-page` returns this same object, and it loads
     `gen-backlog-page` only inside functions, never at import (no import cycle). `goal-tree._sibling` re-imports
     `gen-backlog-page` on every call outside a sweep, and each fresh copy's `import backlog_status` returns the
     cached module, so a binding made in goal-tree's suite reaches every copy. One case per entry point: 3.22 (the
     CLI's own process, in a child) and 5.17 (goal-tree's suite through `_sibling`).
10. **The gate — ONE mechanism** (R1-CX-1, R1-CX-2, R1-CL-M1, R1-CL-M2) `pending_errors(text, record, base_text,
    base_record) -> list[str]`, run by `python3 scripts/backlog_status.py --check` on every CI run, and with `--base
    "origin/$GITHUB_BASE_REF"` on a PR (the pattern of `scripts/check-page-types.py:257` and
    `.github/workflows/ci.yml:1209`), which reads the base file and the base record with `git show`. Every clause
    reads rows through `row_lines` (number keys) and pins through `row_pin`:
    1. **Frozen, every run.** Every pending key names exactly one row, and that row's `row_pin` equals
       `pending[key]`. A missing row: *"backlog #N is pending and no longer in the file: remove it from `pending` in
       this PR — a deleted row needs no word"*. A changed row: *"backlog #N is pending and its line changed: a
       pending row changes only by `--apply` of its answer — revert the edit, or delete the row"*. This is the only
       rule about a pending row's bytes; ordinary work on a pending row waits for its answer (Open question 8).
    2. **Decided is on file, every run.** Every key in `decided` names an ask that exists, `record["asks"][path]`
       lists the key, and `answered_rows(ask text)` (a tolerant scan: every line matching `^- backlog #(\d+):`, never
       raising) contains it. An ask that later gains a prose note or a repeated line therefore still passes (R1-CL-M3).
    3. **Disjoint, every run.** No key is both in `pending` and in `decided`.
    4. **Only shrinks, PR-only.** Every head `pending` key is a base `pending` key with the SAME pin.
    5. **Every departure is its answer applied, PR-only.** For each key in base `pending` and not in head `pending`:
       either the row is absent from the head file (deleted, and named so), or ALL of these hold — (a) head
       `decided[key]` is a path, and that path is the newest ask whose map lists the key, newest by the ORDER of
       base `record["asks"]` followed by the asks the head appends after them (clause 6) — never by the head's own
       order, so a head that reorders its asks cannot promote an older answer (R2-CX-2); (b) `asks[path][key]` equals the base `pending` pin, and the base file's line has that pin; (c) the
       head line equals `migrate_line(base_line, read_answers(head ask text)[key], answered=True)` byte for byte.
       So the departing word is exactly the answer, written onto exactly the pinned bytes, and nothing else on the
       line changed. A departure whose head line differs gets *"backlog #N left `pending` but its line is not its
       answer applied to its pinned line"*.
    6. **History is carried, in ORDER, PR-only** (R2-CX-2). Clause 5's "newest ask" is decided by the order of
       `record["asks"]`, and Python's `dict` equality ignores insertion order (`{A: …, B: …} == {B: …, A: …}`), so
       the comparison is of SEQUENCES, never mappings: `list(head["asks"].items())[:n] == list(base["asks"].items())`
       where `n = len(base["asks"])` — the head's asks begin with the base's asks, the same paths with the same
       `{row key: pin}` maps, in the same order, and any further asks come after them (only appends). A head that
       reorders, drops or edits a base ask gets *"the record's asks were reordered or rewritten: an ask is only ever
       appended"*. Every base `decided` entry is in head `decided` unchanged, and the keys head `decided` adds are
       exactly the departed, non-deleted keys of clause 5. `--ask --write` refuses a path already in
       `record["asks"]`, so the CLI itself only appends.
    A base with no record makes 4–6 not apply, and the step says so in words (`first record — the shrink rule does
    not apply`); a base that HAS a record while the head has none is a failure; a base that cannot be read is a
    failure, never a pass. With no record on either side (the commits of S2 before Task 5) `--check` prints `no
    migration record — the migration has not run` and exits 0. Clause 5 is the falsifier of "no default": no
    pending row can acquire a word, or any other change, without its answer on file.
11. **No suite binds the pending set; membership is pin-matched, and a collision is refused by a check, not
    assumed away** (R1-CL-H3, R2-CX-4). Nine pending rows are numbered 60 or below (backlog #13, #17, #20, #23, #31,
    #39, #54, #56, #60, measured by the Phase 6 review at `1c3281e71`) — the range self-test fixtures use. A fixture
    row numbered 13 is NOT read by today's rule under the real record, because `is_pending` requires the line's pin
    to equal the recorded pin of real backlog #13's line. **That a fixture line differs from every real pending
    line is ENFORCED, not assumed:** `fixture_collisions(text, record, sources)` (Task 3, case 3.30) runs inside
    `--check` on every CI run and names every file in its **scan scope** that contains the text of a pending row's
    line — the line itself, trailing white space stripped (`L`), or `json.dumps(L, ensure_ascii=False)[1:-1]` (`J`:
    the body of a double-quoted Python literal, which escapes `"` and `\` and keeps 🟡 and `—` as they are; with
    the default `ensure_ascii=True` every real row, all 910 of which hold a non-ASCII character, would escape to a
    form no source holds, R3-CL-F3). **The scan scope, stated once and used everywhere** (R3-CL-F4): every file
    under `scripts/`, recursively and `scripts/fixtures/` included, except the record itself, any `__pycache__/`
    directory and `scripts/vendor/`; each file is searched as BYTES for the UTF-8 encoding of `L` and of `J`, so no
    file is skipped for not being text. A suite that copied a real pending line into a
    fixture would read it as pending today and strictly once the row is answered, so the copy is refused at the
    commit that makes it. **BOUND, stated:** a fixture that ASSEMBLES a pending line at run time (concatenation, a
    format string) is not seen by the scan, nor is a literal escaped any other way than `J` — a single-quoted
    literal that escapes `'`, a raw string, a triple-quoted string holding `\\|` for the line's `\|`; such a fixture
    reads pending until the real row is answered and then
    strictly, which turns that answer PR's suite red — a loud failure, never a silent pass. So the binding set is
    defined statically by the record's pins, and no suite depends on remembering a binding or on the parser
    refusing. A case that NEEDS pending rows binds its own `{num: pin}` with `with _BS.bound_pending({...}):` (Task
    3; restores the old value on exit, even when the body raises). A case that reads the REAL `docs/backlog.md` uses
    the real record as loaded. Case 6.11 is the falsifier of the pin match (a fixture line numbered 13 that differs
    from the pinned line reads strictly, an identical one reads pending), and case 3.30 of the collision refusal.

    **Every way a suite or the CLI reaches `parse`, and the ONE pending set each reads** (the exhaustiveness pass of
    redesign round 3). The rule behind the table: an explicit `bound_pending(...)` always wins; the record on disk
    is the default; with no record, the default is `EVERY_ROW`, or the probe copy's pins while Task 5's probe is set.

    | Path to `parse` | Pending set it reads | Case |
    |---|---|---|
    | the default, no record on disk, no probe | `EVERY_ROW` | 3.24 (its no-record input, by import in a child) |
    | the default, a record on disk | that record's pins | 3.24 (the fixture record, not the decoy); 7.2 (the real record) |
    | the default, no record, the probe set | the probe copy's pins | 5.18 (no binding: the copy's pinned row reads pending, an unpinned legacy row is refused) |
    | an explicit `bound_pending({...})` | the bound pins, probe or not | 3.3, 3.10, 3.11, 6.11, 5.17; under the probe 5.18 (row 7 bound reads pending, the copy's row 8 is refused) |
    | `bound_pending(EVERY_ROW)` (`classify_rows`, so `--owner-list`, `ask_entries`, `apply`'s reasons and `verify`'s base reading) | every row | 3.25; under the probe 5.18 |
    | `--migrate --write` and `--probe-copy` re-reading the file they wrote | `bound_pending(the new record's pending)`, never the at-import value (which is `EVERY_ROW`: the record did not exist when the process started) | 5.19 (the copy re-read; its counts equal the computed ones) |
    | `--verify` reading the head file | `bound_pending(record["pending"])` | 3.9 |
    | `--check` (`pending_errors`, `fixture_collisions`) | no `parse` call: `row_lines` and `row_pin` only, over `RECORD_PATH.parent.parent / "docs/backlog.md"` | 3.30 (the child) |
    | a reader loaded through `goal-tree._sibling` | the one `sys.modules["backlog_status"]` object's set | 5.17 |
    | a child process a case spawns (3.22, 3.24, 3.30, 5.18, 5.19) | the set of the world the case builds: each child runs with `BACKLOG_STATUS_PROBE` removed from its environment, except 5.18's, which sets it to its own fixture copy | each named case |

## Global constraints

- **`docs/backlog.md` is not edited by slice S1.** S1's diff holds no line of it; Task 2 Step 3 checks with
  `git diff --stat origin/master -- docs/backlog.md` printing nothing. S1 writes no ask.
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
| S1 the classifier | 1, 2 | `status-s1-classify` | a new module nothing imports, registered in CI and the component map; no ask is written; `docs/backlog.md` and every reader are untouched |
| S2 the migration | 4, 3, 5, 6, in that order | `status-s2-migrate` | Task 4 moves two readers onto `parse` with the data unchanged; Task 3 is inert code plus a gate that passes with no record; Task 5 migrates the clean rows, records the pending set and switches every reader in one commit; Task 6 then refuses anything else outside the set. **S2's merge is a HOLD until the owner confirms Open question 5** (R1-CL-L3); nothing else gates it |
| S2a the ask | — | `status-s2a-ask` | one docs-and-record PR right after S2 merges: `python3 scripts/backlog_status.py --ask --write docs/asks/<date>-backlog-status-facet.md` copies each pending row's pin into the record's `asks` and lists exactly the pending rows; the coordinator notifies the owner. Open questions 1 and 2 lead the ask. **The owner answers on a PAGE, not in the file** (owner 2026-12-14 09:24): the same PR adds an explainer walkthrough built from the ask — one card per pending row, grouped by its reason, showing the row's text, why the rule could not settle it, what it reads as today, and the four values as buttons; the owner may answer any subset per visit. The coordinator copies the recorded answers into the ask's answer lines, and `--apply` stays the only writer of `docs/backlog.md` |
| S2b, S2c, … the answers | — | `status-s2b-apply`, … | one small PR per answered ask: `--apply --ask <path>`; the gate (Decision 10) proves the set only shrank and every row that left it is its answer applied to its pinned line |
| S3 the falsifier and the clean-up | 7 | `status-s3-agree` | starts only when `record["pending"] == []`: the cross-reader case lands, the legacy reading and the one-time code are deleted, the row closes |

**Deviation from the brief, stated so it is not silent.** The brief put `check-backlog-closure`, the goal tree's
owner predicate and the group-claims reader in its third slice. Here every one of them moves into S2, because S2
changes what each reads (the Item ✅, the Status prose, the marker's meaning) and review round 1 measured what a
window between S2 and S3 would show: `check-group-claims` counting migrated `done` rows open, and the goal tree's
NEEDS YOU missing a row the owner answered `needs-you`. S3 keeps only the cross-reader falsifier and the deletion.

Task 5's builders may split by file (`gen-backlog-page`/`check-docs`/`gen-features-page` and the fixtures one
builder; `goal-tree` the other), but the work lands as ONE commit with the migration, reviewed as one.

**Stop condition for the design.** If `pending` is not empty 14 days after the S2a ask, the coordinator notifies the
owner once with the count: the legacy branch must not become permanent by silence.

## Review focus

Inputs the row implies and its FAILS IF does not name. Each has a case in the task that owns the code.

1. **A row added or changed between the ask and its apply.** A pending row cannot be edited: the gate refuses it
   on every run (case 3.18), and the parser reads an edited one strictly (Decision 6). A pending row deleted is
   removed from `pending` by `--apply` and named `deleted` (case 3.11). A row listed in two asks is settled only by
   the newer ask; the older ask's answer is skipped as `asked again later` (case 3.3). Never a silent default.
2. **A Status cell that already begins with a value** (10 rows today say `open`; all future rows will). Expected:
   `migrate_line` leaves it exactly as it is when the value equals its decided value, and refuses when it differs
   (case 3.5); a second `--migrate` touches no row that has its word (cases 3.6, 3.16), so a cell can never become
   `open open …`.
3. **A near-miss token**: `Open`, `**done**`, `done.`, `needs you`, `needs-you:`, `closed`. Expected: each refused
   on a non-pending row, the message naming the row and the four values (case 6.3). `closed` is the likeliest slip,
   since the page's filter says "closed".
4. **An answer line that names a row twice, a value outside the four, a malformed `- backlog` line, or a prose
   note.** Expected: the whole apply refuses on the first three, naming the line (cases 3.1, 3.2); a line not
   beginning `- backlog #` is prose and is ignored (case 3.20); an answer for a row that is not pending is skipped and
   named, not refused (case 3.3).
5. **A Status cell holding a pipe inside code or a `(was …)` parenthetical holding a nested parenthesis.**
   Expected: the classifier reads the cell `parse` returns, never its own split, and the skip stops at the matching
   parenthesis (cases 1.6, 1.7).
6. **A row in the second table** (`Found during testing`, three columns). Expected: classified, migrated and
   refused by the same rule; counted in the same pin (cases 1.9, 6.6).
7. **A needs-you row with and without its old marker.** `needs-you NEEDS-OWNER-ACTION — run X`,
   `needs-you NEEDS-OWNER — pick A`, `needs-you — pick A`. Expected: kinds `action`, `decision`, `decision`; the
   displayed text never contains `NEEDS-OWNER` (case 5.10).
8. **A fixture row whose number is a pending row's number** (nine pending rows are numbered 60 or below). Expected:
   its line does not match the recorded pin, so it is read strictly with no binding in any suite (Decision 11,
   case 6.11).
9. **A pending row whose legacy cell already begins with one of the four** (`open ✅ landed`). Expected: its answer
   is prepended anyway (`done open ✅ landed`), losing nothing (case 3.19).

---

### Task 1: the vocabulary and the one-time classifier (slice S1)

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
  - `WORD_MAP: dict[str, str]` — Decision 2's map, keys upper case. ONE-TIME;
  - `first_word(cell: str) -> str` — PURE, as an algorithm: from position 0, repeat: if the character is `(` and
    `(was` or `(filed` (case-insensitive, then a word boundary) starts there, skip to the MATCHING `)` by depth
    counting (an unclosed one returns `""`); else if it is a letter or digit, stop; else advance one character.
    Then `re.match(r"[A-Za-z][A-Za-z'-]*")` AT that position — anchored, so a cell whose first letter-or-digit is a
    digit has no word and returns `""` (12 rows measured; a `re.search` reading would find a later word instead);
  - `classify(cell: str) -> str | None` — the cell's first token if it is exactly in `STATUSES`, else
    `WORD_MAP.get(first_word(cell).upper())`;
  - `Row = dict` as `parse` returns it; `reasons(row: Row, needs_owner) -> list[str]` — PURE, the owner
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
| 1.9 | `the map is read without regard to case, in both tables` | rows `Open`, `fixed`, `Deferred`, `BUILT`, `parked x` in the six-column table and one `pending` in the three-column table, through `parse` over a fixture text (in S1 the parser is today's and has no pending set) | `open`, `done`, `parked`, `None`, `parked`, `open` |
| 1.10 | `an unmapped first word is the owner's` | Status `BUILT 12-01`, open | `["unmapped"]` |
| 1.11 | `an open word beside a tick is the owner's` | Status `OPEN ✅ landed`; Status `OPEN`, Item `✅ (was 🟡) …`; Status `OPEN`, Item `🟡 …` | `["contradicted-by-tick"]` twice; `[]` |
| 1.12 | `a done word on a row that reads open is the owner's` | Status `🟢 fixed on branch, ⏳ not merged` (reads open) | `["done-word-reads-open"]` |
| 1.13 | `only an unanswered owner marker makes a candidate` | through the real `goal-tree.needs_owner`: an open row `OPEN — NEEDS-OWNER pick A`; an open row `OPEN — NEEDS-OWNER answered — the owner chose A`; the first text on a row that reads closed | `["needs-you-candidate"]`; `[]`; no such reason |
| 1.14 | `reasons stack in a fixed order` | Status `BUILT — NEEDS-OWNER pick`, open, Item `✅ **T**` | `["unmapped", "needs-you-candidate", "item-tick-without-severity"]` |
| 1.15 | `an item tick without one recorded severity is the owner's` | Items `✅ **T**`; `✅ (was 🟡, then 🔴) **T**`; `✅ (was 🟡) **T**`; `🟡 **T** ✅ later`, each with Status `DONE`, closed | `["item-tick-without-severity"]` twice; `[]`; `[]` |

- [ ] **Step 1: Write the failing cases** 1.1–1.15 in a new `scripts/backlog_status.py` holding only the suite, a
  `case(name, got, want=True)` helper as in `check-group-claims.py`, a docstring line `--self-test  # 15 cases`
  (or the helper-call count written), and a `main` that runs it. Run `python3 scripts/backlog_status.py
  --self-test`. Expected: FAIL, each for a missing name.
- [ ] **Step 2: Implement** the names above. No case opens `docs/backlog.md`. No case binds a pending set: in S1
  there is no record and the parser has no pending branch (no suite binds at its entry, ever: Decision 11).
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

### Task 2: the owner list and the ask's text (slice S1)

**Files:**
- Modify: `scripts/backlog_status.py`, `scripts/mutations/backlog_status.json`, `scripts/mutations/expected_mutations.py`,
  `scripts/check-fixture-variation.py` (key sets)

**Interfaces:**
- Consumes: Task 1's names; `goal-tree.needs_owner` (loaded by path, as `goal-tree._sibling` loads siblings);
  `scripts/check-ask-store.py`'s rules (a `# ` question, `**Decide:**` with at least two `- ` options and at most
  one `[recommended]`, an answer only after the exact line `## Answer`, at most 64 KiB, no bare number sign, an
  optional `decision: backlog #N` line); the format in `.agents/skills/needs-you/SKILL.md`.
- Produces:
  - `owner_entry(row: Row, needs_owner) -> dict | None` — PURE. `None` for a row with no reason; else one dict:
    `num`, `section`, `reasons` (the FULL list, every reason the row has, in `REASONS` order), `first_word`,
    `proposed` (SHOWN only: `"done"` if the row reads closed today, else `"open"`), `needs_item` (true iff
    `item-tick-without-severity` is ANY of its reasons, not only the first), `proposed_item` (when `needs_item`:
    the first severity glyph in `was`, or `none`), `status_head` (the cell's first 80 characters, pipes and
    backticks neutralised);
  - `owner_list(rows: list[Row], needs_owner) -> list[dict]` — PURE: `owner_entry` of every row, `None` dropped,
    sorted by first reason in `REASONS` order, then `num`. It is the classifier's view, used by `--migrate` to pick
    the rows that stay pending; it is NOT the ask's universe (Task 3's `ask_entries` is, R1-CX-6);
  - `counts(rows, needs_owner) -> dict` — PURE: `rows`, `clean` per value, `owner` per first reason;
  - `row_lines(text) -> dict[int, str]` — PURE. Each line matching `^\|\s*(\d+)\s*\|`, keyed by its number alone
    (row numbers are unique across the file, measured above; R1-CX-4). A number seen twice raises `ValueError`
    naming both line numbers, while the index is built — never the last one kept. The one way `row_pin`,
    `migrate`, `apply`, `verify` and the gate find a row's line;
  - `row_pin(line: str) -> str` — PURE: the first 12 hex digits of the SHA-256 of the line's bytes, trailing
    whitespace stripped. Any edit to the row — its Status, its Item, a closing ✅ — changes it;
  - `ask_text(entries: list[dict], counts: dict, commit: str) -> str` — PURE. It lists EXACTLY the entries it is
    given, no more and no fewer (Task 3's `ask_entries` chooses them). The ask: a question; Open questions 1 and 2 of this
    plan at its top (the word map as applied, and the Item severity that replaced a tick), saying the map has
    already been applied to the clean rows and a changed entry is an ordinary edit of worded rows; the measured
    counts with `measured at <commit>`; `decision: backlog #471`; a `**Decide:**` block (`- answer the listed rows,
    any subset, one line each [recommended]`, `- change the word map first`); one table per FIRST reason with each
    row's proposal SHOWN, its full reason list, and `item required` on every row whose `needs_item` is true
    (whichever table it sits in); a last table `pending, no reason now` for an entry whose `reasons` is empty (a
    pending row the rule would settle today: the owner still answers it, because nothing leaves the set without an
    answer); a sentence stating that no row is needs-you unless the owner answers it so; and
    the answer grammar: after `## Answer`, at most one line per listed row, `- backlog #N: <value>`, and for a row
    whose `needs_item` is true `- backlog #N: <value>; item <🔴|🟠|🟡|🟢|none>`; and a sentence that any other line
    after `## Answer` is read as a note and ignored. The text holds NO pin: pins live in the record (Decision 9);
  - `write_ask(path, text)` — refuses if PATH exists (an ask only grows) or the text exceeds 64 KiB, printing the
    size;
  - `--owner-list` — reads HEAD's `docs/backlog.md` (HEAD resolved once to a commit id, the file read with
    `git show <id>:./docs/backlog.md`) through `parse`, and prints `counts` labelled with that commit; a commit
    holding no `docs/backlog.md` is refused (Phase 6, `architecture-review-2026-12-15-backlog-status-owner-list.md`). It writes nothing (the ask is written by Task 3's `--ask --write`, in slice S2a).

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 2.1 | `a clean row is not on the list` | rows `OPEN`, `DONE ✅`, `PARKED`, `open x` | `owner_list` empty; `counts` clean `open` 2, `done` 1, `parked` 1 |
| 2.2 | `each reason puts its row on the list` | one row per reason (1.10–1.13's and 1.15's rows), with a stub `needs_owner` true for the candidate row only | five entries, one per reason; proposals shown `open`, `done`, `open`, `open`, `done`; `proposed_item` set only on the item row |
| 2.3 | `the list is grouped by first reason then row number` | six rows out of order across two reasons | the order named |
| 2.4 | `the counts add up to the rows read` | 2.2's rows plus 2.1's | `sum(clean) + sum(owner) == rows` |
| 2.5 | `the ask is one the ask store accepts` | `ask_text` of 2.2's rows written to a temp store, read by `check-ask-store`'s reader | accepted; it declares `backlog #471`; it holds no `## Answer` |
| 2.6 | `the ask's text holds no pin and lists every entry it is given` | `ask_text` at two entry lists (three entries; five entries, one with empty `reasons`) | no line of the text matches `pin:`; every given entry's `backlog #N` appears in a table exactly once and no other row does; the empty-reasons entry sits under `pending, no reason now`; every count in the text equals the `counts` given |
| 2.7 | `a status holding a pipe or a backtick cannot break the ask's table` | a row whose `status_head` holds both | each table line has the header's cell count |
| 2.8 | `the ask offers no blanket answer` | `ask_text` of 2.2's rows | holds no line matching `all proposed` (any case) and its grammar names one line per row |
| 2.9 | `an existing ask is never overwritten` | `write_ask` to a path that exists | refused, the file's bytes unchanged |
| 2.10 | `producing the list does not write the backlog` | run `--owner-list` in a temp repo; hash `docs/backlog.md` before and after | equal |
| 2.11 | `an item answer is asked for whichever reason the item tick stacks under` | a row with reasons `contradicted` and `item-tick-without-severity` (first reason `contradicted`), and a row with the item reason alone | both entries `needs_item` true; the ask's line for each says `item required` and its grammar line shows the `; item` form |
| 2.12 | `a row is keyed by its number alone, and a repeated number is refused` | (a) a text with row 7 under `## Items`, and the same line moved under `## Found during testing`; (b) the same text with the `## Items` heading renamed; (c) a text where 7 appears under both headings | (a) and (b): `row_lines(t)[7]` is the same line in all three texts, and `row_pin` of it is unchanged; (c) `ValueError` naming both line numbers |

No case in Task 2 needs a pending binding: in S1 the parser has no pending branch.

- [ ] **Step 1: Write the failing cases** 2.1–2.12; move the docstring's case count. Run the suite. Expected: FAIL
  for the missing names.
- [ ] **Step 2: Implement.**
- [ ] **Step 3: Run** the suite, `python3 scripts/check-selftest-counts.py`, `python3
  scripts/check-fixture-variation.py`, and `git diff --stat origin/master -- docs/backlog.md` (prints nothing).
  Expected: PASS. Run `python3 scripts/backlog_status.py --owner-list` and copy its printed counts, with their
  commit, into the commit message; they are NOT this plan's table (the backlog moved), and nothing is written.
- [ ] **Step 4: Add 7 mutations**, each `expect` the exact case title: the item reason does not set `proposed_item`
  (`each reason puts its row on the list`); the sort drops the reason key (`the list is grouped by first reason
  then row number`); `ask_text` skips the last entry (`the ask's text holds no pin and lists every entry it is
  given`); `row_lines` keeps the last of a repeated number (`a row is keyed by its number alone, and a repeated
  number is refused`); the pipe is not neutralised (`a status holding a pipe or a backtick cannot break the ask's table`); the
  exists check is removed (`an existing ask is never overwritten`); `needs_item` reads only the FIRST reason (`an
  item answer is asked for whichever reason the item tick stacks under`). Pin `scripts/backlog_status.py` at
  **15** (8 + 7); sweep `--only scripts/backlog_status.py`; `--anchors`.
- [ ] **Step 5: Commit:** `Backlog status facet: the owner list and the ask's text, no ask written yet (backlog #471)`.

**FAILS IF:** a listed case is red; or `docs/backlog.md` differs from `origin/master`'s on the S1 branch; or the S1
branch adds a file under `docs/asks/`.

---

### Task 3: migrate the clean rows; apply an answer to its own row; the pending record; the parser's inert pending branch (slice S2, after Task 4)

**Files:**
- Modify: `scripts/backlog_status.py`, `scripts/gen-backlog-page.py` (the pending branch, `state`/`prose`, the
  import), `scripts/mutations/backlog_status.json`, `scripts/mutations/gen-backlog-page.json`,
  `scripts/mutations/expected_mutations.py`, `scripts/check-fixture-variation.py` (key sets, among them
  `landed_state.show`/`landed_state.base_ref`, `git_show_record.ref` and `fixture_collisions.text`/`.record`/`.sources`),
  `scripts/check-explain-wave1.py` (`TARGETS`: the `closure-generator` and `closure-runner` expects gain
  `backlog-status`, their component counts move by one, with a ⟳ line saying why — moved here from Task 5, since
  this is the commit where `gen-backlog-page` first imports `backlog_status`), `.github/workflows/ci.yml` (three
  steps, below)
- Created later by Task 5 Step 3 running the script: `scripts/backlog-status-migration.json`

**Why the parser's branch is here and not in Task 5** (R1-CL-H2). Task 3's cases 3.10 and 3.25 read through `parse`'s
pending branch; if the branch landed in Task 5, Task 3's commit would be red. With no record on disk `PENDING` is
`EVERY_ROW`, so the branch reads every row by today's rule and every existing suite and real-file reader is unchanged
by this commit: every commit of S2 is green.

**Interfaces:**
- Consumes: Task 1 and Task 2's names; an ask file's `## Answer` section; the record (Decision 9).
- Produces in `backlog_status.py`:
  - module top: `sys.modules.setdefault("backlog_status", sys.modules[__name__])` (Decision 9, one module object);
    `gen-backlog-page` is loaded only inside functions;
  - `RECORD_PATH`, `PENDING`, `EVERY_ROW`, `is_pending(num, line) -> bool`, `bound_pending(pins)` — per Decisions 6
    and 9. `EVERY_ROW` is a sentinel object; `is_pending` reads the module global `PENDING` at call time (never a
    value captured at import or bound as a default argument); `bound_pending` is a context manager that rebinds
    `PENDING` to the given `{num: pin}` (or `EVERY_ROW`) and restores it on exit, even when the body raises. No
    suite binds at its entry (Decision 11); a case that needs pending rows binds its own pins;
  - `classify_rows(text) -> list[Row]` — `parse` under `bound_pending(EVERY_ROW)`, raising if `unread` is
    non-empty. The classifier's only reader; `--owner-list` switches to it;
  - `load_record(path) -> dict` — Decision 9, refusing a repeated key at any depth, and refusing (never rewriting)
    an ask path that is not canonical — a key of `asks` or a value of `decided` unequal to its own `norm_ask_path`
    raises `ValueError` naming it (R2-CX-5). It builds no second map, so the order of `asks` is the order on disk;
  - `norm_ask_path(p) -> str` — PURE. Repo-relative POSIX: an absolute path inside the repository is made relative,
    every `\` is replaced by `/`, then a leading `./` is removed (R3-CL-F7: `docs\asks\x.md` becomes
    `docs/asks/x.md`, never `docsasksx.md`), a path outside the repository raises (R1-CL-L2);
  - `answered_rows(ask_text) -> set[int]` — PURE, never raises: every number on a line matching
    `^- backlog #(\d+):` after the exact line `## Answer`. The gate's tolerant scan (Decision 10, clause 2);
  - `read_answers(ask_text: str) -> Answers` — PURE. Reads only lines AFTER the exact line `## Answer`, and of
    those only lines beginning `- backlog` (R1-CL-M3). Every other line is a note and is ignored. Returns
    `values: {num: value}`, `items: {num: glyph-or-"none"}`. RAISES `ValueError`, naming the line, on: a line
    beginning `- backlog` that is not `- backlog #N: <value>` or `- backlog #N: <value>; item <glyph>`; a value
    outside `STATUSES`; a row answered twice (both lines named); an `item …` part that is not one of 🔴🟠🟡🟢/`none`;
  - `migrate_line(line: str, decision, answered: bool) -> str` — PURE. Rewrites one table row line. **With
    `answered=False`** (the migration): the Status cell gains `<value> ` at its start unless its first token
    already equals `value`; a first token that is a DIFFERENT member of `STATUSES` raises. **With `answered=True`**
    (the owner's answer, R1-CX-3): the Status cell ALWAYS gains `<value> ` at its start, whatever its first token —
    a pending row's legacy cell `open ✅ landed` answered `done` becomes `done open ✅ landed`, which the parser
    reads as `done` and the old cell kept verbatim (spec §4). The Item cell follows Decision 7 in both modes (`✅
    (was <g>) ` → `<g> `; a decided `item` replaces the leading `✅` and any `(was …)` after it with `<glyph> ` or
    nothing; a leading `✅` with no single-glyph `(was …)` and no `item` raises). Every other byte is kept; cells
    are located with `gen-backlog-page.CELL_SPLIT` (a constant, not the parser);
  - `LANDING_REF = "origin/master"` and `landed_state(show, base_ref) -> bool` — PURE given `show(ref)`, which
    returns the record's text at `ref` or `None` when the ref has no record and raises when the ref cannot be read
    (R2-CX-3). True when `show(LANDING_REF)` holds a record OR (`base_ref` is given and `show(base_ref)` holds one).
    **The real `show`** (`git_show_record(ref)`, R3-CL-F5) tells the two non-zero exits of `git show` apart: first
    `git rev-parse --verify --quiet REF^{commit}`, whose non-zero exit RAISES (*"cannot read `REF`: no such commit"*
    — a clone with no `origin`, or a remote named otherwise); then `git cat-file -e REF:scripts/backlog-status-migration.json`,
    whose non-zero exit returns `None` (the ref exists and holds no record); then `git show` for the text. Never
    "any non-zero exit means no record", which would read a missing ref as unlanded (case 3.31).
    The landing question is asked of the fixed `LANDING_REF` ALWAYS, so a caller who passes an older, record-free
    `--base` cannot make a landed migration look unlanded; `--base` can only add a reason to refuse. An unreadable
    `LANDING_REF` raises (cannot run is a failure, never "not landed"). **BOUND, stated:** `origin/master` is the
    local remote-tracking ref, so a clone that has not fetched since the landing reads it as unlanded, and so does a
    fork whose `origin` is the fork and has never synced the record; the PR gate's clause 4, run in CI against the
    PR's real base, refuses the growth that would follow;
  - `migrate(text, record_or_None, landed: bool) -> (text, record)` — PURE. With no record, every row is
    classified through `classify_rows`; with a record, only the rows that are not pending and whose Status cell's
    first token is not in `STATUSES` (rows that arrived by a merge of master — exactly what the strict parser
    refuses). **When `landed`** (the CLI passes `landed_state(...)`) it raises `ValueError` whether or not a record
    is on disk: *"the migration has landed: a new row gets its word from its filer"* (R1-CX-9, R2-CX-3) — once
    master holds the record, no later run can add to `pending`. A
    classified clean row gets its word through `migrate_line(..., answered=False)`; any other classified row is left
    byte for byte and joins `pending` with its pin. A row already carrying a word and not pending is never touched.
    Returns the new text and the record with `build_commit`, `counts` (recomputed over the new text) and `pending`
    set, `asks` and `decided` carried;
  - `ask_entries(text, record, needs_owner) -> (entries, pins)` — PURE (R1-CX-6). The ask's universe is EXACTLY
    `record["pending"]`'s keys. For each key: the row's line by `row_lines` (zero lines or a pin different from
    `pending[key]` raises, naming the row: the gate would refuse that file anyway), its `Row` by `classify_rows`,
    and `owner_entry(row, needs_owner)` — or, when the row has no reason today, an entry with empty `reasons`
    (listed under `pending, no reason now`). `pins` is `{key: pending[key]}`. A row with a reason that is NOT
    pending (a worded row) is never listed;
  - `apply(text, record, ask_path, ask_text) -> (text, record, report)` — PURE. First, `norm_ask_path(ask_path)`
    must be a key of `record["asks"]`; otherwise the whole apply refuses with `ValueError`: *"`<path>` is not a
    registered ask — an ask is registered by `--ask --write`, which records its rows and pins"*, and nothing is
    rewritten or reported (R2-CX-6; never a `KeyError`). Then `read_answers` (a malformed section refuses the whole
    apply). Then, in order (R1-CX-5, R1-CL-L5):
    1. every pending key whose row is absent from `row_lines(text)` is removed from `pending` and reported
       `deleted` (before any pin lookup, so a deletion never raises);
    2. for each answer line, skipped and reported with its reason when: the row is not pending (`not pending`);
       `record["asks"][ask_path]` does not list it (`not in this ask`); a NEWER ask in `record["asks"]` insertion
       order lists it (`asked again later`); `row_pin` of its current line differs from `asks[ask_path][key]`
       (`changed since the ask` — unreachable through a green gate, kept as defence);
    3. otherwise the `item` part must be present exactly when the row's FULL reason list includes
       `item-tick-without-severity` (else `ValueError` naming the row); the line is rewritten with
       `migrate_line(line, answer, answered=True)` and its key moves from `pending` to `decided` (`decided[key] =
       ask_path`).
    A skipped row simply stays pending;
  - `verify(base_text, head_text, record) -> list[str]` — PURE. Decision 8's (i)–(v), one sentence per violation.
    It reads the base text through `classify_rows` (today's rule) and the head text through `parse` under
    `bound_pending(record["pending"])` (Decision 11's table). There is no exclusion parameter (R1-CX-8);
  - `pending_errors(text, record, base_text, base_record) -> list[str]` — PURE. Decision 10's six clauses;
    `base_record` is `None` for "no record on base" (the `first record` sentence, never `[]`); a head record
    missing while the base has one is a failure; an unreadable base raises;
  - `fixture_collisions(text, record, sources: dict[str, bytes]) -> list[str]` — PURE (R2-CX-4, R3-CL-F3). For each
    pending key, its line in `text` by `row_lines`, trailing white space stripped (`L`), and
    `json.dumps(L, ensure_ascii=False)[1:-1]` (`J`); one sentence per source path whose bytes contain the UTF-8
    encoding of `L` or of `J`: *"`<path>` holds the text of pending backlog #N's line: a fixture must not copy a
    real pending row — change any byte of it"*. `--check` calls it over Decision 11's **scan scope** (every file
    under `scripts/`, recursively, `scripts/fixtures/` included, except the record, `__pycache__/` and
    `scripts/vendor/`; read as bytes from the working tree), after `pending_errors`; with no record it is not run;
  - the CLI. **Its repository root is `ROOT = RECORD_PATH.parent.parent`** and the file it reads is
    `ROOT / "docs/backlog.md"` (R3-CL-F6), never `gen-backlog-page.BACKLOG` and never the current directory; every
    command prints `backlog: <that path, resolved>` as its first line. `--migrate [--write] [--base REF]` (with a
    record on disk `--base` is required; `migrate` is passed `landed_state(git_show_record, REF)`, so it refuses
    when `LANDING_REF` OR REF holds the record; with `--write` it rewrites `docs/backlog.md` and the record, re-reads
    the file through `parse` under `bound_pending(the new record's pending)` — the at-import `PENDING` predates the
    record — and compares per-value counts and the pending count with what it computed; a mismatch restores both
    files and exits non-zero); `--ask --write PATH` (`ask_entries`, then
    `ask_text` to PATH through `write_ask`, and the pins APPENDED as the last entry of
    `record["asks"]` under `norm_ask_path(PATH)`; refuses if that path is already a key, or if an ask pin differs
    from its `pending` pin); `--apply --ask PATH` (prints the report); `--check [--base REF]`;
    `--verify --base REF`; `--probe-identity` (prints whether `sys.modules["backlog_status"]` is this module and
    whether `gen-backlog-page._BS` is it, for case 3.22; deleted in Task 7).
- Produces in `gen-backlog-page.py`:
  - `import backlog_status as _BS` at module top, after putting the script's own directory first on `sys.path` if
    it is not there (never a load by path; Decision 9);
  - `parse`'s pending branch and `state`/`prose` (Decision 6): for a row where `_BS.is_pending(num, line)` is true,
    today's rule, `state` `None`, `prose` the whole cell; for every other row the first token if it is in
    `_BS.STATUSES`, else `state` `None` (Task 6 makes it a refusal), with `closed = state in _BS.CLOSED`. With no
    record, `PENDING` is `EVERY_ROW` and every row is pending.

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 3.1 | `only lines after the answer heading are answers` | an ask whose body holds `- backlog #5: done` above `## Answer` and `- backlog #6: parked` below | `values == {6: "parked"}` |
| 3.2 | `a repeated answer, an unknown value, or a malformed backlog line refuses` | `#7` answered `open` then `done`; `- backlog #8: closed`; `- backlog #9: done; item 🟣`; `- backlog #10 done` (no colon) | `ValueError` naming both lines; naming the line; naming the line; naming the line |
| 3.3 | `an answer reaches only a pending row whose newest ask lists it and whose pin matches` | rows 2, 3 pending and answered in ask A, row 4 answered but not pending; at a second input only row 2 answered; at a third input ask A and a later ask B both list row 3, and A's answer for 3 is applied; at a fourth input row 2's line edited after ask A | 2 and 3 rewritten and in `decided`, 4 skipped and named `not pending`; at the second input row 3 stays pending, no error; at the third, row 3 skipped as `asked again later` and still pending; at the fourth, row 2 skipped as `changed since the ask` and still pending |
| 3.4 | `the old cell is kept verbatim after the value` | `🟡 **OPEN** — a \| b in code` decided `open` | the new cell is `open ` + the old cell, byte for byte; every other cell identical |
| 3.5 | `a cell already starting with a different value refuses` | cell `open — x` decided `done` with `answered=False` | `ValueError` naming the row |
| 3.6 | `a second run touches no row that has its word` | `migrate` twice, at two texts | the second run's text equals the first's |
| 3.7 | `the item tick becomes the severity it replaced` | `✅ (was 🟡) **T**`; `🟡 **T** — fixed ✅ 12-01`; `✅ **T**` decided `item 🟢`; `✅ (was 🟡, then 🔴) **T**` decided `item none`; `✅ **T**` with no item decision | `🟡 **T**`; unchanged; `🟢 **T**`; `**T**`; `ValueError` |
| 3.8 | `a clean row takes the map's word and any other row is left byte for byte and listed` | rows `FIXED` (clean), `BUILT` (unmapped), `OPEN ✅` (contradicted) | `done ` prepended to the first; the other two lines byte-identical and in `record["pending"]` with `row_pin` of their lines |
| 3.9 | `the written words agree with the base file's reading` | `verify` over a fixture: as written; one word flipped open↔done; one pending row's bytes changed; one count changed; one row added | `[]`; names the row; names the row; names the value; names the added row |
| 3.10 | `the open set changes only for rows the owner decided` | before (`classify_rows`' `closed`, under `EVERY_ROW`) and after (`migrate` then `apply` one answer, `parse` under the record's pins) not-closed sets over a fixture with clean and pending rows | the symmetric difference is a subset of `decided` |
| 3.11 | `a deleted pending row is removed and named, never raised` | rows 2, 4 pending, both in one ask, both answered; row 4 deleted from the text | `apply` rewrites 2, removes 4 from `pending` and reports it `deleted`, raises nothing; `pending_errors` over the text BEFORE the apply names 4 with the words `a deleted row needs no word` |
| 3.12 | `an item answer is required wherever a row's reasons include the item reason` | 2.11's stacked row answered without `; item`; then with it; the item-alone row answered with it | `ValueError` naming the stacked row; decided; decided |
| 3.13 | `the pending set only loses rows, and only to an answer or a deletion` | base pending {2, 3}: head {2} with 3 decided by its answer; head {2} with 3 neither decided nor deleted; head {2, 3, 4}; head {2, 3} with 2's pin changed in the record; base record absent; head record absent with base present; base unreadable | `[]`; names 3; names 4; names 2; the `first record` sentence, not `[]`; names the missing record; raises |
| 3.14 | `a decided row names an ask that answers it` | `decided` names an ask that is missing; an ask present without the row's line; an ask with the line whose `record["asks"]` entry does not list the row; with both | names the ask; names the row; names the row; `[]` |
| 3.15 | `a record with a repeated key is refused` | a record text with `"pending"` twice; one with a row key twice inside `pending`; one with a row key twice inside `asks` | `ValueError` each |
| 3.16 | `a re-run classifies only what the parser refuses, and never after landing` | a record present, `landed` false: a new clean row; a new unsettled row; an existing worded row whose prose would now read differently; then the same with `landed` true; then `landed` true and no record | the clean row gains its word; the unsettled row joins `pending`; the worded row is untouched; then `ValueError` with the words `the migration has landed` and nothing written, twice |
| 3.17 | `a departing row's word is exactly its answer` | base pending {2} answered `open` in its ask; head line written `done …`; head line written as `migrate_line(base, open, answered=True)`; head line its answer plus an edited title | names 2; `[]`; names 2 |
| 3.18 | `a pending row's text changes only by its answer` | a pending row's Status cell edited, its key still in `pending` (no answer); the same row deleted and its key removed; unchanged | names 2 with the words `changes only by --apply`; `[]`; `[]` |
| 3.19 | `an answer is prepended even to a legacy first word` | a pending row whose cell is `open ✅ landed`, answered `done`; the same row answered `open` | `done open ✅ landed`; `open open ✅ landed`; `parse` reads `done` then `open`; neither raises |
| 3.20 | `a note after the answer heading is ignored, and an applied ask stays valid` | an ask with `- backlog #6: parked`, then `I checked these with Bob.` and `Thanks`; then the applied ask gains a repeated `- backlog #6: parked` line | `read_answers` returns `{6: "parked"}`; after the append `pending_errors` is `[]` (the gate's scan does not raise) |
| 3.21 | `the ask lists exactly the pending rows` | pending {2, 5}: row 2 has a reason, row 5 has none today; row 9 is worded and has a reason; row 5's line differs from its pin | entries for 2 and 5 only, 5 under `pending, no reason now`; pins equal `pending`; then `ValueError` naming 5 |
| 3.22 | `the CLI and the page parser share one module object` | run `python3 scripts/backlog_status.py --probe-identity` in a child process | prints `same module: yes` twice |
| 3.23 | `an ask path is stored in one spelling` | `--ask --write` given `./docs/asks/x.md`, the absolute path, `docs/asks/x.md`, and `docs\asks\x.md` (R3-CL-F7); a path outside the repository | each records `docs/asks/x.md`; the outside path raises |
| 3.24 | `the record is found from the script, not the current directory` | copy `backlog_status.py` into a temp directory `T/scripts/` with a fixture record `T/scripts/backlog-status-migration.json` beside it (the repository's own `scripts/` is never written, R2-CX-7); in a child process whose cwd is a SECOND temp directory `D` holding a decoy record with different pins, import the copy by `T/scripts` on `sys.path`; print `RECORD_PATH` resolved and `PENDING`; then the same child over a third temp directory `T2/scripts/` holding the copy and NO record (the no-record default, reached with no binding) | `RECORD_PATH == T/scripts/backlog-status-migration.json` (resolved); `PENDING` equals the fixture record's pins, not the decoy's; for `T2`, `PENDING is EVERY_ROW` prints `yes`; `git status --porcelain scripts/` is unchanged by the case |
| 3.25 | `with no migration record every row is read by today's rule` (in `gen-backlog-page`'s suite) | `bound_pending(EVERY_ROW)` (the no-record state): rows `OPEN ✅ x`, `open ✅ landed`, `BUILT`; then a record binding only the first | `closed` today's value for all three, `state` `None`; then the second and third read strictly (`open`, `None`) |
| 3.26 | `an ask is only ever appended, never reordered` | base asks A then B, both listing row 3 pending with the same pin; heads: A, B, C (C appended); B, A (the same two maps, reordered — equal as Python dicts); A alone; A, B with B's map edited; and, for clause 5, the reordered head with row 3 decided by A's answer | `[]`; the sentence `an ask is only ever appended`; the same sentence; the same sentence; the same sentence, and row 3's departure is NOT accepted as A's answer |
| 3.27 | `landing is judged against the fixed ref, whatever base is given` | `landed_state` with a stub `show`: `LANDING_REF` holds a record and the given base is an older ref without one; neither holds one; only the base holds one; `LANDING_REF` raises | `True`; `False`; `True`; raises (never `False`) |
| 3.28 | `a record holding a non-canonical or doubled ask path is refused` | record texts: `asks` holding both `./docs/asks/x.md` and `docs/asks/x.md` (distinct JSON keys); `asks` holding only `docs\\asks\\x.md`; `decided` naming `./docs/asks/x.md`; all canonical, asks A then B | `ValueError` naming `./docs/asks/x.md`; `ValueError` naming it; `ValueError` naming it; loads, and `list(record["asks"])` is `[A, B]` |
| 3.29 | `an answer from an ask the record does not hold refuses the whole apply` | an existing ask file at `docs/asks/y.md` with two answer lines, not a key of `record["asks"]`; the same ask registered | `ValueError` with the words `not a registered ask`, not `KeyError`, the text and record unchanged; applied |
| 3.30 | `a script that copies a pending row's line is named` | `fixture_collisions` with pending {13: pin of L}, where L holds 🟡, `—`, a `"` and a `\`: a source holding L verbatim; a source holding L inside a double-quoted literal BUILT BY HAND, `'X = "' + L.replace('\\', '\\\\').replace('"', '\\"') + '"'`, never with `json.dumps` (R3-CL-F3); one holding a line numbered 13 that differs from L in one byte; the first source with `record` `None`; then `python3 T/scripts/backlog_status.py --check` in a child over a temp tree `T` (R3-CL-F6: `T/scripts/` holds copies of `backlog_status.py`, `gen-backlog-page.py` and its three imports `page_chrome.py`, `page_markup.py`, `ask_answerer.py`; a fixture `T/docs/backlog.md` holding L; the record pinning it; L copied into `T/scripts/x.py`, `T/scripts/fixtures/y.txt`, `T/scripts/__pycache__/z.pyc` and `T/scripts/vendor/v.js`; the child's environment without `BACKLOG_STATUS_PROBE`) | names the first two files, each with `backlog #13`; names nothing for the third; `[]` (no row is pending); the child exits non-zero, its first line is `backlog: T/docs/backlog.md` (resolved), its output names `scripts/x.py` and `scripts/fixtures/y.txt` and neither `__pycache__` nor `vendor`, and holds no `Traceback` and no `ImportError` |
| 3.31 | `the real landing adapter raises on a missing ref and reads an absent record as none` | `git_show_record` (the REAL adapter, not a stub) in a temp git repository built with `fixture_git` (no inherited `GIT_DIR`): no `origin/master` ref at all; `refs/remotes/origin/master` at a commit with no record; the same ref at a commit holding `scripts/backlog-status-migration.json` | raises, never `None`; `None`; the record's text |

- [ ] **Step 1: Write the failing cases** 3.1–3.24 and 3.26–3.31 in `backlog_status.py` and 3.25 in
  `gen-backlog-page.py`, with no
  binding at either suite's entry (Decision 11; 3.3, 3.10, 3.11, 3.13, 3.16–3.21, 3.25, 3.26 and 3.28–3.30 bind their own pins); move
  both case counts. Run. Expected: FAIL for missing names.
- [ ] **Step 2: Implement.** Add to `.github/workflows/ci.yml`, beside `backlog_status.py --self-test`'s step:
  `python3 scripts/backlog_status.py --check` (every run); `--check --base "origin/$GITHUB_BASE_REF"` and
  `--verify --base "origin/$GITHUB_BASE_REF"` (each `if: github.event_name == 'pull_request'`). With no record on
  either side both print their no-record sentence and exit 0 (Decision 10). Edit `check-explain-wave1.TARGETS` as
  under **Files**.
- [ ] **Step 3: Run** both suites, every suite that reaches `parse` (`goal-tree`, `check-docs`,
  `gen-features-page`, `check-group-claims`, `check-backlog-closure`: unchanged, since with no record every row is
  pending), `check-selftest-counts.py`, `check-fixture-variation.py`, `check-ratchet-contract.py`,
  `python3 scripts/check-shipping-sets.py --map docs/marketplace/components.json`, `python3
  scripts/check-explain-wave1.py --run --require closure-generator,closure-runner`, and `python3
  scripts/backlog_status.py --check` (expected: the no-record
  sentence, exit 0). Expected: PASS.
- [ ] **Step 4: Add 32 mutations** (31 in `backlog_status`, 1 in `gen-backlog-page`), each `expect` the exact case
  title. The original twelve: answers read from the whole file (3.1's); a repeated answer keeps the last (3.2's); an
  answer for a row not pending is applied (3.3's); the old cell is re-normalised instead of kept (3.4's); a worded
  row is rewritten on a second run (3.6's); `verify` skips the closed-reading comparison (3.9's); the pin comparison
  in `apply` removed (3.3's fourth input); the item requirement reads
  only the first reason (3.12's); the shrink clause accepts a larger set (3.13's); `decided` is not checked against
  its ask (3.14's); the record loader keeps the last repeated key (3.15's); a re-run classifies every row (3.16's).
  The eleven new: clause 5's line comparison removed (3.17's); clause 1's frozen check removed (3.18's); `apply`
  calls `migrate_line` with `answered=False` (3.19's); `read_answers` raises on a line not beginning `- backlog`
  (3.20's); `ask_entries` takes its universe from `owner_list` (3.21's); the `sys.modules.setdefault` line removed
  (3.22's); `norm_ask_path` returns its input (3.23's); `RECORD_PATH` resolved from the current directory (3.24's);
  an older ask's answer applied (3.3's); a deleted row's key kept in `pending` (3.11's); `migrate` ignores
  `landed` (3.16's). The five from redesign round 2: clause 6 compares `dict(head["asks"])` with
  `dict(base["asks"])` key by key (order ignored) instead of as a sequence prefix (3.26's); `landed_state`
  consults only the given base, never `LANDING_REF` (3.27's first input); `load_record` skips the canonical-path
  check (3.28's); `apply` drops the registered-ask check, so the lookup raises `KeyError` (3.29's); `--check` does not call
  `fixture_collisions` (3.30's last input). The three from redesign round 3: `J` dropped from `fixture_collisions`, or
  built with the default `ensure_ascii=True` (3.30's hand-built literal: measured on a model in the scratchpad, both
  forms leave it unnamed); `git_show_record` maps any non-zero exit to `None` (3.31's first input: measured on a
  model against a real temp repository, it then returns `None` for the missing ref); with no record, `PENDING` is
  `{}` instead of `EVERY_ROW` (3.24's no-record input). In `gen-backlog-page`: `parse`'s pending test reads
  `num in _BS.PENDING` instead of calling `_BS.is_pending`, so `EVERY_ROW` is not honoured (3.25's first input).
  Pin `scripts/backlog_status.py` at **46** (15 + 31) and `scripts/gen-backlog-page.py` at
  its current pin + 1; sweep `--only scripts/backlog_status.py` (the `gen-backlog-page` manifest does not fit the
  10-minute local budget: its one new entry is killed on a copy, per *Global constraints*, and the full manifest
  runs in CI); `--anchors`.
- [ ] **Step 5: Commit:** `Backlog status facet: a pending set that only shrinks, and an answer applied to its own row (backlog #471)`.

**FAILS IF:** a listed case is red; a mutation survives; `--apply` writes a word on a row that is not pending, that
a newer ask lists, or whose text differs from its recorded pin; `--check` passes a head whose pending set gained a
row, whose departing row is not exactly its answer applied, whose asks were reordered or rewritten, or whose scan scope
(Decision 11) holds a pending row's line verbatim or as a double-quoted literal's body; `--migrate` runs while `LANDING_REF` holds the record, whatever
`--base` says, or reads a ref that does not exist as "not landed"; `--apply` raises anything but its named `ValueError` for an unregistered ask; or any suite other than these two changes its result
in this commit.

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
- Pending set: these two suites bind nothing, now or later. A fixture row numbered like a real pending row is not
  pending, because its line does not match the recorded pin (Decision 11).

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

### Task 5: switch every reader, migrate the clean rows and record the pending set, in ONE commit (slice S2)

**Files:**
- Modify: `docs/backlog.md` (by the script); `scripts/gen-backlog-page.py`, `scripts/check-docs.py`,
  `scripts/gen-features-page.py`, `scripts/goal-tree.py`, `scripts/check-features.py` (its self-test's backlog
  path), `scripts/backlog_status.py` (the probe, `PROBE_DIR`, `--probe-copy`, cases 5.18–5.19), their manifests
  and pins; the self-test FIXTURES of every
  script Step 1's red run names; `scripts/check-fixture-variation.py` (remove
  `backlog_marker_errors.*` as renamed, `needs_owner.row` as changed, `row_fates.text` as changed; add
  `state_shown.*`, `legacy_needs_owner.row`); the prose Step 7 lists. (`check-explain-wave1.TARGETS` moved to Task 3.)
- Create: `scripts/backlog-status-migration.json` (by the script).

**Interfaces:**
- Consumes: Task 3's `--migrate`, `is_pending`, `bound_pending`, and `parse`'s pending branch (landed in Task 3,
  inert until this task's Step 3 writes the record); `backlog_status` as `_BS`.
- Produces:
  - `parse` gains a `pending` field on every row (the value of `_BS.is_pending`), and the **strict probe**
    (`BACKLOG_STATUS_PROBE=DIR` over a migrated scratch copy, `--probe-copy DIR`; stated in full under *The strict
    probe reads a migrated scratch copy* below). It exists only so Step 1's red run sees every suite that the
    refusal will reach, before the record exists; Task 6 makes the refusal unconditional and deletes the probe,
    `PROBE_DIR` and `--probe-copy`. `contradiction_errors` runs over pending rows only;
  - `card`'s `data-state` is `state`, its badge shows it, its text shows `prose`; a pending row's card has
    `data-state` `undecided-closed` or `undecided-open` (today's reading) and an "undecided" badge — not a fifth
    facet value, the absence of one; `build` counts from `state`, pending rows counted apart; **each filter
    button's count is the number of cards `state_shown(filter, card's data-state)` keeps** (R1-CL-L1), so a pending
    closed row counts under `closed` both in the button and in the list;
  - **the page's state filter** (R3-CX-7). A module constant `SHOWN_CLOSED = _BS.CLOSED | {"undecided-closed"}`
    and `state_shown(filter: str, state: str) -> bool` = `filter == "all" or (filter == "closed") == (state in
    SHOWN_CLOSED)`. A module constant `STATE_SHOWN_JS`, a plain string (not part of the page's f-string), built once
    from `SHOWN_CLOSED`: `function stateShown(filter, state){ var closed = <json.dumps(sorted(SHOWN_CLOSED))>.indexOf(state) >= 0; return filter === 'all' || (filter === 'closed') === closed; }`.
    `build` emits it ONCE, between the marker comments `/*stateShown:begin*/` and `/*stateShown:end*/`, BEFORE the
    page's closure; inside `apply` the filter expression becomes `var okS = stateShown(f.state, st);`. (Measured
    by the Phase 6 review: the page script at `scripts/gen-backlog-page.py:2610–2640` is one closure that touches
    `document` on its second statement, so plain `node` cannot load it; the rule is moved out, not run under a
    fake browser.) `"undecided-closed"` leaves `SHOWN_CLOSED` in Task 7;
  - `check-docs.backlog_marker_errors` reports an Item cell that LEADS with ✅ on a row that is not pending;
  - `goal-tree.needs_owner(row) = row["state"] == _BS.NEEDS_YOU` for a non-pending row and
    `legacy_needs_owner(row)` (today's predicate, renamed: the marker not followed by `answered`, on an open row)
    for a pending row; `backlog_status.reasons` calls `legacy_needs_owner`; the `NEEDS_OWNER` constant is kept as
    the marker text `needs_from_backlog` reads for the kind; `needs_from_backlog`: let `p = row["prose"]` (the whole
    Status cell for a pending row) and `i = p.rfind("NEEDS-OWNER")`; if `i >= 0`, kind is `action` when `p[i +
    len("NEEDS-OWNER"):]` starts with `ACTION_SUFFIX`, else `decision`, and the text is what follows the marker (and
    the suffix) with ` —-` stripped; if `i < 0`, kind is `decision` and the text is `p` with ` —-` stripped.
    `settled_in_prose` reads the same tail (the whole `prose` when there is no marker — today's `rfind` of `-1` would
    read only the last character);
  - `goal-tree.row_fates` reads `fate_text(row["prose"])` (the whole cell for a pending row), so a marker that led
    the cell before the facet word still leads it;
  - `gen-features-page`'s open-gap count reads `not row["closed"]` during the window, so a pending row that reads
    closed today is not counted open (R1-CL-M5); Task 7 switches it to `row["state"] != "done"`, when every row has
    a word;
  - no suite binds the pending set (Decision 11); a case that needs pending rows binds its own pins.

| # | Case title (exact) | Script | Trigger → expected |
|---|---|---|---|
| 5.1 | `a card's state is the row's status word` | gen-backlog-page | four rows, one per value → each card's `data-state` equals it, its text is the prose |
| 5.2 | `the open filter shows open, parked and needs-you` | gen-backlog-page | see *Case 5.2's harness* below: `state_shown` and the emitted `stateShown`, run by `node`, over six states × `open`/`closed`/`all` agree with an independent literal; `stateShown(f.state, st)` occurs exactly once after the end marker and `st === f.state` nowhere; with `node` absent from `PATH`, `CANNOT RUN: node` and a failure |
| 5.3 | `the counts on the page are counted from the status word` | gen-backlog-page | 2 open, 1 parked, 1 needs-you, 3 done → the built page's counts say so; at a second input with different numbers and one pending row that reads closed today → that row counted under the `closed` button and in the closed list, never under `open` |
| 5.4 | `the item cell no longer carries a state` | gen-backlog-page | Item `🟡 **T**` with status `done` → card drawn closed, severity still `med` |
| 5.5 | `a tick leading an item cell is refused` | check-docs | Item `✅ (was 🟡) **T**`; Item `🟡 **T** ✅ later` → error naming the row; none |
| 5.6 | `a feature's open gaps are the rows that are not done` | gen-features-page | rows `open`, `parked`, `needs-you`, `done` under one feature → three counted open; adding a pending row that reads closed today (fixture pins) → still three |
| 5.7 | `a row whose status is needs-you waits on the owner` | goal-tree | `needs-you — pick A or B` → listed, its text `pick A or B` |
| 5.8 | `an open row that only mentions the owner marker does not wait` | goal-tree | `open — NEEDS-OWNER pick A` and `open NEEDS-OWNER answered` → neither listed |
| 5.9 | `a done or parked row never waits on the owner` | goal-tree | `done NEEDS-OWNER pick`, `parked NEEDS-OWNER pick` → neither listed |
| 5.10 | `a needs-you row's kind and text come from its marker when it has one` | goal-tree | `needs-you NEEDS-OWNER-ACTION — run X`; `needs-you NEEDS-OWNER — pick A`; `needs-you — pick A` → `action` `run X`; `decision` `pick A`; `decision` `pick A`; no item's text contains `NEEDS-OWNER` |
| 5.11 | `needs-you rows are listed at two inputs` | goal-tree | a backlog with one such row, and with three → one, three, in row order |
| 5.12 | `a fate marker is read after the status word` | goal-tree | `done **SUPERSEDED by backlog #9**`; `done ✅ **WITHDRAWN**`; `done — once **SUPERSEDED** was proposed` (not leading, no ✅) → superseded → backlog #9; withdrawn; None |
| 5.13 | `settled prose is read from the whole prose when there is no marker` | goal-tree | `settled_in_prose("pick A — DECIDED 12-01")` → a flag; `settled_in_prose("pick A")` → None |
| 5.14 | `a pending row's card shows today's reading and says it is undecided` | gen-backlog-page | a pending row that reads closed today and a pending row that reads open (fixture pending set) → `data-state` `undecided-closed` and `undecided-open`, neither of the four; each carries the badge; a worded row carries no badge |
| 5.15 | `the leading-tick refusal spares a pending row and no other` | check-docs | the same row, Item `✅ (was 🟡) **T**`, pending and not → no error; error naming the row |
| 5.16 | `a pending row waits on the owner by its marker` | goal-tree | a pending row `OPEN — NEEDS-OWNER pick A` (fixture pins) → listed, its text `pick A` (R1-CL-L4: only the pending half is asserted; the non-pending half is case 6.3's refusal) |
| 5.18 | `the probe replaces only the no-record default, and an explicit binding wins` | backlog_status | a child over a temp tree with NO record and `BACKLOG_STATUS_PROBE` set to a fixture copy `D` whose record pins row 8 (legacy `OPEN x`) and whose text holds row 7 `BUILT x` (legacy, unpinned): `PROBE_DIR == D` and `gen-backlog-page.BACKLOG == D/docs/backlog.md` (both resolved); with no binding, row 8 reads pending and row 7 raises `ShapeError` naming `backlog #7`; inside `bound_pending({7: pin of row 7})` row 7 reads pending; inside `bound_pending(EVERY_ROW)` row 7 reads by today's rule; then the same child with a record at `T/scripts/` pinning only row 7 → `PENDING` is that record's, not `D`'s (R3-CL-F2) |
| 5.19 | `the probe copy is written outside the repository and nowhere else` | backlog_status | `--probe-copy D` in a child over a temp tree `T` (no record) whose backlog holds a clean row and a pending row; then `--probe-copy T/inside` | `D/docs/backlog.md` gives the clean row its word and keeps the pending row byte-identical; `D`'s record pins the pending row; `T/docs/backlog.md` is byte-identical and no `T/scripts/backlog-status-migration.json` exists; the second exits non-zero naming the path and writes nothing |
| 5.17 | `goal-tree and the page parser share one backlog_status` | goal-tree | `_sibling("gen-backlog-page")` called twice → both copies' `_BS` and goal-tree's own `_BS` are `sys.modules["backlog_status"]`; inside `bound_pending({7: pin of L})`, the second copy's `parse` reads line L as pending (R1-CL-H1) |

**Case 5.2's harness** (run while folding against a model page; the build reproduces it inside the suite with the
real `build` output in place of `page()`):

```python
import json, re, shutil, subprocess
CLOSED = frozenset({"done"})
SHOWN_CLOSED = CLOSED | {"undecided-closed"}
STATE_SHOWN_JS = (
    "function stateShown(filter, state){ var closed = %s.indexOf(state) >= 0; "
    "return filter === 'all' || (filter === 'closed') === closed; }" % json.dumps(sorted(SHOWN_CLOSED)))
def state_shown(filter_, state):
    return filter_ == "all" or (filter_ == "closed") == (state in SHOWN_CLOSED)
def page(js=STATE_SHOWN_JS, call="stateShown(f.state, st)"):   # a model of build's output
    return ("<script>/*stateShown:begin*/" + js + "/*stateShown:end*/\n"
            "(function(){ var f = {state:'open'}; var items = [].slice.call(document.querySelectorAll('.item'));"
            " function apply(){ items.forEach(function(it){ var st = it.dataset.state; var okS = " + call + "; }); }"
            " apply(); })();</script>")
VALUES = ("open", "parked", "needs-you", "done", "undecided-open", "undecided-closed")   # independent literal
FILTERS = ("open", "closed", "all")
LITERAL = {(f, s): (f == "all") or (f == "open") != (s in ("done", "undecided-closed")) for f in FILTERS for s in VALUES}
def case_5_2(html, py=state_shown):
    if shutil.which("node") is None:
        return ["CANNOT RUN: node"]
    pairs = re.findall(r"/\*stateShown:begin\*/(.*?)/\*stateShown:end\*/", html, re.S)
    if len(pairs) != 1:
        return [f"{len(pairs)} marker pairs, want 1"]
    driver = pairs[0] + "\nconsole.log(JSON.stringify(%s.map(function(p){ return stateShown(p[0], p[1]); })));" % (
        json.dumps([[f, s] for f in FILTERS for s in VALUES]))
    run = subprocess.run(["node", "-e", driver], capture_output=True, text=True)
    if run.returncode != 0:
        return [f"node failed: {run.stderr.strip()[:200]}"]
    js = json.loads(run.stdout)
    want = [LITERAL[(f, s)] for f in FILTERS for s in VALUES]
    errs = []
    if js != want: errs.append("node differs from the literal")
    if [py(f, s) for f in FILTERS for s in VALUES] != want: errs.append("state_shown differs from the literal")
    if html.split("/*stateShown:end*/", 1)[1].count("stateShown(f.state, st)") != 1: errs.append("call site not exactly once")
    if "st === f.state" in html: errs.append("old expression present")
    return errs
```

Run while folding the redesign round 1 (node v20.18.2; the harness above, verbatim, with six calls appended): the
model page → `[]`; `state_shown` treating `parked` as closed → `state_shown differs from the literal`;
`STATE_SHOWN_JS` built from a literal `["done","parked","undecided-closed"]` → `node differs from the literal`; the
call reverted to `st === f.state` → `call site not exactly once`, `old expression present`; a `stateShown` that does
not parse → `node failed: [eval]:1 … SyntaxError: Unexpected token ';'` (a red, not a traceback; R1-CL-L6); the call
written with swapped arguments `stateShown(st, f.state)` → `call site not exactly once`. **CI has `node`:** the `verify` job, which runs `check-selftest-counts.py` and so this suite, has
`actions/setup-node@v4` with `node-version: '22'` (`.github/workflows/ci.yml:102–108`), and so does the
`mutation-sweep` job (`:1649–1651`); no setup step is added. **BOUND, written beside the case:** the function is
executed; its one call site is asserted as text, not executed. A call written any other way — swapped arguments
included — is a false red, never a false green (R1-CL-L6). The explain suite's browser cases, not this one, see the
page run.

**The strict probe reads a migrated scratch copy, so there is one gate and no groups** (R3-CL-F1, replacing
redesign round 2's two groups). Before the record exists every real row is legacy, so a probe that refused legacy
rows over the REAL file would turn every case that opens it red at every step. Instead the probe points every reader
at a copy that has already been migrated, outside the repository:

1. `python3 scripts/backlog_status.py --probe-copy DIR` reads the working tree's `docs/backlog.md`, runs the pure
   `migrate(text, None, landed=False)`, and writes `DIR/docs/backlog.md` (the migrated text) and
   `DIR/backlog-status-migration.json` (the record). It refuses a `DIR` that is not absolute or that lies inside
   the repository, and it writes nothing else: neither the working file nor `RECORD_PATH` (case 5.19). It then
   re-reads the copy under `bound_pending(the copy's pending)` and compares its counts, as `--migrate --write` does.
2. `BACKLOG_STATUS_PROBE=DIR` in the environment is honoured in exactly two modules, read once at import:
   - **`backlog_status`**: when there is NO record at `RECORD_PATH`, `PENDING` is `DIR`'s record's pins instead of
     `EVERY_ROW` (the no-record default, and nothing else, is replaced: with a record on disk the probe does not
     change `PENDING`; an explicit `bound_pending(...)`, `EVERY_ROW` included, always wins; R3-CL-F2, case 5.18).
     It also exports `PROBE_DIR` (the path, or `None`). A `DIR` with no record raises at import.
   - **`gen-backlog-page`**: when `_BS.PROBE_DIR` is set, `BACKLOG = _BS.PROBE_DIR / "docs/backlog.md"`, and `parse`
     raises `ShapeError` on a non-pending row whose first token is outside the four, exactly as Task 6 will
     (R1-CL-H3).
   Every other real-file reader reaches the file through `gen-backlog-page.BACKLOG` and so follows it (one rule,
   one place): this task changes `gen-features-page.backlog_rows` to read `backlog_page().BACKLOG` instead of
   `DOCS / "backlog.md"` (`scripts/gen-features-page.py:872`), and `check-features`' self-test to read
   the `BACKLOG` of the module its `_TAGS` loader returns instead of its own `BACKLOG` (`scripts/check-features.py:915`, the loader at
   `:399–410`). Re-run `grep -n "backlog.md\|BACKLOG.read_text\|backlog_rows()" scripts/*.py` at the build commit;
   a self-test that opens the file by any other path is moved onto `gen-backlog-page.BACKLOG` in this task and
   named in the commit message.
3. Every child process a case spawns (3.22, 3.24, 3.30, 5.19) runs with `BACKLOG_STATUS_PROBE` removed from its
   environment, so the child reads the world its case built; 5.18's child sets it to the case's own fixture copy.

**BOUND, stated:** the probe repoints the TEXT only. A case that reads the repository's git history of
`docs/backlog.md` (`attach_history`) still reads history whose rows are legacy; if such a case is red under the
probe, that is a STOP reported with its output, never excused or edited to pass. The copy is today's file migrated,
so the probe run is a measurement of the readers against the post-migration file before the real migration.

- [ ] **Step 1: Write the failing cases** 5.1–5.19 in their scripts, with no binding at any suite's entry
  (5.3, 5.6 and 5.14–5.17 bind their own fixture pins; 5.18 and 5.19 build their own worlds in a child); delete the `status_closed` cases that
  assert a non-pending row's reading, and the marker-rule cases of `goal-tree` that the facet replaces (`an open
  row marked NEEDS-OWNER waits on the owner` and its siblings), each with its mutations; keep those that now
  describe `legacy_needs_owner`; move each docstring count. Run each suite. Expected: FAIL. Then implement the strict
  probe and `--probe-copy`, run `python3 scripts/backlog_status.py --probe-copy "$P"` with `P` a fresh directory
  under the scratchpad (never inside the repository), and run the self-test of EVERY script in
  `scripts/check-selftest-counts.py`'s list with `BACKLOG_STATUS_PROBE="$P"` in the environment (without it there is
  no record yet, every row is pending and nothing would go red: the probe is what makes the red run complete,
  R1-CL-H3); write down each red case. That list is the measurement the *INFERRED* line above could not give; put it
  in the commit message.
- [ ] **Step 2: Implement** the reader changes above, and repair each red fixture by giving its rows a facet word
  that says what the fixture meant (a row the case treats as closed gets `done`), until EVERY registered self-test
  is green under `BACKLOG_STATUS_PROBE="$P"` (re-make `$P` with `--probe-copy` after any edit to `docs/backlog.md`).
  A case that reads the real file is not edited: it reads the migrated copy and is green when the readers are
  right. A case asserting the OLD reading of state for a non-pending row (a ✅ in the prose closes a row) is deleted
  with its mutation in this step, never left red. Nothing is asserted about runs WITHOUT the probe at this step;
  that is Step 5's gate, after the real migration.
- [ ] **Step 3: Migrate the real file.** `git merge origin/master`; then `python3 scripts/backlog_status.py
  --migrate --write`. It writes `docs/backlog.md` and the record and re-reads both (Decision 8); a non-zero exit is
  a STOP — report it, never edit to make it pass. Record the printed per-value counts and pending count for the
  commit message; they equal the counts `--probe-copy` printed when it is re-run on the merged tree (the same pure
  `migrate`), and a difference is a STOP. From here on nothing runs under the probe; Steps 4 and 5 run WITHOUT it,
  under the real record this step wrote.
- [ ] **Step 4: Verify on the real file**, each a command with its expected output: `python3
  scripts/gen-backlog-page.py` exits 0; a one-off `python3 -c` over `parse` (under the real record) prints no
  non-pending row whose `state` is `None`; `python3 scripts/backlog_status.py --self-test` passes; `python3
  scripts/backlog_status.py --check` exits 0 and prints no `fixture_collisions` line (no script copies a pending
  row, R2-CX-4); `python3 scripts/backlog_status.py --verify --base origin/master`
  exits 0 and names no row; `git diff --stat` shows only `docs/backlog.md`, the record and this task's
  files; `python3 scripts/goal-tree.py --snapshot --print`'s NEEDS YOU section lists exactly the rows whose status
  is `needs-you` plus the pending rows `legacy_needs_owner` selects (cross-check by eye with `grep -c "| needs-you "
  docs/backlog.md`; the grep is not the gate).
- [ ] **Step 5: Run every registered self-test**, `python3 scripts/check-docs.py`, `python3 scripts/check-test-counts.py`,
  `python3 scripts/check-fixture-variation.py`, `python3 scripts/check-shipping-sets.py --map
  docs/marketplace/components.json`, `python3 scripts/check-shipping-sets.py --closure
  docs/marketplace/shipping-sets.json`, `python3 scripts/check-explain-wave1.py --run --require
  closure-generator,closure-runner`. Expected: PASS.
- [ ] **Step 6: Mutations (19: gen-backlog-page 6 + check-docs 2 + gen-features-page 2 + goal-tree 7 +
  backlog_status 2)**, each
  `expect` the exact case title: gen-backlog-page — `data-state` written from
  `closed` (5.1's), `state_shown` treats `parked` as closed (5.2's), `STATE_SHOWN_JS` built from a literal
  `["done","parked","undecided-closed"]` instead of `SHOWN_CLOSED` (5.2's), the call inside `apply` reverts to `st
  === f.state` (5.2's), counts read `sev` (5.3's), the badge is drawn for a worded row (5.14's); check-docs — the
  leading test becomes a contains test (5.5's), the exemption spares every row (5.15's); gen-features-page —
  `needs-you` counted closed (5.6's), the open-gap count reads `state != "done"` during the window (5.6's second
  input); goal-tree — `needs_owner` falls back to the marker (5.8's), `needs_owner`
  returns `row["state"] != "open"` (5.9's: a `parked` row then waits), the kind ignores the marker (5.10's),
  `needs_from_backlog` returns the first match only (5.11's), `row_fates` reads `status` instead of `prose`
  (5.12's), the marker is ignored for a pending row (5.16's), goal-tree loads `backlog_status` by path instead of importing it
  (5.17's); backlog_status — the probe's pins override an explicit binding (5.18's), `--probe-copy` writes the
  record to `RECORD_PATH` instead of `DIR` (5.19's). (`gen-backlog-page`'s own import is held by case 3.22, whose suite is `backlog_status`'s; a mutation of
  `gen-backlog-page` runs `gen-backlog-page`'s suite, so it is not manifested — a stated bound.) Remove every entry anchored in deleted code, counting
  them (at `0e5ca1eb0` nine lines of `scripts/mutations/goal-tree.json` mention `needs_owner` or `NEEDS-OWNER`;
  re-count entries at the build commit). Re-pin each script by count. The `gen-backlog-page` manifest's full sweep
  does not fit locally (measured 12-12: 67.8 minutes): kill the new entries by the worktree procedure under
  *Global constraints* and leave the full sweep to CI. `--anchors`.
- [ ] **Step 7: Rewrite the prose, in the same commit.** The convention grep, broadened (run at `adbac7b58`):
  `grep -rnE "✅" docs/backlog.md docs/process-checklists.md docs/dev-process.md docs/portable-practices.md
  CONTEXT.md AGENTS.md .claude/skills .agents/skills .claude/commands | grep -iE "backlog|clos|\(was"`, then
  `grep -rniE "NEEDS-OWNER answered|row closed" .agents/skills`. Its instruction hits at `adbac7b58`, each to be
  rewritten: `docs/backlog.md:16-17` (the preamble: "On close, replace the marker with ✅ … `✅ (was 🔴)`" →
  the rule once, naming the four values and `scripts/backlog_status.py`, and saying that a row listed in the
  record's `pending` keeps its old form until the owner answers it); `docs/dev-process.md:157` (the
  `check-backlog-closure` row: "lacks `✅`" → "whose status is not `done`"); `docs/process-checklists.md:1187` (the
  same row's long form); `.agents/skills/needs-you/SKILL.md:60-64` (an answered ask's row gets `NEEDS-OWNER
  answered` or is closed → its status word changes from `needs-you` to the answer's state). Hits that only
  DESCRIBE a ✅ elsewhere (`CONTEXT.md:129` merged PRs, `.claude/commands/goal-tree.md:47` the goal tree's own
  glyphs, `docs/portable-practices.md:667`, `.agents/skills/shared/explainer-delivery.md:67`,
  `docs/process-checklists.md:336`, `:854`) are not instructions and stay. `check-backlog-closure`'s warning text
  says `done`, not ✅. Excluded: frozen `docs/dashboard-entries.md` and review records.
- [ ] **Step 8: Commit nothing until Steps 1–7 are green; then ONE commit.**

**FAILS IF:** `gen-backlog-page.py` refuses the real file or a non-pending real row reads `state is None`; or
`--verify --base origin/master` reports a violation; or an Item cell of a non-pending row in `docs/backlog.md` leads
with ✅; or the goal tree lists a row whose status is not `needs-you` and that is not a pending row
`legacy_needs_owner` selects, or omits one that is; or any registered self-test is red under
`BACKLOG_STATUS_PROBE` over a fresh `--probe-copy` at the end of Step 2; or any registered self-test, or a real-file
run of Step 4, is red WITHOUT the probe after Step 3; or `--probe-copy` writes inside the repository; or the
migration's counts differ from the probe copy's; or a listed case is red.

---

### Task 6: the parser refuses anything else outside the pending set (slice S2, after the migration)

**Files:**
- Modify: `scripts/gen-backlog-page.py` (the refusal; the probe's `BACKLOG` rebinding and refusal switch deleted),
  `scripts/backlog_status.py` (the probe read, `PROBE_DIR`, `--probe-copy` and cases 5.18–5.19 deleted),
  `scripts/mutations/gen-backlog-page.json`, `scripts/mutations/backlog_status.json`,
  `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Produces: `ShapeError` for a NON-PENDING row whose Status cell's first token is not in `_BS.STATUSES`, the message
  naming `backlog #N`, the token found (or `nothing`) and the four values read from `_BS.STATUSES` at call time;
  `state` is never `None` outside the pending set. The pending test runs before the word test (Decision 6). The
  refusal is now unconditional, so Task 5's strict probe is deleted: the `BACKLOG_STATUS_PROBE` read, `PROBE_DIR`,
  `--probe-copy`, cases 5.18 and 5.19 and their two mutations (the copy it read is no longer needed: the real file
  is migrated).
- No case binds at the suite's entry (Decision 11); 6.10 and 6.11 bind their own pins.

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
| 6.10 | `a pending row is read by today's rule whatever its first token` | `OPEN ✅ x` pending; the same not pending; `open ✅ x` pending; the same not pending | closed, `state` `None`; refused; closed, `state` `None`; `open`, not closed |
| 6.11 | `the pending set is read at each call, and a fixture row is not a pending row by its number` | rebind `_BS.PENDING` between two calls on the same text; then a temp record holding `pending {"13": <row_pin of line L>}`, loaded with `load_record` and bound with `bound_pending`, where L is a long `OPEN ✅ y` line numbered 13: parse L, and parse a different fixture line numbered 13, `open ✅ x` (R1-CL-M4). The first of the two is the collision Decision 11 names: a fixture holding L byte for byte IS read as pending — that is the bound, and case 3.30's `fixture_collisions` is what refuses such a fixture in `--check` (R2-CX-4) | the two calls read the row differently; L reads by today's rule (closed, `state` `None`); the fixture line reads strictly: `state` `open`, not closed |

- [ ] **Step 1: Write the failing cases** 6.1–6.11; delete cases 5.18 and 5.19 with their two mutations; move both
  docstring counts. Run. Expected: FAIL.
- [ ] **Step 2: Implement.**
- [ ] **Step 3: Run** every registered self-test; `python3 scripts/gen-backlog-page.py` on the real file exits 0 (it
  was migrated in Task 5); `python3 scripts/backlog_status.py --check`. Expected: PASS.
- [ ] **Step 4: Mutations (9)** in `scripts/mutations/gen-backlog-page.json`, each `expect` the exact case title:
  the membership test accepts any word (6.2's); the token is lower-cased before the test (6.3's); an empty token
  defaults to `open` (6.4's); `closed` also true for `parked` (6.7's); the message and membership use a literal
  tuple instead of `_BS.STATUSES` (6.8's: the rebind then has no effect and both assertions fail); the pending test
  removed (6.10's); the pending test moved after the word test (6.10's third input); `PENDING` captured at import
  (6.11's first input); `is_pending` tests the number only, not the pin (6.11's second input: the fixture line then
  reads closed). The second replaces round 1's proposed "a suite's entry binding removed", since no suite binds
  (Decision 11). Re-pin `gen-backlog-page` by count and `backlog_status.py` at **46** (48 − 2); kill the new
  entries by the worktree procedure; `--anchors`.
- [ ] **Step 5: Immediately before the S2 branch goes to CI**, `git merge origin/master`, then `python3
  scripts/backlog_status.py --migrate --write --base origin/master` (master has no record yet, so the run is
  allowed; with the record present it classifies only the rows that arrived
  without a word: a clean one gets its word, any other joins `pending`), then `python3 scripts/backlog_status.py
  --check` and Task 5 Step 4. Repeat until a merge brings no new row. No owner step.
- [ ] **Step 6: Commit:** `Backlog status facet: the parser reads one of four words and refuses anything else (backlog #471)`.

**FAILS IF:** `parse` returns a non-pending row whose `state` is not in `STATUSES`; or a pending row is read by the
word test; or any registered self-test is red; or `grep -rnE "BACKLOG_STATUS_PROBE|PROBE_DIR|probe-copy" scripts/`
prints anything.

---

### Task 7: no page shows a different state; the one-time code is deleted; the row closes (slice S3)

**Precondition, checked first:** `load_record("scripts/backlog-status-migration.json")["pending"] == []`. If any row
is still pending, STOP: this task does not start, and the S2a ask's stop condition (*Slices*) governs.

**Files:**
- Modify: `scripts/backlog_status.py` — delete the classifier (`WORD_MAP`, `first_word`, `classify`, `reasons`,
  `classify_rows`, `EVERY_ROW`), `owner_entry`, `owner_list`, `counts`, `row_lines`, `row_pin`, `ask_text`,
  `ask_entries`, `write_ask`, `--owner-list`, `read_answers`, `answered_rows`, `norm_ask_path`, `migrate_line`,
  `migrate`, `apply`, `verify`, `pending_errors`, `load_record`, `RECORD_PATH`, `PENDING`, `is_pending`,
  `bound_pending`, `LANDING_REF`, `landed_state`, `git_show_record`, `fixture_collisions`, the `sys.modules.setdefault` line, and their CLI flags (`--probe-identity` included); keep the vocabulary and
  `scripts/backlog-status-migration.json` as history. Its manifest and pin.
- Modify: `.github/workflows/ci.yml` — remove Task 3's three steps.
- Modify: `scripts/gen-backlog-page.py` — remove the pending branch of `parse`, `status_closed` (:1483),
  `OPEN_MARKS` (:1480), the SEVERITY `"✅"` entry (:114), the `was` key and `contradiction_errors` (:1823), the
  `undecided-*` card states and `"undecided-closed"` from `SHOWN_CLOSED`; `scripts/goal-tree.py` — remove
  `legacy_needs_owner` and its pending branch; `scripts/check-docs.py` — remove the pending exemption;
  `scripts/gen-features-page.py` — the open-gap count becomes `row["state"] != "done"` (R1-CL-M5); the `pending`
  row field. Cases 3.25, 5.14–5.17, 6.10 and 6.11 go with their mutations. Each script re-pinned by count.
- Modify: `scripts/check-fixture-variation.py` (the deleted functions' keys); `CONTEXT.md`; `docs/backlog.md`
  (backlog #471's own row to `done`); `docs/roadmap-to-launch.md` if it names the row.

**Interfaces:**
- Consumes: every reader in the inventory table above.
- Produces: `backlog_status.readers_agree(text: str, readers=READERS) -> list[str]` and `READERS`, a table of six
  entries `(name, project, expected)`: `project(text)` is the reader's own answer keyed by row number;
  `expected(rows)` is what the row states, over the reader's UNIVERSE. `readers_agree` first parses `text` with
  `parse`, passing `unread`; a raised `ShapeError` or a non-empty `unread` returns `["CANNOT RUN: <why>"]` — never
  `[]`. Then for each entry, over the union of both key sets, one sentence per row: `outside its universe` (the
  reader returned a row it must not), `missing` (it must return the row and did not), or `wrong value` (both
  present, they differ). The six:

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
| 7.1 | `every reader reports the state the row states` | see *Case 7.1's harness* below: a five-row fixture (one per value, plus an `open` row with no area); the real `READERS`; then 17 stubs: for each of the six entries a DROP stub and an OUTSIDE stub, and for each entry but `needs_from_backlog` (which reports presence only, so it has no value to get wrong) a WRONG stub (R1-CX-7) | `[]` for the real table; for each stub, a sentence beginning `<that reader>: backlog #<that row> missing` (DROP), `… outside its universe` (OUTSIDE) or `… wrong value` (WRONG) |
| 7.2 | `the real backlog's readers agree, and an unreadable one is not agreement` | `readers_agree` over `docs/backlog.md` in the working tree; and over a text holding a row `blocked x` | `[]`; one sentence beginning `CANNOT RUN` |
| 7.3 | `the prose that names the four values names exactly those four` | the value list in `docs/backlog.md`'s preamble and `CONTEXT.md`'s entry, each read by a marker line | equal to `STATUSES` |
| 7.4 | `the one-time code is gone` | `hasattr(module, name)` for each name deleted above (the classifier, `owner_entry`, `owner_list`, `counts`, `row_lines`, `row_pin`, `ask_text`, `ask_entries`, `write_ask`, `read_answers`, `answered_rows`, `norm_ask_path`, `migrate_line`, `migrate`, `apply`, `verify`, `pending_errors`, `load_record`, `RECORD_PATH`, `PENDING`, `is_pending`, `bound_pending`, `LANDING_REF`, `landed_state`, `git_show_record`, `fixture_collisions`, `legacy_needs_owner`, `status_closed`, `OPEN_MARKS`, `contradiction_errors`); an AST walk of `scripts/*.py` for a call to any of them; `grep` of `.github/workflows/ci.yml` for `backlog_status.py --check` and `--verify` | none |

**Case 7.1's harness** (executable as written: run while folding the redesign round 1 with stand-in readers, the
build uses the real six; `skip` is the harness's own way of applying each mutation, R1-CX-7):

```python
class ShapeError(Exception): pass
VALUES = ("open", "parked", "needs-you", "done")            # independent literal
FIXTURE = [(1, "open", "x"), (2, "parked", None), (3, "needs-you", "x"), (4, "done", "x"), (5, "open", None)]
TEXT = "\n".join(f"| {n} | T{n} | {s} prose | {a or ''} |" for n, s, a in FIXTURE)
def parse(text, unread):                                     # stand-in for gen-backlog-page.parse
    out = []
    for line in text.split("\n"):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        tok = (c[2].split() or [""])[0]
        if tok not in VALUES: raise ShapeError(f"backlog #{c[0]}: first word {tok!r}")
        out.append({"num": int(c[0]), "state": tok, "area": c[3] or None})
    return out
def readers_agree(text, readers, parse=parse, skip=()):
    try:
        unread = []
        rows = parse(text, unread)
    except ShapeError as e:
        return [f"CANNOT RUN: {e}"] if "refused" not in skip else []
    if unread:
        return [f"CANNOT RUN: unread line {unread[0]!r}"]
    out = []
    for name, project, expected in readers:
        got = project(text)
        want = got if "self" in skip else expected(rows)
        for k in sorted(set(got) | set(want)):
            if k not in want:
                if "outside" not in skip: out.append(f"{name}: backlog #{k} outside its universe")
            elif k not in got:
                if "missing" not in skip: out.append(f"{name}: backlog #{k} missing")
            elif got[k] != want[k]:
                if "wrong" not in skip: out.append(f"{name}: backlog #{k} wrong value {got[k]!r}, the row states {want[k]!r}")
    return out
R = lambda t: parse(t, [])
# (name, stand-in projection, expected over the universe, DROP row, OUTSIDE row and value, WRONG row and value or None)
TABLE = [
    ("cards",       lambda t: {r["num"]: r["state"] for r in R(t)},
                    lambda rows: {r["num"]: r["state"] for r in rows},                     1, (99, "open"), (1, "done")),
    ("closure",     lambda t: {r["num"]: r["state"] == "done" for r in R(t)},
                    lambda rows: {r["num"]: r["state"] == "done" for r in rows},           1, (99, False), (1, True)),
    ("group-claims", lambda t: {r["num"]: r["state"] != "done" for r in R(t)},
                    lambda rows: {r["num"]: r["state"] != "done" for r in rows},           1, (99, True), (1, False)),
    ("closed_rows", lambda t: {r["num"]: r["state"] == "done" for r in R(t)},
                    lambda rows: {r["num"]: r["state"] == "done" for r in rows},           4, (99, False), (4, False)),
    ("needs_from_backlog", lambda t: {r["num"]: True for r in R(t) if r["state"] == "needs-you"},
                    lambda rows: {r["num"]: True for r in rows if r["state"] == "needs-you"}, 3, (1, True), None),
    ("features",    lambda t: {r["num"]: r["state"] != "done" for r in R(t) if r["area"]},
                    lambda rows: {r["num"]: r["state"] != "done" for r in rows if r["area"]}, 1, (5, True), (1, False)),
]
READERS = [(n, p, e) for n, p, e, *_ in TABLE]
def stub(i, kind):
    n, p, e, drop, outside, wrong = TABLE[i]
    def q(t):
        g = dict(p(t))
        if kind == "DROP": g.pop(drop)
        elif kind == "OUTSIDE": g[outside[0]] = outside[1]
        else: g[wrong[0]] = wrong[1]
        return g
    rs = list(READERS); rs[i] = (n, q, e); return rs, n, {"DROP": drop, "OUTSIDE": outside[0], "WRONG": wrong and wrong[0]}[kind]
STUBS = [(i, k) for i in range(6) for k in ("DROP", "OUTSIDE", "WRONG") if not (k == "WRONG" and TABLE[i][5] is None)]
WORD = {"DROP": "missing", "OUTSIDE": "outside its universe", "WRONG": "wrong value"}
def case_7_1(skip=()):
    errs = []
    if readers_agree(TEXT, READERS, skip=skip) != []: errs.append("real table not []")
    for i, k in STUBS:
        rs, name, row = stub(i, k)
        got = readers_agree(TEXT, rs, skip=skip)
        if not any(s.startswith(f"{name}: backlog #{row} {WORD[k]}") for s in got): errs.append(f"{k} {name} #{row} not named")
    return errs
def case_7_2(skip=()):
    return readers_agree(TEXT + "\n| 6 | T6 | blocked x |  |", READERS, skip=skip)
```

Run while folding the redesign round 1 (`python3 -I`, the block above plus five `print` calls): 17 stubs; the real
table → `[]`, and case 7.2's second input (`| 6 | T6 | blocked x |  |` appended) → `["CANNOT RUN: backlog #6: first
word 'blocked'"]`. Each of the five mutations, applied through `skip`: comparing a reader with itself → 17 of 17
stubs not named; skipping `missing` → the 6 DROP stubs not named; skipping `outside its universe` → the 6 OUTSIDE
stubs not named; skipping `wrong value` → the 5 WRONG stubs not named; a refused file returning `[]` → case 7.2's
second input reads `[]`. Every mutation is killed.

- [ ] **Step 1: Check the precondition**; write the failing cases; move the count. Run. Expected: 7.1, 7.3, 7.4 FAIL.
- [ ] **Step 2: Implement** `readers_agree` and `READERS`; delete the one-time code and the pending machinery
  listed under *Files*, with their cases (1.3–1.15, 2.1–2.12, 3.1–3.31, 5.14–5.17, 6.10, 6.11: 13 + 12 + 31 + 4 + 2
  = 62) and their mutations;
  write the `CONTEXT.md` entry (*status facet*: the four words, defined in `scripts/backlog_status.py`; *needs-you*
  the facet value vs the goal tree's NEEDS YOU section).
- [ ] **Step 3: Run** every registered self-test, `python3 scripts/check-docs.py`, `python3 scripts/check-anchors.py`,
  `python3 scripts/check-ratchet-contract.py`, `python3 scripts/check-fixture-variation.py`, `python3
  scripts/check-shipping-sets.py --map docs/marketplace/components.json`. Expected: PASS.
- [ ] **Step 4: Mutations (5)**, each `expect` the exact case title: `readers_agree` compares a reader with itself
  (7.1's); it skips rows a reader does not return (7.1's, the DROP stubs); it ignores rows a reader returns outside
  its universe (7.1's, the OUTSIDE stubs); it ignores a differing value (7.1's, the WRONG stubs); a refused file
  returns `[]` (7.2's: its second input then reads `[]`). Pin `backlog_status.py` at **7** (Task 6's 46, less the
  44 entries anchored in the deleted code — Task 1's six for 1.3–1.15, Task 2's seven, Task 3's thirty-one — plus
  these 5: 46 − 44 + 5 = 7; Task 1's two vocabulary entries stay). Re-pin
  `gen-backlog-page`, `goal-tree` and `check-docs` by count; sweep `--only`; `--anchors`.
- [ ] **Step 5: Close the row**: backlog #471's status becomes `done` with the PR numbers; tick the roadmap.
- [ ] **Step 6: Commit:** `Backlog status facet: every reader agrees with the row; the one-time code is deleted (backlog #471)`.

**FAILS IF:** the precondition does not hold and the task started; or `readers_agree` over the real backlog is
non-empty; or a deleted name is still callable; or ci.yml still runs `backlog_status.py --check`.

---

## Open questions — forks the spec did not settle

Each has the plan's working answer, so building is blocked on none of them. Each is for the reviewers and, where it
changes what the owner is asked, the owner. None is decided silently. **Questions 1 and 2 are shown at the top of the
S2a ask** (Task 2's `ask_text`). They say that the map and the severity rule were already applied to the clean rows,
and that a changed answer is an ordinary edit of worded rows. **Question 5 gates S2's merge: S2 is a HOLD until the
owner confirms it** (R1-CL-L3), because it is a departure from the approved spec, which only the owner can make.
Question 6 does not gate: its working answer is the strict parser's own consequence.

Settled earlier and removed:
- Whether a proposal may be applied: no. Every listed row is answered on its own line (Decision 3).
- Who is a needs-you candidate: `goal-tree.needs_owner`.
- What the count pin pins: `--verify` on the record-creating PR, a CI step (Decision 8). This also settles the
  Phase 6 review's point that "where CI sees it" had been asserted of a one-off command.
- Whether every answer must be valid at one commit: no. Rows are settled one answer at a time (Decision 6).

1. **The word map.** Spec §4 says "map the first word to a value" and gives no map. Decision 2's map decides which
   rows are clean.
   - With PENDING and FILED read as `open`, the owner list is 90 rows (measured at `adbac7b58`).
   - Reading BUILT (16 rows) as `done` would shorten the list. Reading PENDING (50 rows) as unmapped would
     lengthen it.
   - A step that skipped a leading ISO date would give 9 of the 12 no-word rows a word.
   - Under design (c), the map is applied to the 820 clean rows at S2, before this question is answered. A changed
     map is an edit of worded rows, made by a PR the owner can read.
2. **What replaces the removed Item ✅.** The spec says the tick is removed, and not what stands in its place.
   - Working answer: the severity it recorded (Decision 7).
   - The 10 rows with no single recorded severity are the owner's, by an `item` answer, and stay pending until
     answered.
   - Alternatives: keep `(was 🟡)` as text; drop severity on done rows.
3. **Whether "a later ✅ contradicts the first word" also covers the reverse**, that is, a done word on a row that
   reads open today (2 rows). Working answer: yes, listed under its own reason.
4. **Is `parked` shown as open?** Spec §4 says the filter treats `open`, `parked` and `needs-you` as not closed. It
   does not say whether the page also offers a filter per value. Working answer: the three buttons stay, and the
   badge shows the value. A pending row is filtered by today's reading (`undecided-open` / `undecided-closed`,
   Task 5) and carries an "undecided" badge.
5. **Design (c) departs from three sentences of the approved spec §4** (R1-CL-M7), quoted:
   - "**The owner decides, at row 2's build,** every row the rule cannot settle" — under design (c) the owner
     decides AFTER S2 lands, row by row, by ask and `--apply`;
   - "The Item cell's `✅` is removed; the state is the facet." — under design (c) a pending row keeps its Item ✅
     (and its whole legacy cell) until its answer is applied;
   - "**Falsifiers:** after migration the parser refuses any first word outside the four" — under design (c) the
     parser refuses outside the pending set only, and reads a pending row by today's rule until it is answered.
   All three hold again when the pending set is empty (Task 7's precondition), and not before. **One confirmation
   covers all three:** the owner confirms that "after migration" and "at row 2's build" may mean "once the pending
   set is empty", with the window in between bounded by the stop condition under *Slices*. S2 is a HOLD until the
   owner confirms; if the owner declines, the plan returns to design (a) of the architecture review (all answers
   before S2 merges).
6. **Who may write `needs-you` on a new row after the migration.**
   - The map never yields `needs-you`. The owner's answers are its only source among the migrated rows.
   - After S2 merges, a new row without one of the four words is REFUSED by the parser in its own PR's CI, and
     `--migrate` refuses to run once master holds the record (Task 3, R1-CX-9). So a new row never joins `pending`:
     its filer writes its word, and a filer who needs the owner writes `needs-you`.
   - Working answer: a filer may write `needs-you` directly on a new row. The facet word states the row's state, and
     the goal tree lists it. The marker form stays readable only on pending rows.
   - Whether an agent may write `needs-you` without the owner's word is the owner's to confirm. It may need a
     sentence in `docs/backlog.md`'s preamble (Task 5 Step 7).
7. **When the facet gets its name in `CONTEXT.md`.** Working answer: Task 7, as written. The Phase 6 review notes
   that this is three slices after the code starts using the word, while "Status" there already means something
   else. Moving the entry into Task 5's prose step is the alternative, and costs one paragraph.
8. **A pending row cannot be edited by ordinary work, including to close it.** This is new with design (c), and
   listed so that it is decided on purpose.
   - Working answer: a pending row's bytes are frozen (Decision 10, clause 1, R1-CX-2). A PR that closes the work a
     pending row describes leaves the row as it is and says so in its description; the next ask carries that as
     context (`status_head` plus the coordinator's note), and the owner's answer (`done`) settles it.
   - Why not let ordinary work edit it: an edited pending row could not be told apart from a hand-written word
     that skipped the owner (R1-CL-M2), and its answer would never apply.

## Self-review

- **Spec coverage.**
  - Four closed values, the first word, prose after: Tasks 1, 5, 6.
  - Migration rule (strip, map, prepend, keep verbatim): Tasks 1, 3.
  - The owner decides the unmapped, the contradicted and every needs-you, with no default: Tasks 2, 3 (one row per
    answer, `apply`).
  - Item ✅ removed: Tasks 3, 5.
  - Parser refuses: Task 6, outside the pending set. That it refuses nothing inside the set is Open question 5,
    which gates S2's merge.
  - Counts pinned where CI sees them: Task 3's `--verify` step, case 3.9, Decision 8.
  - The pending set only shrinks, and every departure is its answer applied: Task 3's `--check` steps, cases 3.13,
    3.17, 3.18, 3.26 (asks only appended), Decision 10.
  - Filter semantics: Task 5, case 5.2.
  - Goal tree predicate (12-02 spec): Task 5.
  - No page differs: Task 7.
  - Normaliser and pending machinery deleted once the set is empty (architecture review, decision A, and the 12-13
    Phase 6 review): Task 7.
- **Reader order.** Every row of the inventory names the task that switches it, and each switch sits in or before
  the commit that changes its input (Decision 6).
- **Fixture row numbers.** No suite binds the pending set at its entry: membership is pin-matched, so a fixture
  line numbered like a real pending row is not pending (Decision 11, case 6.11). Only the cases that need pending
  rows bind their own pins.
- **Every commit green.** The parser's pending branch lands in Task 3 with the code that reads it, inert with no
  record (case 3.25); Task 5's red run uses the strict probe over a migrated scratch copy, so the gate under it is
  every self-test green and nothing in the repository is migrated before Step 3; Task 6 removes the probe
  (R1-CL-H2, R1-CL-H3, R3-CL-F1).
- **Gap, stated.** The generated pages on disk (`docs/explainers/*.html`) are rebuilt by `regen-pages.py`. Task 7
  case 7.2 checks the readers' functions, not the HTML files a browser has open. A stale built page is backlog work
  for the page pipeline, not for this row.
- **Types.**
  - Each name below is defined in one task's Interfaces and used under the same name later: `state` and `prose`
    and `pending` (row keys); `STATUSES`, `CLOSED`, `NEEDS_YOU`, `reasons`, `owner_entry`, `owner_list`,
    `row_lines`, `row_pin`, `ask_text`, `ask_entries`, `write_ask`, `RECORD_PATH`, `PENDING`, `EVERY_ROW`,
    `is_pending`, `bound_pending`, `classify_rows`, `load_record`, `norm_ask_path`, `answered_rows`,
    `read_answers`, `migrate_line`, `migrate`, `apply`, `verify`, `pending_errors`, `LANDING_REF`, `landed_state`,
    `git_show_record`, `fixture_collisions`, `state_shown`, `SHOWN_CLOSED`,
    `STATE_SHOWN_JS`, `BACKLOG_STATUS_PROBE`, `PROBE_DIR`, `--probe-copy`, `legacy_needs_owner`, `readers_agree`,
    `READERS`.
- **Numbers.**
  - Every count in *What was measured* was computed at `adbac7b58`, except the self-test totals and the pins,
    which are `0e5ca1eb0`'s (`scripts/` identical).
  - Pins after removals are written as "count, do not estimate", because the number of entries anchored in deleted
    code was not measured.
  - The totals below are sums of the cases and entries this plan lists.

| Total | Sum | Value |
|---|---|---|
| New cases | 15 (T1) + 12 (T2) + 31 (T3: 30 in `backlog_status`, 1 in `gen-backlog-page`) + 4 (T4) + 19 (T5) + 11 (T6) + 4 (T7) | **96** |
| New mutations | 8 (T1) + 7 (T2) + 32 (T3: 31 + 1) + 2 (T4) + 19 (T5: 6 + 2 + 2 + 7 + 2) + 9 (T6) + 5 (T7) | **82** |
| `backlog_status.py` pin after Task 1 | 8 | **8** |
| … after Task 2 | 8 + 7 | **15** |
| … after Task 3 | 15 + 31 | **46** |
| … after Task 5 | 46 + 2 (5.18, 5.19) | **48** |
| … after Task 6 | 48 − 2 (the probe's) | **46** |
| … after Task 7 | 46 − (6 (T1, 1.3–1.15) + 7 (T2) + 31 (T3)) + 5 (T7) | **7** |
| Cases deleted in Task 6 | 2 (5.18, 5.19) | **2** |
| Cases deleted in Task 7 | 13 (1.3–1.15) + 12 (2.1–2.12) + 30 (3.1–3.24, 3.26–3.31) + 1 (3.25) + 4 (5.14–5.17) + 2 (6.10, 6.11) | **62** |

  The Phase 6 review's change list gives 54 new mutations and 14 for Task 5. Before redesign round 1 this plan
  counted 55 and 15 (R3-CX-7 names three mutations for case 5.2 where the change list counted one). Redesign round 1
  adds 17: Task 2 +1 (`row_lines`' duplicate), Task 3 +12 (eleven in `backlog_status` for the one gate, the answer
  rules, identity, paths and landed-record refusal, one in `gen-backlog-page` for the no-record default), Task 5 +2
  (the window's open-gap count, goal-tree's import), Task 6 +1 (`is_pending` by number only), Task 7 +1 (the WRONG
  stubs): 55 + 1 + 12 + 2 + 1 + 1 = 72. Redesign round 2 adds 5, all in Task 3's `backlog_status` (asks reordered,
  landing judged against `LANDING_REF`, the canonical-path check, the registered-ask check, the fixture-collision
  scan): 72 + 5 = 77, with five new cases 3.26–3.30 (88 + 5 = 93). Redesign round 3 adds 5: Task 3 +3 in
  `backlog_status` (the escaped form `J` dropped or ASCII-escaped, any non-zero `git` exit read as no record, the
  no-record default `{}`; Task 3's `gen-backlog-page` mutation is restated, not added) and Task 5 +2 in
  `backlog_status` (the probe overriding a binding, `--probe-copy` writing the record in the repository): 77 + 5 =
  82, with three new cases 3.31, 5.18, 5.19 (93 + 3 = 96).
