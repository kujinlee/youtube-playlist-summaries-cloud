# Architecture review (Phase 6) — how the backlog status migration meets a file that keeps changing (`plan-471-status`, backlog #471)

**Subject:** the migration design of the plan `docs/superpowers/plans/2026-12-13-backlog-status-facet.md` at
`1c3281e71` — its Decisions 3, 6 and 8, Tasks 1, 2, 3, 5, 6 and 7, and the four review components
`status-plan-migration-window` (earlier `status-plan-legacy-reader`), `status-plan-owner-answer`,
`status-plan-count-pin` and `status-plan-readers-agree`.

**Armed by:** THRASHING. Round 2 carried eight findings, seven caused by the round-1 fold; round 3 carried nine, all
caused by the round-2 fold (`docs/reviews/coordinator/plan-471-status-r3-coordinator.md`, its yaml block and
*THRASHING — Phase 6 is ARMED*). Round 3 is also the round cap.

**Read first:** `CONTEXT.md` (no term for the status facet; its line 11 "Status" is the lifecycle state of a Job, a
different thing under the same word); `docs/adr/` 0001–0016 (0010 and 0016 govern the plan's anchor; none governs a
migration; none is re-litigated); the approved spec `docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md`
§4 and §10 Q1 (governs, not re-litigated); the three round documents of each writer under `docs/reviews/`.

**Tagging:** **[M]** = measured in this review, with the command or script named under *Verification*. **[I]** =
inferred from reading; not run. A number with no tag is quoted from the plan or a round document and says so.

**Written:** 12-13 21:50, worktree HEAD `1c3281e71`, `origin/master` `93a816ab9`.

---

## Conclusion

**The coordinator's diagnosis is right, and it can be made sharper.** The trouble is not only that the backlog file
changes under a one-time ask. It is that the plan holds the owner's answers OUTSIDE the file, as a snapshot keyed to
row bytes, and requires ALL of them to be valid AT ONE commit — the commit that also switches every reader. Each
round added a tool to reconcile the snapshot with the moving file (an archived reader, then pins, revision chains
and an addendum), and each tool was the next round's findings.

**Recommended: design (c), "a pending set that only shrinks".** It is candidate (b) made to fit the spec.

- The migration writes a word on every row its rule settles (820 of 910 at `adbac7b58`, the plan's own table; **[M]**
  reproduced at `1c3281e71`) and writes NOTHING on the rest. Those rows are listed, by row key, in a committed
  record: the **pending set**. No default is ever written — a pending row has no word.
- The parser is strict for every row outside the pending set from the landing commit on. So a new row carries a
  word its filer wrote, and the file can no longer grow rows the migration must classify.
- A pending row is read by today's rule, and only a pending row is.
- The owner answers any subset, at any time, in any number of asks. One command applies each answer to its own row
  and removes that row from the set. A PR-only check refuses a set that grows, and refuses a row that left the set
  without an answer.
- When the set is empty, slice S3 deletes the legacy reading and the one-time code.

**It deletes:** `pre_facet_rows` and the rule that the migration must run before the parser changes; `--revise`,
`--name`, `merge_answers`, the `revises:` chain and `list-commit:`; the `pin:` lines inside the ask's text; the
hand-written addendum ask; "S2 must land in one sitting"; the all-or-nothing `decide`; the one-off `python3 -c`
count check. **It adds:** the pending set in the record, `--apply`, one static gate (`pending_errors`) and one
PR-only step (`--verify`). **It costs:** today's reading rule stays in the parser, for the listed rows only, until
the owner has answered them all.

**Of R3-CX-1..9:** five are removed by the redesign (1, 2, 4, 6, 9), two still apply in a smaller form with a fix
(3, 5), two were never part of this thrash and get a concrete fix (7, 8). One line each under *Q3*.

**One thing for the owner to know, not to decide:** under (c) the owner's answers come AFTER the code lands rather
than before it. I read that as inside spec §4 ("The owner decides, at row 2's build … from a list row 2's code
produces": backlog #471 stays open until the set is empty). It is a reading, so it is stated here. *Transitional:*
the window closes when the set is empty.

---

## Diagnosis — why each fold induced the next round

The plan's shape, rounds 1 to 3: the owner list is produced in slice S1; the owner answers; slice S2 migrates ALL
rows in one commit, using those answers, and switches every reader in that same commit. Three things are then true
at once, and each needs a reconciler:

| What is held apart | Reconciler the folds added | Round that broke it |
|---|---|---|
| The reader that classifies (old shape) and the reader the commit installs (new shape) | r1: `git archive` reader. r2: `pre_facet_rows` + "migrate first" (Task 5 Step 0) | r2 (R2-CX-1, 5), r3 (R3-CX-1, 9) |
| The owner's answers (a snapshot) and the rows they are about (still edited) | r1: `add` line. r2: per-row `pin:` lines, `--revise`, `merge_answers`, `revises:` | r2 (R2-CX-2, 3), r3 (R3-CX-2, 3, 4) |
| Rows filed after the ask and the one commit that must settle every row | r1: re-run after merge. r2: hand-written addendum (Task 6 Step 5) | r2 (R2-CX-1, 5), r3 (R3-CX-6) |
| The counts the code computed and the file it wrote | r1: `migrated_blob`. r2: one-time `count_check` "where CI sees it" | r2 (R2-CX-4), r3 (R3-CX-5) |

**How much the file moves [M]** (14 days of `origin/master` to `93a816ab9`):

- **73 of 79** commits touch `docs/backlog.md`; about 5.2 a day.
- Gaps between consecutive such commits: median 3.4 h, 90th percentile 8.7 h, longest 24.4 h. 21 of 72 gaps are
  under 2 h; only 3 reach 12 h.
- Applying the plan's own list rule (Decision 2's map and reasons, minus the needs-you candidate, which measured 0)
  to each of those commits: **the owner list changed in 11 of the 73** — a row joined it or a listed row's bytes
  changed. 17 rows joined (5 newly filed, 12 existing rows that gained a reason), 0 left, 4 listed rows were edited
  in place. The list grew from 73 to 90 rows while the file grew from 712 to 910.

So the snapshot goes stale about **0.79 times a day** (11 ÷ 14). **[I]** If changes arrive at that steady rate, an
answer that takes the owner one day meets a changed list with probability about 54 % (1 − e^−0.79), two days about
79 %. The plan cannot make that rare; it can only make it cheap, and it tried to with machinery.

---

## Q1 — the diagnosis, finding by finding

Coordinator's claim: every owner-answer, migration-window and count-pin finding is "keeping a one-time owner ask
valid while `docs/backlog.md` keeps changing under it".

| Finding | What it says (from the round document) | Verdict on the claim |
|---|---|---|
| R2-CX-1, R2-CX-5 | the archived reader and the post-merge re-run read cells already rewritten | **Confirmed** — reader held apart from data |
| R2-CX-2 | an answer survives an edit to its row | **Confirmed** — snapshot vs moving row |
| R2-CX-3 | the `add` line lets a row skip the reasons | **Confirmed** — a patch for rows the snapshot missed |
| R2-CX-4 | the blob pin compares the migration with itself | **Partly.** The pin is hard because the file moves; but "compares with itself" is a test-design fault that exists on a still file too |
| R2-CX-6 | the item answer follows only the first reason | **Refuted as part of the claim** — ask grammar; a still file has it too |
| R2-CX-7, R2-CX-8 | case 5.2 and case 7.1 do not exercise what they name | **Refuted as part of the claim** — test construction |
| R3-CX-1 | migrating first leaves `pre_facet_rows`' case 1.9 red once the parser changes | **Confirmed** — the reconciler for reader vs data |
| R3-CX-2 | a deleted pinned row never converges under `--revise` | **Confirmed** |
| R3-CX-3 | pins are parsed from text the owner edits; nothing refuses a repeated pin | **Confirmed** — the pin exists only because the snapshot is outside the file |
| R3-CX-4 | precedence across a `revises:` chain is undefined | **Confirmed** |
| R3-CX-5 | the count check compares against a record the same run wrote, and is no CI step | **Partly**, as R2-CX-4 |
| R3-CX-6 | the hand-written addendum has no pins, no item decisions, no full inventory | **Confirmed** |
| R3-CX-7, R3-CX-8 | case 5.2 cannot run under plain `node`; case 7.1's stubs miss two readers | **Refuted as part of the claim** — same as R2-CX-7, 8 |
| R3-CX-9 | stale step references (plan lines 187–188, 475) | **Confirmed** — residue of the reader-order rewrites |

**Count:** of 17 findings in rounds 2 and 3, 10 are the claim outright, 2 are partly it, 5 are not it (R2-CX-6 and
the four readers-agree findings). The claim holds for the three components it names. It does NOT cover
`status-plan-readers-agree`, which is fix-induced in both rounds for a different reason: a case described in prose,
never executed before review. No migration design removes that; *Q3* gives its fix.

**The sharper form.** What is wrong is a pair of requirements the plan never wrote down (see the last section):
*all answers are held outside the file* and *all must be valid at one commit*. Remove either and the reconcilers go.
Design (c) removes both: an answer is consumed into its row when applied, and each row is settled alone.

---

## Q2 — the candidates

### (a) Zero-width window: ask, answer, migrate, land with nothing in between

- **Owner cost.** The window is the owner's latency plus the landing. S2's PR runs the `gen-backlog-page` sweep,
  which the plan measured at 67.8 minutes locally; 21 of 72 gaps between backlog commits are under 2 h **[M]**, so a
  commit often lands during S2's own CI. With no revision machinery every list change re-asks the whole list (90
  rows at `1c3281e71` **[M]**), at 0.79 changes a day. With revision machinery it is the plan as reviewed.
- **Or freeze the file.** 73 of 79 master commits touch it **[M]**: a freeze stops nearly all landing for as long
  as the owner takes.
- **Machinery deleted:** none that (c) does not also delete. **New failure:** all of S2 waits, reviewed and
  unmerged, on a branch for the owner's latency; `scripts/goal-tree.py` took 12 master commits and
  `scripts/gen-features-page.py` 6 in the same 14 days **[M]**, so that branch conflicts while it waits.
- **Verdict: rejected.** It keeps both unwritten requirements and only tries to shorten the time they bind.

### (b) Filer-written words, and bulk-migrate the clean rows

- Checked against the spec. *"There is NO default"* (§4, line 143): (b) is silent on the 90 rows the rule cannot
  settle. If they get `open` until answered, that IS a default — refused by the spec. If they get nothing, the
  parser must read a wordless row, which meets *"after migration the parser refuses any first word outside the
  four"* (§4, line 145) only if "after migration" means "once those rows are answered".
- **Verdict:** right direction, incomplete. Completing it without a default gives (c).

### (c) A pending set that only shrinks — recommended

**The rule, in one sentence:** *which reader reads a row is decided by one committed set of row keys; a row leaves
that set only by the owner's answer or by being deleted; nothing enters it after landing.*

**The record** `scripts/backlog-status-migration.json` (the plan already creates this file as history):
`build_commit`, `counts` (per value, plus `pending`), `pending` (sorted row keys, as `row_lines` keys a row),
`asks` (`{ask path: {row key: pin}}`), `decided` (`{row key: ask path}`). It is loaded refusing a repeated key
(Python's `json` keeps the last one in silence; pass an `object_pairs_hook` that raises).

**The parser** (`gen-backlog-page.parse`): for a row whose key is in `_BS.PENDING` — read at call time, as
Decision 1 already does for `_BS.STATUSES` — today's rule applies unchanged (`status_closed`, the Item tick, `was`),
`state` is `None`, `closed` is today's value. For every other row the first token must be one of the four, else
`ShapeError`; `closed` is `state == "done"`. The pending test comes FIRST: a pending row that happens to begin
`open ✅ landed` is read by today's rule, not as `open`. Every reader that asks "is it closed" keeps reading
`closed` and needs no change for the window; only the card's `data-state` and `needs_owner` see `state`.

**The classifier** reads through that same `parse` with `_BS.PENDING` rebound to a set that contains everything.
There is no `pre_facet_rows`, and no order between "migrate" and "change the parser" to get wrong.

**`--migrate [--write]`**, re-runnable: with no record, classify every row; with a record, classify only the rows
the strict parser refuses (rows that arrived by a merge of master). A clean row gets its word; any other row joins
`pending`. Rows already carrying a word and not pending are never touched. After writing it re-reads the file
through the strict parser and compares the per-value token counts and the pending count with what it computed; a
mismatch restores the file and exits non-zero.

**`--ask --write PATH`** writes the ask from the current pending set, one line per row with its reasons and the
item requirement (Task 2's grammar, unchanged), and records each row's pin in `asks` — in the record, never in the
ask's text. **`--apply --ask PATH`**: for each answer line, if the row is pending and its pin still matches, rewrite
the row (Task 3's `migrate_line`, unchanged), move it from `pending` to `decided`; otherwise skip it and name it. A
malformed answer section refuses the whole apply (cases 3.1, 3.2 unchanged). A skipped row simply stays pending and
is in the next ask. Asks are independent of each other.

**The gate** `pending_errors(text, record, base_record)`, run by `python3 scripts/backlog_status.py --check` on
every CI run, with `--base origin/$GITHUB_BASE_REF` on a PR (the pattern of `scripts/check-page-types.py:257` and
`.github/workflows/ci.yml:1209`):

1. every pending key names a row in the file — else: *"remove it from `pending` in this PR: a deleted row needs no
   word"*;
2. every row that is in `decided` has an answer line in the ask it names, and that ask exists;
3. PR-only: head `pending` ⊆ base `pending`;
4. PR-only: every key in base `pending` and not in head `pending` is in head `decided`, or is absent from the file.

A base with no record makes 3 and 4 not apply, and the step says so in words ("first record — the shrink rule does
not apply"); a base that cannot be read is a failure, never a pass. Clause 4 is the falsifier of "no default": no
pending row can acquire a word without an answer on file.

**The count pin** (spec §4: "row 2's test pins the per-value counts its code computed on its build commit"). On the
PR that creates the record, a PR-only step `--verify --base origin/$GITHUB_BASE_REF` asserts, row by row against
the base file: (i) a pending row is byte-identical to its base row; (ii) a row that gained a word has a Status cell
equal to the word, a space, and the base cell byte for byte, and an Item cell equal to the base cell with only the
tick replaced; (iii) its word is `done` exactly when today's rule read the base row closed; (iv) the token counts of
the head file equal `record.counts`. A row the PR edits for another reason is named with `--edited N` and printed.
On any other PR the step prints "not a migration PR". Check (iii) is independent of `classify`: **[M]** at
`1c3281e71` it holds for all 820 clean rows (0 differ). **Bound, to be written in the plan:** a wrong map entry that
keeps closedness (a word that should be `parked` mapped `open`) passes (iii); only the map's cases and the owner
reading the map catch it.

**Owner cost [M].** After landing, the only event that costs the owner anything is an in-place edit of a pending
row between its ask and its apply: 4 in 14 days, about 0.29 a day, each costing one row asked again. The 17 rows
that joined the list in 14 days cost nothing: before landing they are absorbed by re-running `--migrate`; after
landing they cannot occur, because a non-pending row has a word.

**New failures (c) introduces — each stated, none hidden:**

1. **Two reading rules for as long as the owner takes.** Bounded to enumerated rows and unable to grow (gate
   clause 3), but S3's deletions wait on the owner. *Stop condition* below gives the escalation.
2. **A fixture row can collide with a pending number.** **[M]** nine pending rows are numbered 60 or below (13, 17,
   20, 23, 31, 39, 54, 56, 60), the range self-test fixtures use. A suite that parses a fixture row numbered 13
   would read it by today's rule. Every self-test that reaches `parse` therefore binds `_BS.PENDING` to the empty
   set at its entry; case 6.11 below is its falsifier.
3. **Branches open at landing go red** when they next merge master, until each new row has a word. `--migrate
   --write` gives a clean row its word; a row it cannot settle must be worded by its filer by hand, since the gate
   refuses a growing set.
4. **A pending row cannot be closed by ordinary work.** Closing it needs the owner's answer. For the 25
   "contradicted" rows that is the point; for the 56 "unmapped" ones it is friction.
5. **During the window a page shows a pending row with no status word** — today's open or closed reading plus an
   "undecided" badge. The badge is not a fifth facet value: it is the absence of one.

---

## Q3 — rulings on R3-CX-1..9

| Finding | Ruling | What to do |
|---|---|---|
| R3-CX-1 | **Removed by the redesign** | `pre_facet_rows` is deleted. Case 1.9 runs through `parse` under an all-containing pending set, which the parser keeps until S3 |
| R3-CX-2 | **Removed by the redesign** | no `--revise`. A deleted pending row is gate clause 1, with its disposition in the message |
| R3-CX-3 | **Still applies, smaller** | pins move to the record's `asks` object; the ask's text holds none; the record loader refuses a repeated key (case 3.15) |
| R3-CX-4 | **Removed by the redesign** | no chain. A row answered in two asks: the first apply settles it, the second names it "not pending" and skips it |
| R3-CX-5 | **Still applies** | the `--verify` PR-only step above, and the command's own re-read; delete the words "where CI sees it" from Decision 8 and write the bound |
| R3-CX-6 | **Removed by the redesign** | no addendum. A row arriving before the merge joins `pending` by re-run; the one ask is generated from `pending` after landing, with the full grammar |
| R3-CX-7 | **Not part of this thrash** — fix below | |
| R3-CX-8 | **Not part of this thrash** — fix below | |
| R3-CX-9 | **Removed with the text it sits in** | plan lines 187–188 and 475 are inside passages the change list rewrites; after the fold, grep the plan for `Step 0`, `pre_facet`, `addendum`, `revis` and expect no hit outside its history note |

### R3-CX-7 — how case 5.2 runs the emitted `stateShown`

**[M]** The page script at `scripts/gen-backlog-page.py:2610–2640` is one closure: `(function(){ var f = {state:'open',…}; var items = [].slice.call(document.querySelectorAll('.item')); function apply(){ … var okS = f.state === 'all' || st === f.state; …`.
The filter rule is an expression inside `apply`, and the closure touches `document` on its second statement. Plain
`node` cannot load it. The fix is to move the rule out, not to fake a browser:

1. A module constant `STATE_SHOWN_JS`, a plain string (not part of the f-string), built once from `_BS.CLOSED`:
   `function stateShown(filter, state){ var closed = <json.dumps(sorted(_BS.CLOSED))>.indexOf(state) >= 0; return filter === 'all' || (filter === 'closed') === closed; }`.
2. `build` emits it once, between the marker comments `/*stateShown:begin*/` and `/*stateShown:end*/`, BEFORE the
   closure. Inside `apply` the expression becomes `var okS = stateShown(f.state, st);`.
3. Case 5.2 builds a page, takes the text between the markers (exactly one pair, else red), and runs
   `node -e` on that text followed by a line that prints `JSON.stringify` of the function over the four values ×
   `open`, `closed`, `all`. It compares the twelve answers with Python's `state_shown` and with the independent
   literal the case already holds. It then asserts on the built page: `stateShown(f.state, st)` occurs exactly once
   after the end marker, and `st === f.state` occurs nowhere.
4. No `node` on the path → the case FAILS with `CANNOT RUN: node`. **[I]** the CI job that runs this suite must have
   `node`; the fold verifies that by reading the job, and adds the setup step if it is absent.
5. Mutations, each red by this case: `state_shown` treats `parked` as closed (Python side differs from the
   literal); `STATE_SHOWN_JS` is built from a literal `["done","parked"]` (node's answers differ); the call inside
   `apply` reverts to `st === f.state` (the page assertion).

**Bound, to be written beside the case:** the function is executed; its one call site is asserted as text, not
executed. A call with swapped arguments would pass. The explain suite's browser cases, not this one, see the page run.

### R3-CX-8 — how case 7.1's stubs make each named mutation red

`readers_agree(text, readers=READERS)` takes its readers as a table so a case can pass stubs. Each entry is
`(name, project, expected)`: `project(text) -> {row key: value}` is what the reader reports; `expected(rows) ->
{row key: value}` is what it SHOULD report, computed from `parse`'s rows by the reader's own stated filter. The
comparison is `project(text) == expected(parse(text))`, reported per key as *wrong value*, *missing* or *outside
its universe*. The six entries, as an independent literal in the case:

| Reader | `project` | `expected` | Row the stub DROPS | Row the stub ADDS |
|---|---|---|---|---|
| `gen-backlog-page` cards | `{key: data-state}` | every row → its `state` | any | a key not in the file |
| `check-group-claims.load_rows` | `{key: is open}` | every row → `not closed` | any | a key not in the file |
| `check-backlog-closure.row_markers` | `{key: is closed}` | every row → `closed` | any | a key not in the file |
| `goal-tree.closed_rows` (`scripts/goal-tree.py:2381`) | `{key: True}` | Items rows with `closed` | the `done` row | the `open` row |
| `goal-tree.needs_from_backlog` (`:2235`) | `{key: True}` | rows with `state == needs-you` | the `needs-you` row | the `open` row |
| `gen-features-page.open_rows_by_node` (`scripts/gen-features-page.py:958`) | `{key: True}` over the rows it returns per node | not-closed rows that carry an area a node claims | an area-carrying `open` row | an `open` row with no area |

`open_rows_by_node` returns the rows themselves (its docstring: "the node's OPEN, PRIMARY rows"), so a wrongly
counted row is visible as a key, not hidden in a count. Case 7.1 loops the six entries; for each it runs three
stubs and asserts the report: the reader's `project` with one value flipped (→ *wrong value*), with the DROP row
removed (→ *missing*), with the ADD row inserted (→ *outside its universe*); and the six real readers together
(→ `[]`). Each mutation then has a stub that turns red for EVERY reader, including the two R3-CX-8 names:
"compares a reader with itself" — the flipped stub reports nothing; "skips rows a reader does not return" — the
drop stub reports nothing; "ignores rows outside its universe" — the add stub reports nothing.

**Both fixes share one instruction for the fold:** write the case's harness as code in the plan and RUN it against
a stub before the plan goes back to review. Both findings recurred because a case was specified in prose.

---

## Recommended design — the change list for the plan

Counts quoted "today" are the plan's at `1c3281e71`. Every new total is a sum. Task numbers are kept.

**Slices.** S1 = Tasks 1, 2 (no owner gate, no ask written). S2 = Tasks 4, 3, 5, 6 in that order (no owner gate).
S2a = one docs-and-record PR right after S2 merges: `--ask --write`, notify the owner. S2b… = one small PR per
answered ask: `--apply`. S3 = Task 7, when `pending` is empty.

**Decisions.**

- **Decision 3** — keep "no default" and "one answer line per row". DELETE the `pin:` lines in the ask, revised
  asks, `list-commit:`. ADD: a row the rule cannot settle gets no word and is pending; answers arrive in any number
  of asks, each applied alone.
- **Decision 6** — REPLACE the reader-order rule with the one sentence under *Q2 (c)*, and the parser paragraph.
  DELETE the paragraph at plan lines 263–266 ("S2 must land in one sitting") and the addendum (lines 195–196).
- **Decision 8** — REPLACE with *The count pin* under *Q2 (c)*, including its bound. DELETE "where CI sees it".
- **NEW Decision 9** — the record's five fields and the duplicate-key refusal. **NEW Decision 10** — the gate's four
  clauses and where each runs. **NEW Decision 11** — every self-test that reaches `parse` binds `_BS.PENDING` empty.

**Task 1.** DELETE `pre_facet_rows` and case 1.16. Case 1.9 reads through `parse` (in S1 the parser is still
today's, so no pending set is needed yet). Cases 16 − 1 = **15**. Mutations unchanged, **8** (none of the eight
anchors in the deleted function). Pin `backlog_status.py` **8**.

**Task 2.** DELETE `--revise`, `--name`, case 2.12 and its mutation; DELETE Step 5 (the ask moves to S2a). `ask_text`
emits no `pin:` line; ADD `ask_pins(rows) -> {row key: pin}`. Case 2.6 becomes `the ask's text holds no pin and the
pins are returned beside it` (two row sets; no line of the text matches `pin:`). Its mutation becomes "`ask_pins`
omits the last row". Cases 12 − 1 = **11**. Mutations 7 − 1 = **6**. Pin 8 + 6 = **14**.

**Task 3** (retitled: *migrate the clean rows; apply an answer to its own row; the pending record*).

- DELETE `merge_answers`, `count_check`, the whole-run refusals in `decide`.
- Signatures: `migrate(text, record_or_None) -> (text, record)`; `apply(text, record, ask_path, ask_text) ->
  (text, record, skipped)`; `verify(base_text, head_text, record, edited) -> list[str]`; `pending_errors(text,
  record, base_record) -> list[str]`; `load_record(path)`.
- Cases kept as written: 3.1, 3.2, 3.4, 3.5, 3.7, 3.12. Rewritten in place:
  **3.3** `an answer reaches only a pending row whose pin still matches` (rows 2, 3 pending and answered, row 4
  answered but not pending → 2 and 3 rewritten, 4 skipped and named; at a second input only row 2 answered → row 3
  stays pending, no error);
  **3.6** `a second run touches no row that has its word` (`migrate` twice, at two texts);
  **3.8** `a clean row takes the map's word and any other row is left byte for byte and listed`;
  **3.9** `the written words agree with the base file's reading` (`verify` over a fixture: as written → `[]`; one
  word flipped open↔done → names the row; one pending row's bytes changed → names it; one count changed → names the
  value);
  **3.10** reads "before" through `parse` under the all-containing set;
  **3.11** `a pending row edited since its ask is skipped, and a deleted one is named` (row 2 edited → skipped, still
  pending; row 4 deleted → `pending_errors` names it with the disposition).
- New: **3.13** `the pending set only loses rows, and only to an answer or a deletion` (base {2,3}: head {2} with 3
  decided → `[]`; head {2} with 3 neither decided nor deleted → names 3; head {2,3,4} → names 4; base record absent →
  the "first record" sentence, not `[]`; base unreadable → raises);
  **3.14** `a decided row names an ask that answers it` (ask missing; ask present without the line; with it);
  **3.15** `a record with a repeated key is refused`;
  **3.16** `a re-run classifies only what the parser refuses` (record present; a new clean row gains its word, a new
  unsettled row joins `pending`, an existing worded row whose prose would now read differently is untouched).
- Cases 12 + 4 = **16**. Mutations: the plan's 8, with three re-aimed — 3.3's becomes "an answer for a row not
  pending is applied", 3.6's "a worded row is rewritten on a second run", 3.9's "`verify` skips the closed-reading
  comparison" — plus 4 new: the shrink clause accepts a larger set (3.13); `decided` is not checked against its ask
  (3.14); the record loader keeps the last repeated key (3.15); a re-run classifies every row (3.16).
  8 + 4 = **12**. Pin 14 + 12 = **26**.
- Add to `.github/workflows/ci.yml`: `--check` (every run), `--check --base` and `--verify --base` (PR-only).

**Task 4.** Unchanged: **4** cases, **2** mutations. (It reads `closed`, which a pending row still carries.)

**Task 5.** DELETE Step 0 and Step 3. The order inside the one commit: implement and move fixtures with
`_BS.PENDING` empty (strict everywhere, so the red run is complete); then `--migrate --write` on the real file;
then the real-file checks. Case 5.2 is rewritten per *R3-CX-7*. New: **5.14** `a pending row's card shows today's
reading and says it is undecided` (gen-backlog-page; a pending closed row and a pending open row; `data-state` is
neither of the four); **5.15** `the leading-tick refusal spares a pending row and no other` (check-docs; the same
row pending and not); **5.16** `a pending row waits on the owner by its marker` (goal-tree; pending row with the
unanswered marker → listed; the same text not pending → refused by the parser). The marker predicate that
`needs_owner` is today survives under the name `legacy_needs_owner`, used for pending rows and by `reasons`, and is
deleted in Task 7. Cases 13 + 3 = **16**. Mutations 10 + 4 = **14**: the three new cases' (the badge is drawn for a
worded row; the exemption spares every row; the marker is ignored for a pending row) and 5.2's reverted call site.

**Task 6.** DELETE Step 5 (the addendum). Replace it with: merge master, `--migrate --write`, `--check`; repeat
until the merge brings no new row; no owner step. New: **6.10** `a pending row is read by today's rule whatever its
first token` (`OPEN ✅ x` pending → closed, `state` None; not pending → refused; `open ✅ x` pending → closed; not
pending → `open`, not closed); **6.11** `the pending set is read at each call, and a suite starts with none` (rebind
`_BS.PENDING` between two calls; and with a record on disk listing row 13, the suite's own parse of a fixture row 13
`open x` gives `open`). Cases 9 + 2 = **11**. Mutations 5 + 3 = **8**: the pending test removed; the pending test
moved after the word test (6.10's third input); `PENDING` captured at import (6.11).

**Task 7.** PRECONDITION, first line of the task: `record.pending == []`, else STOP. Deletion list becomes: the
classifier, `owner_list`, `row_lines`, `row_pin`, `ask_text`, `ask_pins`, `migrate`, `apply`, `verify`,
`pending_errors`, `load_record`, `PENDING`, the three CI steps, `legacy_needs_owner`, and in `gen-backlog-page.py`
the pending branch with `status_closed` (`:1483`), `OPEN_MARKS` (`:1480`), the `"✅": "done"` entry of `SEVERITY`
(`:114`), `was` and `contradiction_errors` (`:1823`); cases 5.14–5.16, 6.10, 6.11 and their mutations go with them.
Case 7.1 per *R3-CX-8*. Cases **4**, mutations **4**, unchanged in number. `backlog_status.py` after the deletions:
the two mutations of cases 1.1 and 1.2, plus these four, 2 + 4 = **6**.

**Open questions.** Question 1 (the word map) and question 2 (the Item severity that replaces a tick) are shown to
the owner at the top of the S2a ask, because S2 lands the map's result on 820 rows before the owner sees it. Say so
in the plan; a changed map entry after landing is an ordinary edit of worded rows, checked by `parse`.

---

## Stop condition

- **For the review loop.** A fresh agent folds this change list. One Codex re-check follows. If that re-check
  reports a finding in the pending set, the gate or `--verify` that the fold itself caused, STOP and take it to the
  owner: a third thrash in one component is a design that does not fit, not a fold that needs care.
- **For the design.** S3 starts when `pending` is empty, and not before. If the set is not empty 14 days after the
  S2a ask, notify the owner once with the count; the legacy branch must not become permanent by silence.
- **What would refute this review.** A commit on master, after S2, in which a row outside `pending` is read by
  today's rule; or a row that left `pending` with no answer on file and no deletion. Gate clauses 3 and 4 are the
  observations.

---

## What this plan decided that is not written down

1. **That every answer must be valid at one commit.** Nothing in the spec asks for it. It came from putting the
   migration and the reader switch in one commit, and it is the root of the thrash.
2. **That the build waits for the owner.** S2 is "after the owner's answer". The spec says the owner decides "at
   row 2's build", not before code may land.
3. **Who may write `needs-you` on a new row after the migration.** The map never yields it and the owner list is
   its only source in the plan. A filer who needs the owner today writes the `NEEDS-OWNER` marker; the plan does not
   say what they write tomorrow. This one needs a sentence, and it may need the owner.
4. **That the word map is approved by being applied.** Open question 1 is unanswered, and the map decides 820 rows.
5. **That the Item severity replaces the tick** (Open question 2), likewise applied before it is answered.
6. **That "where CI sees it" was true of a one-off command.** It was asserted in Decision 8 and never checked
   against `ci.yml`.
7. **That the facet has no name in `CONTEXT.md`** until Task 7, three slices after the code starts using it, while
   "Status" there already means something else.
8. **That a pending row cannot be closed by ordinary work** — new with (c), listed here so it is decided on
   purpose.

---

## Verification — what this review ran, and what it did NOT

**Ran [M]:**

- `git log origin/master --since=14.days --format=%h -- docs/backlog.md | wc -l` → 73; without the path → 79; the
  same with `%at` for the gaps; the same per script for `goal-tree.py` (12), `gen-features-page.py` (6),
  `gen-backlog-page.py` (2), `check-docs.py` (0).
- A throwaway script (not committed) that loads `scripts/gen-backlog-page.py` by path, applies Decision 2's map,
  first-word rule and reasons (without the needs-you candidate) to `docs/backlog.md` at each of those 73 commits and
  compares `{row: hash of its line}` for the listed rows between neighbours → the 11 / 17 / 0 / 4 figures and the
  5 + 12 split. At `1c3281e71` it gives 910 rows, 820 clean (open 515, done 302, parked 3), 90 listed — equal to
  the plan's table at `adbac7b58`. **Bound:** it is a second implementation of the plan's prose, checked only by
  that equality.
- The same script: clean rows whose closed reading today differs from `word == done` → 0 of 820; pending numbers
  at or below 60 → nine, listed above.
- Read, with line numbers quoted above: `scripts/gen-backlog-page.py` 114, 1480–1502, 1823, 2610–2640;
  `scripts/goal-tree.py` 2235, 2354, 2381–2385; `scripts/gen-features-page.py` 939–975;
  `scripts/check-page-types.py` 257; `.github/workflows/ci.yml` 1197–1233; the spec's §4.

**Did NOT run:**

- No line of the recommended design was built. The parser's pending branch, `--apply`, the gate and `--verify` are
  specified, not executed; every claim that they work is **[I]**.
- `STATE_SHOWN_JS` was not emitted or run under `node` (local `node` is v20.18.2; CI's is 22).
- `readers_agree` and its six-entry table were not run; the DROP and ADD rows are derived from the readers'
  docstrings and signatures, not from running them.
- No mutation was run. The case and mutation totals are arithmetic over the plan's stated numbers.
- Whether the CI job that runs the `gen-backlog-page` suite has `node` was not checked.
- The 54 % and 79 % figures assume a steady arrival rate; 14 days of history cannot confirm that.
- Rounds 1 to 3 were read; the plan's Task 5 Step 8 prose rewrite and its fixture inventory were not re-examined.
