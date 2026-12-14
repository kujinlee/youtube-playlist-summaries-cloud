# Backlog status facet Implementation Plan

> **Anchor:** `comprehensibility-suite` — **ADR:** 0010, 0016
> **Goal:** Each status and explainer page answers one question under one design, so the project can be understood from its pages.

**Status:** 🟠 current — DRAFT plan, written 2026-12-13 at `0e5ca1eb0` from backlog #471 and the approved specs
named below. Not yet reviewed. Slice S2 cannot start until the owner answers the ask slice S1 writes.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan
> task-by-task (a NEW subagent per task, fold and review round). Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every backlog row states its state as the first word of its `Status` cell, one of four closed values,
and every page and check reads that word and nothing else.

**Architecture:** One new module, `scripts/backlog_status.py`, holds the four values and the one-time migration
tooling (classifier, owner-decides list, ask writer, migration). `scripts/gen-backlog-page.py`'s `parse` stays the
ONE row parser: it reads the facet into a new `state` key, derives `closed` from it, and refuses a row whose first
word is not one of the four. Every other reader either already goes through `parse` (and inherits the change) or is
switched to it. After the migration lands the classifier and its word map are deleted (architecture review of
2026-11-02, decision A: normalisation is a one-time migration step, not a permanent parse).

**Tech stack:** Python 3 standard library only; each script's own `--self-test` and case helper; mutation manifests
under `scripts/mutations/`.

**Spec (governs; not re-litigated here):**
- `docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md` §4 (the facet, the migration rule, the
  falsifiers) and §10 Q1;
- `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` (the three things called needs-you; the
  goal tree's predicate becomes `status: needs-you` when backlog #471 lands);
- `docs/reviews/architecture-review-2026-11-02-spec-status-facet.md` (the spec carries rules and falsifiers, the
  build carries counts).
- ADRs it stands on, none re-opened: `docs/adr/0010-documents-declare-their-anchor.md` (the anchor above) and
  `docs/adr/0016-names-live-in-one-node-tree.md` (the anchor names a node of `docs/features.md`).

**The row's FAILS IF (backlog #471), each mapped to the task that carries it:**

| The row says it fails if | Carried by |
|---|---|
| a row carries a facet value no registry declares and the parser accepts it | Task 4 (cases 4.2, 4.3; mutations there) |
| a fifth facet appears | already refused today by `TABLE_SCHEMAS` (an unknown header) and `kind_mark` (an unknown `⟦…⟧` field); Task 4 case 4.9 pins both next to the new refusal so the three are read together |
| any page shows an item's state that differs from the backlog row's `status` | Task 7 (case 7.1 over every reader; Task 5 and Task 6 switch the readers) |

---

## What was measured

Every number here was computed at commit `0e5ca1eb0` (branch `plan-471-status`, based on `origin/master`) by
running a throwaway classifier over the real `docs/backlog.md` through `gen-backlog-page.parse`. The classifier
used the word map of Decision 2 below. **These counts are a snapshot: the backlog gains rows on most merges, so
Task 2 and Task 3 re-run the measurement at their own commit and never copy a number from this table.**

| Measured at `0e5ca1eb0` | Count |
|---|---|
| rows `parse` returns (907 in `Items`, 3 in `Found during testing (2026-06-19/20)`) | 910 |
| rows that read CLOSED today (`status_closed`) | 365 |
| rows whose Item cell leads with ✅ (`sev == "done"`) | 360 |
| rows the word map settles with no owner reason: `open` 513, `done` 309, `parked` 3 | 825 |
| rows on the owner-decides list | 85 |
| — first word not in the map (31 read closed today, 25 read open) | 56 |
| — first word maps to `open` or `parked` but the row carries a ✅ (all 25 read closed today) | 25 |
| — first word maps to `done` but the row reads open today (backlog #822, backlog #845) | 2 |
| — an open row carrying `NEEDS-OWNER`, no other reason (backlog #2, backlog #384) | 2 |
| open rows carrying a `NEEDS-OWNER` marker, any reason (backlog #2, #86, #306, #307, #384) | 5 |
| rows carrying the marker anywhere, open or closed | 9 |
| rows for which `goal-tree.needs_owner` is true today | 0 |
| rows whose `Status` already begins with an exact lowercase value (all ten say `open`) | 10 |
| rows with an empty `Status` cell | 0 |
| rows with no first word at all after stripping (counted inside the 56) | 12 |

First words, most frequent first (910 rows): OPEN 368, CLOSED 136, FILED 121, DONE 90, FIXED 68, PENDING 50,
BUILT 16, no word 12, MERGED 9, PARTLY 6, RESOLVED 5, SHIPPED 3, SPEC 2, HALF 2, FIX 2, DEFERRED 2, and one each of
ADOPTED, SCOPE, FUNCTION, NARROWED, BLOCKED, TIER, REOPENED, OWNER, SUPERSEDED, DECIDED, PARKED, X, MOOT, S,
REVIEW, BUILD, REAP, WAIT.

Item cells (910 rows): 360 lead with ✅; of those, 350 read `✅ (was <one severity glyph>)`, 2 carry other
`(was …)` text (backlog #231, backlog #335), 8 carry no `(was`. 38 Item cells hold a ✅ after their first
character; 19 of those do not lead with one.

Self-test totals at `0e5ca1eb0`: `gen-backlog-page.py` 265, `goal-tree.py` 784, `check-backlog-closure.py` 20,
`check-docs.py` 22, `check-group-claims.py` 31. Mutation pins in `scripts/mutations/expected_mutations.py`:
`gen-backlog-page.py` 90, `goal-tree.py` 756, `gen-features-page.py` 99, `check-group-claims.py` 12,
`check-backlog-closure.py` 6, `check-docs.py` 5.

**INFERRED, not measured:** fixture rows inside `scripts/*.py` self-tests that the new refusal will break. A static
count of lines shaped like a table row with a status cell found 135 lines in 13 files (`gen-backlog-page.py` 52,
`check-features.py` 18, `batch-ci.py` 14, `goal-tree.py` 8, `check-reference-namespace.py` 7,
`check-plan-leak.py` 7, `check-docs.py` 7, `gen-features-page.py` 5, `check-spend-log.py` 5,
`check-backlog-closure.py` 5, `mkt_seed_repo.py` 3, `check-group-claims.py` 3, `check-closing-table.py` 1). That
is a grep, not a run: which of them reach `parse` is found by Task 4 Step 1's red run, which is the measurement.

---

## Every reader of the Status column or the Item cell's ✅

Listed so that Task 7's cross-reader case has a closed set to walk. "Via `parse`" means the script calls
`gen-backlog-page.parse` and reads the row dict; it inherits `closed` and gains `state`.

| File : symbol | What it reads today | After this plan |
|---|---|---|
| `scripts/gen-backlog-page.py` : `SEVERITY` | `✅` → `"done"` as a severity | the `✅` entry removed (Task 5) |
| `scripts/gen-backlog-page.py` : `OPEN_MARKS`, `status_closed` | ✅ and open marks inside the Status prose, or `sev == "done"` | deleted (Task 4); `closed` is `state == "done"` |
| `scripts/gen-backlog-page.py` : `parse` | builds `sev`, `was`, `status`, `closed` | adds `state`; refuses an unknown or missing first word (Task 4) |
| `scripts/gen-backlog-page.py` : `contradiction_errors` | rows not closed whose Item leads ✅ | deleted with its cases (Task 5): the Item cell no longer states a state |
| `scripts/gen-backlog-page.py` : `card` | `sev = "done" if r["closed"]`, `data-state="closed\|open"` | `data-state` is the facet value; the badge shows it (Task 5) |
| `scripts/gen-backlog-page.py` : `build` | `open_rows` / `closed_rows` / `by_sev` | counted from `state` (Task 5) |
| `scripts/gen-backlog-page.py` : filter buttons `data-k="state"` | `open` / `closed` / `all` | unchanged buttons; `open` shows `open`, `parked`, `needs-you` (spec §4) (Task 5) |
| `scripts/goal-tree.py` : `NEEDS_OWNER`, `needs_owner` | marker in the Status prose not followed by `answered` | `row["state"] == "needs-you"` (Task 6) |
| `scripts/goal-tree.py` : `settled_in_prose`, `needs_from_backlog` | the text after the last marker | read the prose after the facet word (Task 6) |
| `scripts/goal-tree.py` : `closed_rows` | via `parse`, `r["closed"]` | inherits |
| `scripts/check-backlog-closure.py` : `ROW`, `CLOSED_MARKER`, `row_markers` | its OWN reader: the Item cell's first character | calls `parse`, reads `state` (Task 5) |
| `scripts/check-docs.py` : `backlog_marker_errors`, `check_backlog_closed_markers` | ✅ in Status with a bare severity leading the Item | inverted: a ✅ leading an Item cell is the error (Task 5) |
| `scripts/check-docs.py` : `backlog_shape_errors` | row shape only | unchanged; listed because it walks the same rows |
| `scripts/check-group-claims.py` : `load_rows` | its OWN reader: open iff no ✅ in the last cell | calls `parse`, open iff `state != "done"` (Task 6) |
| `scripts/gen-features-page.py` (`closed`, `sev`, `was` at its row readers) | via `parse` | `was` no longer exists; reads `sev` and `state` (Task 5) |
| `scripts/gen-goals-page.py`, `check-features.py`, `check-page-types.py`, `regen-pages.py`, `brief-compose.py`, `check-publishability.py`, `check-shipping-sets.py`, `check-reference-namespace.py`, `check-review-recorded.py`, `check-goal-status.py`, `ci-capacity.py` | via `parse` (or a fixture row passed to it) | inherit; their fixtures gain a facet word (Task 4) |
| `scripts/batch-ci.py` | merges backlog row LINES as text | INFERRED agnostic; Task 4 Step 1's red run confirms or refutes |
| `docs/backlog.md` preamble (the lines stating the `✅ (was 🔴)` convention) | prose | rewritten (Task 5) |
| `.claude/skills/` and `docs/process-checklists.md` text telling a writer to mark a row closed with ✅ | prose | Task 5 Step 7 greps and rewrites each |

---

## Decisions

1. **The vocabulary is defined ONCE**, in `scripts/backlog_status.py`: `STATUSES = ("open", "parked", "needs-you",
   "done")` and `CLOSED = frozenset({"done"})`. Every other script imports it. Places that would otherwise state
   it, and what each does instead:
   - `gen-backlog-page.parse` — imports `STATUSES`; its refusal message is built from it;
   - the page's filter and badge — iterate `STATUSES`;
   - `goal-tree.needs_owner` — compares with `backlog_status.NEEDS_YOU` (a name for `"needs-you"`, defined beside
     the tuple), never the literal;
   - the migration and the ask writer — import it;
   - `docs/backlog.md`'s preamble and `CONTEXT.md` — prose that NAMES the four; Task 7 case 7.3 reads each and
     compares the words found with `STATUSES`, so prose cannot drift from the tuple.
   Case 1.2 enforces it: an AST walk of every `scripts/*.py` except `backlog_status.py` finds no tuple, list, set
   or frozenset literal holding all four words. **A fifth VALUE is refused** by the parser (case 4.2) and by an
   identity case (1.1) comparing `STATUSES` with an independent literal, so adding one is a visible two-place edit.
2. **The one-time word map** (the spec gives the rule and no map; see Open question 1). Case-insensitive, after
   stripping: `open` ← OPEN, FILED, PENDING, REOPENED; `done` ← CLOSED, DONE, FIXED, MERGED, RESOLVED, SHIPPED;
   `parked` ← PARKED, DEFERRED; `needs-you` ← nothing (every needs-you row is the owner's, spec §4). Every other
   first word, and no word, is UNMAPPED and goes to the owner.
3. **No default, anywhere.** The ask shows a PROPOSED value per row (what the row reads as today), and the
   migration REFUSES to run unless every owner-list row at its own commit has an explicit answer line. A proposal
   the owner has not confirmed is never applied (Open question 3).
4. **`parse` returns the facet as `state`**; the raw cell stays `status` (its prose is still shown). `closed` stays
   as a derived key (`state in CLOSED`) because eleven scripts read it. `status_closed` is deleted, not kept as a
   fallback: a fallback is a second reader of state.
5. **The exact token.** The facet is the cell's first whitespace-delimited token, compared exactly (lowercase, no
   emphasis, no glyph, no trailing punctuation). `Open`, `**open**`, `open:` and `done.` are refused, each naming
   the row and the four values.
6. **Slice S2 makes both data edits in ONE pass** (the facet word prepended, the Item cell's ✅ removed), because
   `docs/backlog.md` is a shared ledger most merges append to: two whole-file rewrites are two rounds of conflicts.
   The readers that go red the moment the ✅ leaves (`check-docs.backlog_marker_errors`,
   `check-backlog-closure.row_markers`, `contradiction_errors`, the `sev == "done"` readers) therefore move in S2
   as well. See *Deviation from the brief* under Slices.
7. **What replaces a removed Item ✅** (Open question 2; this is the plan's proposal): `✅ (was 🟡) **Title**`
   becomes `🟡 **Title**` — the severity the row had. The 10 leading-✅ cells with no single-glyph `(was …)` and
   the 19 cells whose only ✅ is not leading are listed on the ask; a ✅ that is not the cell's first character is
   prose and is left alone.
8. **The pinned counts** (spec §4: a test pins the per-value counts computed on the build commit). The live file
   changes on most merges, so a pin over the live file would redden unrelated PRs. The pin is over the MIGRATION:
   `scripts/backlog-status-migration.json` records the commit the migration read, the per-value counts it wrote
   and every owner-decided row with its value; case 3.9 re-derives the counts from `git show <commit>:docs/backlog.md`
   plus the recorded answers and compares. It fails if the record and the rule disagree (Open question 6).

## Global constraints

- **`docs/backlog.md` is not edited by slice S1.** S1's diff holds no line of it; Task 2 Step 5 checks with
  `git diff --stat origin/master -- docs/backlog.md` printing nothing.
- **The old cell is kept verbatim** after the prepended value (spec §4). The migration changes a Status cell only
  by inserting `<value> ` at its start, and an Item cell only by Decision 7. Case 3.4 asserts it byte for byte.
- **Never a bare number sign** in prose, a commit subject or a case name: `backlog #N`, `PR #N`.
- **A mutation is a two-file edit**: a task that edits a manifested script edits `scripts/mutations/<script>.json`
  and its pin in `scripts/mutations/expected_mutations.py`, then runs the all-manifest anchor resolve.
- **Local mutation runs are `--only <script>`** and stay under the 10-minute local refusal; a manifest that does
  not fit goes to CI on a draft PR. No brief passes `--allow-long-local`.
- **A new self-test is registered** in `scripts/check-selftest-counts.py` and gets a step in
  `.github/workflows/ci.yml`; `scripts/check-ratchet-contract.py` must pass (a caller, or a `NO-CALLER:` sentence).
- **Each docstring's `--self-test  # N cases` moves in the step that adds the cases.**
- **The shared ledgers** (`docs/backlog.md` rows other than the migration itself, `expected_mutations.py`,
  `scripts/sweep-growth.jsonl`) are the coordinator's at landing.
- **No agent waits on CI.** A builder reports and stops; the coordinator polls.

## Slices

| Slice | Tasks | Branch | Mergeable alone because |
|---|---|---|---|
| S1 the list | 1, 2 | `status-s1-classify` | a new module nothing imports yet, and one new file under `docs/asks/`; `docs/backlog.md` and every reader are untouched |
| ⛔ OWNER GATE | — | — | the owner answers the ask (`## Answer`, one line per listed row). Nothing in S2 starts before it |
| S2 the migration | 3, 4, 5 | `status-s2-migrate` | data and parser change together: after it every row carries a value, the parser refuses anything else, the Item ✅ is gone and every reader that read it reads the facet |
| S3 the remaining readers | 6, 7 | `status-s3-readers` | reads only what S2 produced: goal tree and group claims switch, the cross-reader case lands, the one-time classifier is deleted, the row closes |

**Deviation from the brief, stated so it is not silent.** The brief's split puts `check-backlog-closure` in its
third slice. Here it moves into S2, with `check-docs.backlog_marker_errors` and the page's own `closed` readers,
because S2 removes the Item cell's ✅ and each of those reads exactly that character: S2 could not be green without
them. S3 keeps the page filter's semantics check, `goal-tree.needs_owner` and the cross-reader falsifier. The
alternative (leave the ✅ in place until S3) keeps the brief's reader list intact and costs a second whole-file
rewrite of the shared ledger; the coordinator may choose it by moving Task 5 into S3 and Decision 7's edit with it.

Tasks 1 then 2. Task 3 (the migration function) and Task 4 (the parser) touch disjoint files and may run in
parallel; Task 5 follows both. Tasks 6 and 7 follow S2's merge; Task 6's two scripts are disjoint from Task 7's.

**S2 must land in one sitting.** Between the migration's run and the merge, every other PR that adds a backlog
row adds one without a facet word, which the new parser refuses. Task 5 Step 8 therefore re-runs the migration on
the merged tree immediately before the push (it is idempotent, case 3.6), and the coordinator lands S2 through
`batch-ci.py` with nothing else touching `docs/backlog.md` in that batch.

## Review focus

Inputs the row implies and its FAILS IF does not name. Each has a case in the task that owns the code.

1. **A row added between the ask and the migration.** Its first word may be unmapped and it has no answer line.
   Expected: the migration refuses, naming the row, and writes nothing (case 3.3) — never a silent default.
2. **A Status cell that already begins with a value** (10 rows today say `open`; all future rows will). Expected:
   the migration leaves it exactly as it is when the value equals its decided value, and refuses when it differs
   (cases 3.5, 3.6), so a re-run cannot produce `open open …`.
3. **A near-miss token**: `Open`, `**done**`, `done.`, `needs you`, `needs-you:`, `closed`. Expected: each refused,
   the message naming the row and the four values (case 4.3). `closed` is the likeliest slip, since the page's
   filter says "closed".
4. **An answer line that names a row twice, a value outside the four, or a row not on the list.** Expected: the
   last line for a row wins and the earlier one is reported; an unknown value refuses; a line for an unlisted row
   is applied (the owner may overrule the map) and reported (case 3.2).
5. **A Status cell holding a pipe inside code or a `(was …)` parenthetical holding a nested parenthesis.**
   Expected: the classifier reads the cell `parse` returns, never its own split, and the strip stops at the
   matching parenthesis (cases 1.6, 1.7).
6. **A row in the second table** (`Found during testing`, three columns). Expected: classified, migrated and
   refused by the same rule; counted in the same pin (cases 1.9, 4.6).

---

### Task 1: the vocabulary and the one-time classifier

**Files:**
- Create: `scripts/backlog_status.py`, `scripts/mutations/backlog_status.json`
- Modify: `scripts/mutations/expected_mutations.py`, `scripts/check-selftest-counts.py`, `.github/workflows/ci.yml`

**Interfaces:**
- Consumes: `gen-backlog-page.parse(lines, unread=None)` (loaded by path, as `goal-tree._sibling` does), for the
  row dicts' `num`, `status`, `sev`, `closed`, `section`.
- Produces:
  - `STATUSES: tuple[str, ...] = ("open", "parked", "needs-you", "done")`; `NEEDS_YOU = "needs-you"`;
    `CLOSED: frozenset[str] = frozenset({"done"})`;
  - `WORD_MAP: dict[str, str]` — Decision 2's map, keys upper case. ONE-TIME: deleted in Task 7;
  - `first_word(cell: str) -> str` — PURE. Strips leading characters that are not letters or digits (glyphs,
    emphasis, white space), then any leading `(was …)` or `(filed …)` parenthetical up to its MATCHING closing
    parenthesis, repeatedly, and returns the first run of `[A-Za-z][A-Za-z'-]*`, or `""`;
  - `classify(cell: str) -> str | None` — `WORD_MAP.get(first_word(cell).upper())`;
  - `Row = dict` as `parse` returns it; `reasons(row: Row) -> list[str]` — PURE, the owner reasons that apply, in
    this fixed order, from the closed set `REASONS = ("unmapped", "contradicted-by-tick", "done-word-reads-open",
    "needs-you-candidate")`:
    `unmapped` when `classify` is `None`; `contradicted-by-tick` when it maps to `open` or `parked` and (`"✅"` is
    in the Status cell or `sev == "done"`); `done-word-reads-open` when it maps to `done` and the row does not
    read closed today; `needs-you-candidate` when the Status cell holds `NEEDS-OWNER` and the row does not read
    closed today. A row with an empty list is CLEAN.

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 1.1 | `the four values are these four, in this order` | `STATUSES` against the independent literal `("open", "parked", "needs-you", "done")`; `CLOSED` against `{"done"}`; `NEEDS_YOU in STATUSES` | equal; equal; true |
| 1.2 | `no other script states the four values` | AST walk of every `scripts/*.py` but this one, at two inputs: the real tree, and a temp tree holding one file with `("open", "parked", "needs-you", "done")` | none found; that file named |
| 1.3 | `every mapped word maps to one of the four` | `set(WORD_MAP.values()) <= set(STATUSES)`; no key maps to `needs-you` | true; true |
| 1.4 | `the first word is read past glyphs and emphasis` | `🟡 **OPEN** — x`, `✅ CLOSED 2026-10-01`, `*filed* 11-02` | `OPEN`, `CLOSED`, `filed` |
| 1.5 | `a leading was or filed parenthetical is skipped` | `(was OPEN) DONE — x`, `🟢 (filed 11-02) **PARKED**` | `DONE`, `PARKED` |
| 1.6 | `the skip stops at the matching parenthesis` | `(was OPEN (see PR 12)) FIXED`; `(was OPEN FIXED` (never closed) | `FIXED`; `""` |
| 1.7 | `a parenthetical that is not was or filed is not skipped` | `(partly) DONE` | `partly` |
| 1.8 | `a cell with no word has none` | `""`, `✅`, `— 2026` | `""` each |
| 1.9 | `the map is read without regard to case, in both tables` | rows `Open`, `fixed`, `Deferred`, `BUILT` in the six-column table and one `pending` in the three-column table, through `parse` | `open`, `done`, `parked`, `None`, `open` |
| 1.10 | `an unmapped first word is the owner's` | Status `BUILT 12-01`, open | `["unmapped"]` |
| 1.11 | `an open word beside a tick is the owner's` | Status `OPEN ✅ landed`; Status `OPEN`, Item `✅ (was 🟡) …`; Status `OPEN`, Item `🟡 …` | `["contradicted-by-tick"]` twice; `[]` |
| 1.12 | `a done word on a row that reads open is the owner's` | Status `🟢 fixed on branch, ⏳ not merged` (reads open today) | `["done-word-reads-open"]` |
| 1.13 | `an open row carrying the owner marker is a candidate, a closed one is not` | open row with `NEEDS-OWNER`; the same text on a row that reads closed | `["needs-you-candidate"]`; no such reason |
| 1.14 | `reasons stack in a fixed order` | Status `BUILT — NEEDS-OWNER`, open | `["unmapped", "needs-you-candidate"]` |

- [ ] **Step 1: Write the failing cases** 1.1–1.14 in a new `scripts/backlog_status.py` holding only the suite, a
  `case(name, got, want=True)` helper as in `check-group-claims.py`, a docstring line `--self-test  # 14 cases`
  (or the helper-call count written), and a `main` that runs it. Run `python3 scripts/backlog_status.py
  --self-test`. Expected: FAIL, each for a missing name.
- [ ] **Step 2: Implement** the names above. No file is written and `docs/backlog.md` is not opened by any case.
- [ ] **Step 3: Run** the suite. Expected: all pass. Register the script in `scripts/check-selftest-counts.py` and
  add a `ci.yml` step beside `check-group-claims`'s; run `python3 scripts/check-selftest-counts.py` and
  `python3 scripts/check-ratchet-contract.py`. Expected: PASS.
- [ ] **Step 4: Add 7 mutations** in `scripts/mutations/backlog_status.json`, each `expect` the exact case title:

| name | edit | expect |
|---|---|---|
| a fifth value is added | `"done")` → `"done", "blocked")` in `STATUSES` | `the four values are these four, in this order` |
| a word maps to needs-you | add `"WAIT": "needs-you"` to `WORD_MAP` | `every mapped word maps to one of the four` |
| the parenthetical skip is removed | the skip loop's condition → `False` | `a leading was or filed parenthetical is skipped` |
| the skip stops at the first closing parenthesis | depth counting → first `)` | `the skip stops at the matching parenthesis` |
| the tick is not read from the Item cell | drop `or row["sev"] == "done"` | `an open word beside a tick is the owner's` |
| a closed row is a candidate | drop the not-closed condition of `needs-you-candidate` | `an open row carrying the owner marker is a candidate, a closed one is not` |
| an unmapped word defaults to open | `classify` returns `"open"` for a miss | `an unmapped first word is the owner's` |

  Pin `scripts/backlog_status.py` at **7** in `expected_mutations.py`; run `python3 scripts/check-plan-code.py
  --mutate . --only scripts/backlog_status.py`; run the all-manifest anchor resolve.
- [ ] **Step 5: Commit:** `Backlog status facet: the four values in one place, and the one-time classifier (backlog #471)`.

**FAILS IF:** `python3 scripts/backlog_status.py --self-test` reports a red case, or a mutation above survives.

---

### Task 2: the owner-decides list, written as an ask

**Files:**
- Modify: `scripts/backlog_status.py`, `scripts/mutations/backlog_status.json`, `scripts/mutations/expected_mutations.py`
- Create: `docs/asks/<date of the run>-backlog-status-facet.md` (by running the script, never by hand)

**Interfaces:**
- Consumes: Task 1's `classify`, `reasons`, `REASONS`, `STATUSES`; `scripts/check-ask-store.py`'s rules (a `# `
  question, `**Decide:**` with at least two `- ` options and at most one `[recommended]`, an answer only after the
  exact line `## Answer`, at most 64 KiB, no bare number sign, an optional `decision: backlog #N` line); the
  format in `.claude/skills/needs-you/SKILL.md`.
- Produces:
  - `owner_list(rows: list[Row]) -> list[dict]` — PURE. One dict per row with a non-empty `reasons`: `num`,
    `reasons`, `first_word`, `proposed` (`"done"` if the row reads closed today, else `"open"`; a row whose
    reasons include `needs-you-candidate` proposes `"needs-you"`), `status_head` (the cell's first 80 characters,
    pipes and backticks neutralised), `item_note` (Decision 7's cases: `""`, `tick-without-single-severity`,
    `tick-not-leading`). Sorted by first reason in `REASONS` order, then `num`;
  - `counts(rows) -> dict` — PURE: `rows`, `clean` per value, `owner` per first reason, `candidates`;
  - `ask_text(rows, commit: str) -> str` — PURE. The ask: a question, the measured counts with `measured at
    <commit>`, the word map, `decision: backlog #471`, a `**Decide:**` block (`- confirm every proposed value
    [recommended]`, `- answer row by row`, `- change the word map and re-run`), then one table per reason with
    the rows, and the answer grammar: after `## Answer`, one line per row, `- backlog #N: <value>`, or the single
    line `- all proposed` followed by only the rows that differ;
  - `--owner-list [--write PATH]` — reads `docs/backlog.md` in the working tree and `git rev-parse --short HEAD`,
    prints `counts` and, with `--write`, writes `ask_text` to PATH. Refuses if PATH exists (an ask only grows) or
    if the text would exceed 64 KiB, in which case it prints the size and stops.

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 2.1 | `a clean row is not on the list` | rows `OPEN`, `DONE ✅`, `PARKED` | `owner_list` empty; `counts` clean `open` 1, `done` 1, `parked` 1 |
| 2.2 | `each reason puts its row on the list with a proposal` | one row per reason (1.10–1.13's rows) | four entries; proposals `open`, `done`, `open`, `needs-you` |
| 2.3 | `the list is grouped by first reason then row number` | six rows out of order across two reasons | the order named |
| 2.4 | `the counts add up to the rows read` | 2.2's rows plus 2.1's | `sum(clean) + sum(owner) == rows` |
| 2.5 | `the ask is one the ask store accepts` | `ask_text` of 2.2's rows written to a temp store, read by `check-ask-store`'s reader | accepted; it declares `backlog #471`; it holds no `## Answer` |
| 2.6 | `the ask states the commit it was measured at` | `ask_text(rows, "abc1234")` | holds `measured at` and `abc1234`; every count in the text equals `counts(rows)` |
| 2.7 | `a status holding a pipe or a backtick cannot break the ask's table` | a row whose `status_head` holds both | each table line has the header's cell count |
| 2.8 | `an item cell whose tick has no single severity is flagged` | Item `✅ **x**`; Item `✅ (was 🟡, then 🔴) **x**`; Item `🟡 **x** ✅ done`; Item `✅ (was 🟡) **x**` | `tick-without-single-severity` twice, `tick-not-leading`, `""` |
| 2.9 | `an existing ask is never overwritten` | `--write` to a path that exists | refused, the file's bytes unchanged |
| 2.10 | `producing the list does not write the backlog` | run `--owner-list --write` in a temp repo; hash `docs/backlog.md` before and after | equal |

- [ ] **Step 1: Write the failing cases** 2.1–2.10; move the docstring's case count. Run the suite. Expected: FAIL
  for the missing names.
- [ ] **Step 2: Implement.** **Step 3: Run** the suite and `python3 scripts/check-selftest-counts.py`. Expected: PASS.
- [ ] **Step 4: Add 5 mutations**, each `expect` the exact case title: the proposal ignores the candidate reason
  (`each reason puts its row on the list with a proposal`); the sort drops the reason key (`the list is grouped by
  first reason then row number`); the ask omits the commit (`the ask states the commit it was measured at`); the
  pipe is not neutralised (`a status holding a pipe or a backtick cannot break the ask's table`); the exists check
  is removed (`an existing ask is never overwritten`). Pin `scripts/backlog_status.py` at **12** (7 + 5); sweep
  `--only scripts/backlog_status.py`; run the anchor resolve.
- [ ] **Step 5: Produce the ask.** Run `python3 scripts/backlog_status.py --owner-list --write
  docs/asks/$(date +%F)-backlog-status-facet.md`. Then: `python3 scripts/check-ask-store.py` passes;
  `git diff --stat origin/master -- docs/backlog.md` prints nothing; the printed counts are copied into the
  commit message with their commit. **The counts in this plan's table are NOT reused**: if the run's counts differ
  from them, that is expected (the backlog moved) and the run's are the ones recorded.
- [ ] **Step 6: Commit:** `Backlog status facet: the owner-decides list, as an ask (backlog #471)`. The coordinator
  then notifies the owner; S2 does not start.

**FAILS IF:** a listed case is red; or `docs/backlog.md` differs from `origin/master`'s on the S1 branch; or the
ask's stated counts differ from `counts` at the commit it names.

---

### Task 3: the migration, as a pure function (slice S2, after the owner's answer)

**Files:**
- Modify: `scripts/backlog_status.py`, `scripts/mutations/backlog_status.json`, `scripts/mutations/expected_mutations.py`
- Create (Task 5 Step 3 writes it by running the script): `scripts/backlog-status-migration.json`

**Interfaces:**
- Consumes: Task 1 and Task 2's names; the ask file and its `## Answer` section.
- Produces:
  - `read_answers(ask_text: str) -> tuple[dict[int, str], bool, list[str]]` — PURE. Reads only lines AFTER the
    exact line `## Answer`. Returns `{row number: value}`, whether `- all proposed` was given, and notes (a row
    answered twice: the last wins, both named). RAISES `ValueError` on a value outside `STATUSES`, naming the line;
  - `decide(rows, answers, all_proposed) -> dict[int, str]` — PURE. For each row: an explicit answer; else, if
    the row is CLEAN, its `classify` value; else, if `all_proposed`, its `proposed`; else RAISES `ValueError`
    naming every undecided row (never the first only);
  - `migrate_line(line: str, value: str) -> str` — PURE. Rewrites one table row line: the Status cell gains
    `<value> ` at its start unless its first token already equals `value` (a first token that is a DIFFERENT
    member of `STATUSES` raises); the Item cell follows Decision 7. Every other byte of the line is kept;
  - `migrate(text: str, decided: dict[int, str]) -> str` — PURE; applies `migrate_line` to each row line `parse`
    reads, leaving every other line untouched;
  - `record(rows_after, commit, decided_by_owner) -> dict` and `--migrate --ask PATH [--write]` — reads the tree,
    refuses on any `ValueError`, prints the per-value counts, and with `--write` rewrites `docs/backlog.md` and
    writes `scripts/backlog-status-migration.json` (`commit`, `counts` per value, `owner` = `{row: value}`).

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 3.1 | `only lines after the answer heading are answers` | an ask whose body holds `- backlog #5: done` above `## Answer` and `- backlog #6: parked` below | `{6: "parked"}` |
| 3.2 | `a repeated answer keeps the last and says so; an unknown value refuses` | `#7` answered `open` then `done`; `- backlog #8: closed` | `{7: "done"}` with a note naming both; `ValueError` naming the line |
| 3.3 | `a listed row with no answer refuses, naming every such row` | two owner rows, no answers, `all_proposed` false; then the same with a third row ADDED after the ask | `ValueError` naming both; naming all three; nothing written |
| 3.4 | `the old cell is kept verbatim after the value` | `🟡 **OPEN** — a \| b in code` decided `open` | the new cell is `open ` + the old cell, byte for byte; every other cell identical |
| 3.5 | `a cell already starting with a different value refuses` | cell `open — x` decided `done` | `ValueError` naming the row |
| 3.6 | `migrating twice changes nothing the second time` | `migrate(migrate(text, d), d)` at two texts | equals `migrate(text, d)` |
| 3.7 | `the item tick becomes the severity it replaced` | `✅ (was 🟡) **T**`; `🟡 **T** — fixed ✅ 12-01`; `✅ **T**` with an owner note | `🟡 **T**`; unchanged; handled per the owner's answer for that row, else refused |
| 3.8 | `a clean row takes the map's value and an owner row takes the answer` | rows `FIXED`, `BUILT` with answer `done`, `OPEN ✅` with answer `done` | `done`, `done`, `done`; with `BUILT` unanswered: refused |
| 3.9 | `the recorded counts are what the rule gives at the recorded commit` | a temp repo: commit a backlog, migrate, record; then re-derive from `git show <commit>:docs/backlog.md` and the recorded answers. Second input: the record with one count changed | equal; the difference named |
| 3.10 | `the open set changes only for rows the owner decided` | before/after sets of not-closed rows over a fixture with clean and owner rows | the symmetric difference is a subset of the owner-decided rows |

- [ ] **Step 1: Write the failing cases** 3.1–3.10; move the case count. Run. Expected: FAIL for missing names.
- [ ] **Step 2: Implement.** `migrate_line` locates cells with the same split `gen-backlog-page.parse` uses
  (import its cell splitter; do not write a second one).
- [ ] **Step 3: Run** the suite and `check-selftest-counts.py`. Expected: PASS.
- [ ] **Step 4: Add 6 mutations**, each `expect` the exact case title: answers read from the whole file (3.1's
  title); an unknown value accepted (3.2's); an undecided owner row takes its proposal without `all proposed`
  (3.3's); the old cell is re-normalised instead of kept (3.4's); the already-migrated check removed (3.6's); the
  record's counts taken from the record itself (3.9's). Pin at **18** (12 + 6); sweep `--only`; anchor resolve.
- [ ] **Step 5: Commit:** `Backlog status facet: the migration refuses an undecided row and keeps each cell verbatim (backlog #471)`.

**FAILS IF:** a listed case is red; a mutation survives; or `--migrate` exits 0 while any row lacks a decision.

---

### Task 4: the parser reads the facet and refuses anything else

**Files:**
- Modify: `scripts/gen-backlog-page.py`, `scripts/mutations/gen-backlog-page.json`,
  `scripts/mutations/expected_mutations.py`, and the self-test FIXTURES of every script Step 1's red run names.

**Interfaces:**
- Consumes: `backlog_status.STATUSES`, `CLOSED`.
- Produces: `parse` rows gain `state: str` (one of `STATUSES`); `closed` is `state in CLOSED`; `ShapeError` is
  raised for a row whose Status cell's first token is not in `STATUSES`, the message naming `backlog #N`, the
  token found (or `nothing`) and the four values; `status_closed` and `OPEN_MARKS` no longer exist.

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 4.1 | `each of the four values is read as the row's state` | four rows, one per value, prose after each | `state` equals each; `closed` true only for `done` |
| 4.2 | `a status word outside the four is refused, naming the row` | `blocked — waiting`, at two rows | `ShapeError` naming each row, the word and the four values |
| 4.3 | `a near miss is refused, not repaired` | `Open`, `**done**`, `done.`, `needs you`, `needs-you:`, `closed` | each refused |
| 4.4 | `a missing status word is refused` | an empty cell; a cell holding only `✅` | each refused, the message saying `nothing` or the token |
| 4.5 | `the prose after the value does not change the state` | `open ✅ merged in PR 12`; `done — ⏳ still open upstream` | `open`; `done` |
| 4.6 | `the three-column table is held to the same rule` | a `Found during testing` row with `parked x`; one with `PARKED x` | `parked`; refused |
| 4.7 | `parked and needs-you are not closed` | one row each | `closed` false twice |
| 4.8 | `the refusal message is built from the one vocabulary` | the message of 4.2 against `backlog_status.STATUSES` | holds each value, in order |
| 4.9 | `a fifth facet is refused three ways` | a seventh header column; an unknown `⟦x:…⟧` field; a fifth status value | `ShapeError` each (the first two are today's refusals, pinned beside the new one) |

- [ ] **Step 1: Write the failing cases** 4.1–4.9 and delete the `status_closed` cases; move the docstring count.
  Run `python3 scripts/gen-backlog-page.py --self-test`. Expected: FAIL. Then implement the refusal and run the
  self-test of EVERY script in `scripts/check-selftest-counts.py`'s list; write down each suite that goes red.
  That list is the measurement the *INFERRED* line above could not give; put it in the commit message.
- [ ] **Step 2: Repair each red fixture** by giving its rows a facet word that says what the fixture meant
  (a row the case treats as closed gets `done`). A case that asserted the OLD reading of state (a ✅ in the prose
  closes a row) is deleted with its mutation, in this step, not left red.
- [ ] **Step 3: Run** every suite again. Expected: all pass. `docs/backlog.md` itself is still unmigrated, so
  `python3 scripts/gen-backlog-page.py` on the real file now prints `REFUSED:` — expected until Task 5 Step 3.
- [ ] **Step 4: Mutations** in `scripts/mutations/gen-backlog-page.json`. Remove every entry anchored in
  `status_closed` / `OPEN_MARKS`; add 5, each `expect` the exact case title: the membership test accepts any word
  (4.2's); the token is lower-cased before the test (4.3's); an empty token defaults to `open` (4.4's); `closed`
  also true for `parked` (4.7's); the message lists a literal instead of `STATUSES` (4.8's). Re-pin
  `gen-backlog-page.py` at 90 minus the entries removed plus 5 — count the removed entries, do not estimate. The
  manifest's full sweep does not fit locally (measured 12-12: 67.8 minutes): kill the 5 new entries on a copy with
  `--only` and an entry filter, and leave the full sweep to CI.
- [ ] **Step 5: Commit:** `Backlog status facet: the parser reads one of four words and refuses anything else (backlog #471)`.

**FAILS IF:** `parse` returns a row whose `state` is not in `STATUSES`; or any registered self-test is red.

---

### Task 5: migrate the file, drop the Item tick, switch the readers that read it

**Files:**
- Modify: `docs/backlog.md` (by the script), `scripts/gen-backlog-page.py`, `scripts/check-backlog-closure.py`,
  `scripts/check-docs.py`, `scripts/gen-features-page.py`, their manifests and pins; the prose Step 7 finds.
- Create: `scripts/backlog-status-migration.json` (by the script).

**Interfaces:**
- Consumes: Task 3's `--migrate`; Task 4's `state`.
- Produces: `SEVERITY` without `✅`; rows without a `was` key; no `contradiction_errors`;
  `check-backlog-closure.row_markers(text) -> dict[int, str]` returning each row's `state` through `parse`;
  `check-docs.backlog_marker_errors` reporting an Item cell that LEADS with ✅.

| # | Case title (exact) | Script | Trigger → expected |
|---|---|---|---|
| 5.1 | `a card's state is the row's status word` | gen-backlog-page | four rows, one per value → each card's `data-state` equals it |
| 5.2 | `the open filter shows open, parked and needs-you` | gen-backlog-page | the page's filter script run over the four cards (the suite's existing JS-evaluation helper) → `open` shows three, `closed` one, `all` four |
| 5.3 | `the counts on the page are counted from the status word` | gen-backlog-page | 2 open, 1 parked, 1 needs-you, 3 done → the built page's counts say so, at a second input with different numbers too |
| 5.4 | `the item cell no longer carries a state` | gen-backlog-page | Item `🟡 **T**` with status `done` → card drawn closed, severity still `med` |
| 5.5 | `a tick leading an item cell is refused` | check-docs | Item `✅ (was 🟡) **T**`; Item `🟡 **T** ✅ later` → error naming the row; none |
| 5.6 | `closure is read from the status word` | check-backlog-closure | a merged subject closing a row whose status is `open …`; the same row with `done …`; with `parked …` → warned; not warned; warned |
| 5.7 | `closure reads rows through the one parser` | check-backlog-closure | a row the old `ROW` regex missed (a pipe inside code in its Item cell) → read |
| 5.8 | `a feature's open gaps are the rows that are not done` | gen-features-page | rows `open`, `parked`, `needs-you`, `done` under one feature → three counted open |

- [ ] **Step 1: Write the failing cases** 5.1–5.8 in their scripts; move each docstring count. Run each suite.
  Expected: FAIL.
- [ ] **Step 2: Implement** the reader changes. Delete `contradiction_errors` and its cases; delete
  `check-backlog-closure`'s `ROW` and `CLOSED_MARKER`.
- [ ] **Step 3: Migrate the real file.** `git merge origin/master` first. Run `python3 scripts/backlog_status.py
  --migrate --ask docs/asks/<the ask> --write`. If it refuses (a row added since the ask, or an unanswered row),
  STOP: the coordinator appends the missing rows to the ask as a note and asks the owner — never an edit to make
  it pass. On success record the printed per-value counts and the commit in the commit message.
- [ ] **Step 4: Verify the migration on the real file**, each a command with its expected output:
  `python3 scripts/gen-backlog-page.py` exits 0 with no `REFUSED`; `python3 scripts/backlog_status.py --self-test`
  passes with case 3.9 now also reading the real record; `git diff --stat` shows only `docs/backlog.md`, the
  record and this task's scripts; a one-off check prints the set of rows whose open/closed reading changed
  against `origin/master` and it is a subset of the record's `owner` rows (case 3.10's property, on the real file).
- [ ] **Step 5: Run every registered self-test** and `bash scripts/check-schema-gates.sh` is NOT needed (no schema
  change); run `python3 scripts/check-docs.py`, `python3 scripts/gen-backlog-page.py --self-test`,
  `python3 scripts/check-test-counts.py`. Expected: PASS.
- [ ] **Step 6: Mutations**, each `expect` the exact case title: gen-backlog-page — `data-state` written from
  `closed` (5.1's), the filter treats `parked` as closed (5.2's), counts read `sev` (5.3's); check-docs — the
  leading test becomes a contains test (5.5's); check-backlog-closure — `parked` treated as closed (5.6's), the
  reader falls back to a regex (5.7's); gen-features-page — `needs-you` counted closed (5.8's). Remove every entry
  anchored in deleted code, counting them. Re-pin each script by count, not estimate. Sweep `--only` per script
  where it fits locally; anchor resolve.
- [ ] **Step 7: Rewrite the prose.** `grep -rn "✅ (was" docs/backlog.md .claude/skills docs/process-checklists.md
  docs/dev-process.md CONTEXT.md` (excluding frozen `docs/dashboard-entries.md` and review records): each hit that
  INSTRUCTS a writer is rewritten to "the first word of `Status` is one of the four values in
  `scripts/backlog_status.py`"; `docs/backlog.md`'s preamble states the rule once and names the four.
  `scripts/check-backlog-closure.py`'s warning text says `done`, not ✅.
- [ ] **Step 8: Immediately before the push**, `git merge origin/master`, re-run Step 3's command (idempotent) and
  Step 4. A new refusal here is a row another PR added: back to Step 3's STOP.
- [ ] **Step 9: Commit:** `Backlog status facet: every row carries one of four words; the Item tick is gone (backlog #471)`.

**FAILS IF:** `gen-backlog-page.py` refuses the real file; or a row's open/closed reading changed that the owner
did not decide; or an Item cell in `docs/backlog.md` leads with ✅; or a listed case is red.

---

### Task 6: the goal tree and the group claims read the facet (slice S3)

**Files:**
- Modify: `scripts/goal-tree.py`, `scripts/check-group-claims.py`, their manifests and pins.

**Interfaces:**
- Consumes: `row["state"]`, `backlog_status.NEEDS_YOU`.
- Produces: `needs_owner(row) -> bool` is `row["state"] == NEEDS_YOU`; `NEEDS_OWNER` the marker constant and the
  `answered` test are deleted; `needs_from_backlog` takes its text from the prose after the facet word and its
  kind (`action` / `decision`) from `ACTION_SUFFIX` as today, when the marker is still present in the prose, else
  `decision`; `settled_in_prose` unchanged in rule, fed the same prose; `check-group-claims.load_rows` calls
  `parse` and reads `state`.

| # | Case title (exact) | Script | Trigger → expected |
|---|---|---|---|
| 6.1 | `a row whose status is needs-you waits on the owner` | goal-tree | `needs-you — pick A or B` → listed, its text `pick A or B` |
| 6.2 | `an open row that only mentions the owner marker does not wait` | goal-tree | `open — NEEDS-OWNER was answered 11-02` and `open NEEDS-OWNER` → neither listed |
| 6.3 | `a done or parked row never waits on the owner` | goal-tree | `done NEEDS-OWNER`, `parked NEEDS-OWNER` → neither listed |
| 6.4 | `needs-you rows are listed at two inputs` | goal-tree | a backlog with one such row, and with three → one, three, in row order |
| 6.5 | `a group claim counts parked and needs-you rows as open` | check-group-claims | a group of rows `open`, `parked`, `needs-you`, `done` → three open |

- [ ] **Step 1: Write the failing cases**; rewrite `BACKLOG_FIXTURE` and the cases that assert the marker rule
  (`an open row marked NEEDS-OWNER waits on the owner` and its siblings) to the facet, deleting those whose
  premise is gone, with their mutations. Move each count. Run. Expected: FAIL.
- [ ] **Step 2: Implement.** **Step 3: Run** both suites, `check-selftest-counts.py`, and
  `python3 scripts/goal-tree.py --snapshot --print`: its NEEDS YOU section lists exactly the rows whose status is
  `needs-you` in the migrated file (compare by eye with `grep -c "| needs-you " docs/backlog.md`; the grep is a
  cross-check, not the gate).
- [ ] **Step 4: Mutations**, each `expect` the exact case title: `needs_owner` falls back to the marker (6.2's);
  it ignores `state` for closed rows only (6.3's); `needs_from_backlog` returns the first match only (6.4's);
  `load_rows` treats `parked` as closed (6.5's). Remove the five goal-tree entries that name the marker rule
  (measured at `0e5ca1eb0`: five entries in `scripts/mutations/goal-tree.json` mention `needs_owner` or
  `NEEDS-OWNER`; re-count at the build commit). Re-pin by count; sweep `--only` where it fits; anchor resolve.
- [ ] **Step 5: Commit:** `Backlog status facet: the goal tree's NEEDS YOU reads status needs-you (backlog #471)`.

**FAILS IF:** the goal tree lists a row whose status is not `needs-you`, or omits one that is.

---

### Task 7: no page shows a different state; the classifier is deleted; the row closes

**Files:**
- Modify: `scripts/backlog_status.py` (delete `WORD_MAP`, `first_word`, `classify`, `reasons`, `owner_list`,
  `ask_text`, `--owner-list`; keep the vocabulary, `migrate_line`'s idempotence check is deleted with `migrate`,
  keep case 3.9 and the record reader), its manifest and pin; `CONTEXT.md`; `docs/backlog.md` (backlog #471's own
  row to `done`); `docs/roadmap-to-launch.md` if it names the row.

**Interfaces:**
- Consumes: every reader in the inventory table above.
- Produces: `backlog_status.readers_agree(text: str) -> list[str]` — builds the state of each row as EACH reader
  reports it (`gen-backlog-page` card `data-state`, `goal-tree.closed_rows` and `needs_from_backlog`,
  `check-backlog-closure.row_markers`, `check-group-claims.load_rows`, `gen-features-page`'s open-gap rows) and
  returns one sentence per row on which a reader differs from `parse`'s `state`.

| # | Case title (exact) | Trigger | Expected |
|---|---|---|---|
| 7.1 | `every reader reports the state the row states` | a fixture with one row per value, each row's prose carrying the OTHER values' old signals (`open ✅`, `done ⏳ NEEDS-OWNER`, `parked ✅`, `needs-you ✅`); second input: the same with two rows swapped | `readers_agree` empty at both; and with one reader stubbed to the old prose rule, that reader and row named |
| 7.2 | `the real backlog's readers agree` | `readers_agree` over `docs/backlog.md` in the working tree | empty (a CANNOT RUN — the file missing or refused — is a failure, never a pass) |
| 7.3 | `the prose that names the four values names exactly those four` | the value list in `docs/backlog.md`'s preamble and `CONTEXT.md`'s entry, each read by a marker line | equal to `STATUSES` |
| 7.4 | `the one-time classifier is gone` | `hasattr(module, name)` for each deleted name; `grep`-free: an AST walk of `scripts/*.py` for a call to any of them | none |

- [ ] **Step 1: Write the failing cases**; move the count. Run. Expected: 7.1, 7.3, 7.4 FAIL.
- [ ] **Step 2: Implement** `readers_agree`; delete the one-time code with its cases (1.3–1.14, 2.x, 3.1–3.8,
  3.10) and their mutations; write the `CONTEXT.md` entry (*status facet*: the four words, defined in
  `scripts/backlog_status.py`; *needs-you* the facet value vs the goal tree's NEEDS YOU section).
- [ ] **Step 3: Run** every registered self-test, `python3 scripts/check-docs.py`, `python3 scripts/check-anchors.py`,
  `python3 scripts/check-ratchet-contract.py`. Expected: PASS.
- [ ] **Step 4: Mutations**, each `expect` the exact case title: `readers_agree` compares a reader with itself
  (7.1's); it skips rows a reader does not return (7.1's, a second entry at the other branch); a refused file
  returns an empty list (7.2's). Re-pin `backlog_status.py` by count; sweep `--only`; anchor resolve.
- [ ] **Step 5: Close the row**: backlog #471's status becomes `done` with the three PR numbers; tick the roadmap.
- [ ] **Step 6: Commit:** `Backlog status facet: every reader agrees with the row; the one-time classifier is deleted (backlog #471)`.

**FAILS IF:** `readers_agree` over the real backlog is non-empty; or a deleted name is still callable.

---

## Open questions — forks the spec did not settle

Each has the plan's working answer so the build is not blocked on S1; each is for the reviewers and, where it
changes what the owner is asked, the owner. None is decided silently.

1. **The word map.** Spec §4 says "map the first word to a value" and gives no map. Decision 2's map sets the
   size of the owner list: with PENDING and FILED read as `open` the list is 85 rows (measured); reading BUILT
   (16 rows) as `done` would shorten it, reading PENDING (50 rows) as unmapped would lengthen it. The ask shows
   the map and offers changing it.
2. **What replaces the removed Item ✅.** The spec says the tick is removed and not what stands in its place.
   Working answer: the severity it recorded (Decision 7). Alternatives: keep `(was 🟡)` as text; drop severity on
   done rows. 10 leading-tick cells have no single recorded severity, so the working answer cannot settle them.
3. **Whether a proposed value on the ask is a default.** Spec §4 says NO default. Working answer: a proposal is
   shown, never applied without the owner's `all proposed` or a per-row line (case 3.3). A reviewer may hold that
   `all proposed` is itself the default the spec forbids; then every one of the listed rows needs its own line.
4. **Whether "a later ✅ contradicts the first word" also covers the reverse** — a done word on a row that reads
   open today (2 rows). Working answer: yes, listed under its own reason.
5. **Who is a needs-you candidate.** Spec §4 says the owner decides every `needs-you`; it does not say how
   candidates are found. Working answer: open rows carrying the `NEEDS-OWNER` marker (5 measured). The goal
   tree's own predicate is true for none today, and no open ask names a backlog row, so a narrower rule lists
   nothing. The owner may also name a row no rule found, by an answer line (Review focus 4).
6. **What "pins the computed counts" pins.** Working answer: the migration's record at its commit (Decision 8),
   not the live file. A pin over the live file would be simpler to read and would fail on the next PR that files
   a row.
7. **Is `parked` shown as open?** Spec §4 says the filter treats `open`, `parked`, `needs-you` as not closed;
   whether the page also offers a filter per value is not stated. Working answer: the three buttons stay; the
   badge shows the value.

## Self-review

- **Spec coverage.** Four closed values, first word, prose after: Tasks 1, 4. Migration rule (strip, map, prepend,
  keep verbatim): Tasks 1, 3. Owner decides unmapped / contradicted / every needs-you, no default: Tasks 2, 3.
  Item ✅ removed: Tasks 3, 5. Parser refuses: Task 4. Counts pinned at the build commit: Task 3 case 3.9, Task 5
  Step 3. Filter semantics: Task 5 case 5.2. Goal tree predicate (12-02 spec): Task 6. No page differs: Task 7.
  Normaliser deleted after migration (architecture review, decision A): Task 7.
- **Gap, stated:** the generated pages on disk (`docs/explainers/*.html`) are rebuilt by `regen-pages.py`; Task 7
  case 7.2 checks the readers' functions, not the HTML files a browser has open. A stale built page is backlog
  work of the page pipeline, not of this row.
- **Types.** `state` (row key), `STATUSES`, `CLOSED`, `NEEDS_YOU`, `reasons`, `owner_list`, `read_answers`,
  `decide`, `migrate_line`, `migrate`, `record`, `readers_agree` are each defined in one task's Interfaces and
  used under the same name later.
- **Numbers.** Every count in *What was measured* was computed at `0e5ca1eb0`; pins to be set after removals are
  written as "count, do not estimate" because the number of entries anchored in deleted code was not measured.
  New-entry totals for `backlog_status.py` (7, 12, 18) are sums of the entries this plan lists.
