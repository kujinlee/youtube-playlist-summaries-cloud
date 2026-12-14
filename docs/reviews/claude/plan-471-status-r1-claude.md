Reviewed head: e3a5456364fe080f2d501f179642007d9f00b8ae

# plan-471-status r1 — Claude half (adversarial plan review)

**Subject:** `docs/superpowers/plans/2026-12-13-backlog-status-facet.md` (backlog #471, the backlog status facet)
**Reviewed at:** `e3a5456364fe080f2d501f179642007d9f00b8ae` (branch `plan-471-status`)
**Governing spec, not re-litigated:** `docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md` §4, §10 Q1;
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` (`status: needs-you` vs NEEDS YOU vs `needs_owner`).

## What I ran

- A re-implementation of the plan's classifier (Decision 2's map, Task 1's `first_word`/`reasons`) over the real
  `docs/backlog.md` through `gen-backlog-page.parse`, in the scratchpad (outside the repo).
- A re-implementation of `first_word` with and without the "stop at first `)`" mutation, over case 1.5–1.7's inputs.
- Greps for every reader of the Status column and the Item ✅ across `scripts/`, `.claude/hooks/`, `tests/`,
  `.github/workflows/`; read `goal-tree.needs_owner`, `gen-backlog-page.status_closed`/`parse`,
  `check-fixture-variation.population_drift`, `check-explain-wave1.TARGETS`, and the CI steps that call them.
- Ran `python3 scripts/check-fixture-variation.py` (OK at HEAD: 3252 parameters, 122 files).

## Measured counts — reproduced

Every count in *What was measured* reproduces at HEAD: 910 rows (907 + 3); 365 read closed; 360 Item cells lead ✅;
clean `open` 513 / `done` 309 / `parked` 3 = 825; owner list 85 = unmapped 56 (31 closed, 25 open) + tick 25 (all
closed) + done-word-reads-open 2 (backlog #822, backlog #845) + candidate-only 2 (backlog #2, backlog #384); NEEDS-OWNER
open rows backlog #2, #86, #306, #307, #384, 9 rows anywhere; 10 rows already lowercase `open`; 12 "no word"; 350
single-glyph `(was …)`, 2 other (backlog #231, #335), 8 none; 38 Item cells with a later ✅, 19 not leading. Row
numbers are unique across both tables (no answer-line ambiguity).

The "12 no word" count holds only under a `re.match` reading of "returns the first run of `[A-Za-z]…`": the 12 are
cells whose first alphanumeric is a date (`✅ 2026-12-10 (branch …)` ×9, backlog #836–#914; `⟳ 2026-08-27 — THREE …`;
`⟳ **2026-10-25 PARTLY …`; `⟳ 2026-10-24: PARTLY …`). A `re.search` reading gives 0 no-word rows and the words
LANDED/BRANCH/THREE/PARTLY instead. The owner total (85) is the same either way. See L1.

## Findings

### H1 — High — every needs-you candidate is an ANSWERED row, and the recommended option turns all five into `needs-you`
**Where:** Task 1 Interfaces, `reasons` → `needs-you-candidate`; Task 2 `owner_list.proposed`; Task 2 `ask_text`'s
`- confirm every proposed value [recommended]`; case 1.13; Open question 5.
**Scenario:** the candidate rule is "the Status cell holds `NEEDS-OWNER` and the row does not read closed". All five rows
it selects carry `NEEDS-OWNER answered` after their last marker (measured: backlog #2 "answered — the owner chose
(selection card A)", #86 "answered — MOOT", #306 "answered — already decided 2026-10-29", #307 "answered — the owner chose",
#384 "answered — the walkthrough was done"). That is why `goal-tree.needs_owner` is true for 0 rows today (the plan's own
table). The proposal for these rows is `needs-you`; if the owner takes the recommended `all proposed`, S2 writes
`needs-you` on five settled rows, and after Task 6 the goal tree's NEEDS YOU lists five already-answered decisions where
today it lists none — the regression the 12-02 spec's predicate swap was supposed not to cause. Case 1.13 cannot catch it:
it has no `answered` input.
**Fix:** derive the candidate (or at least its PROPOSAL) from the existing predicate — call `goal-tree.needs_owner`
(one rule, one place) — so an answered marker proposes `open` (or `done` if it reads closed) and is listed under its own
reason, e.g. `answered-marker`, for the owner to confirm. Add a case: an open row with `NEEDS-OWNER answered — …` is not
proposed `needs-you`; with a mutation dropping the `answered` test, `expect` that case. Correct Open question 5 ("5
measured" → "5 marked, 0 unanswered").

### H2 — High — Task 4 cannot be green on its own: the parser's own self-test parses the real, unmigrated backlog
**Where:** Task 4 Step 3 ("Run every suite again. Expected: all pass. `docs/backlog.md` itself is still unmigrated, so
`python3 scripts/gen-backlog-page.py` on the real file now prints `REFUSED:`"); Slices ("Task 3 and Task 4 … may run in
parallel").
**Scenario:** `gen-backlog-page.py`'s self-test calls `parse(BACKLOG.read_text().splitlines())` on the REAL file (self-test
body, e.g. the cases near offsets +363, +381, +393, +448, +505 after `_self_test`'s start); `goal-tree.py`,
`check-features.py`, `check-backlog-closure.py`, `brief-compose.py`, `check-page-types.py`,
`check-reference-namespace.py`, `check-shipping-sets.py`, `gen-goals-page.py` self-tests also reference the real backlog.
Once Task 4 adds the refusal, every one of those real-file cases raises `ShapeError` until Task 5 Step 3 migrates the file.
"Expected: all pass" is unreachable, and Step 2's licence ("a case that asserted the OLD reading … is deleted") invites a
builder to delete real-file cases to reach green. The Task 4 review round would also run on a red tree.
**Fix:** reorder S2 so the data lands before the refusal: Task 3 (pure migration code) → migrate the file with a parser
that READS the facet but does not yet refuse (Task 4 minus the refusal) → then turn the refusal on in the same branch.
Or keep the order and replace Step 3's expectation with the exact list of real-file cases that are red, each marked
"red until Task 5 Step 3, do not edit", and forbid deleting them.

### H3 — High — missed consumers: the component map, the shipping-set closure and the explain-wave-1 closure targets
**Where:** *Every reader* table; Task 1/4/5/6 Files lists; Global constraints.
**Scenario:** CI runs `check-shipping-sets.py --map docs/marketplace/components.json` ("component map has zero gaps"),
`--closure docs/marketplace/shipping-sets.json`, and `check-explain-wave1.py --run --require …closure-generator,
closure-runner…`. `check-explain-wave1.TARGETS` pins the exact component closure of `gen-features-page` (11 components,
includes `gen-backlog-page`) and of `regen-pages` (21, includes `gen-backlog-page`, `goal-tree`, `check-docs`); its
history comments show every new import has needed an edit ("imports ask_answerer.py … 9 -> 10"). The moment
`gen-backlog-page.py` (Task 4), `goal-tree.py` (Task 6) or `check-docs.py`/`check-backlog-closure.py` (Task 5) imports
`backlog_status.py`, the closures gain a component the expects and the declarations do not name: three CI steps go red.
`docs/marketplace/shipping-sets.json` already lists `gen-backlog-page.py` and `goal-tree.py` in a package, so the new
module must ship with them.
**Fix:** add to Task 4 (the first importer) and Task 6: register `scripts/backlog_status.py` (and its mutation manifest)
in `docs/marketplace/components.json` and `shipping-sets.json`, update `check-explain-wave1.TARGETS` expects and counts,
and run the three CI commands above as a step with expected output.

### M1 — Medium — missed consumer: `check-fixture-variation.py` (in CI) pins the parameters the plan deletes and will flag the new module
**Where:** *Every reader* table; Tasks 1, 5, 6 Files.
**Scenario:** `scripts/check-fixture-variation.py` keeps per-script key sets: `contradiction_errors.rows` (in the
`gen-backlog-page.py` entry), `row_markers.text` (check-backlog-closure), `load_rows.text` (check-group-claims),
`backlog_marker_errors.label/.lines/.ok_lines` (check-docs), `needs_owner.row` (goal-tree). Task 5 deletes
`contradiction_errors` and rewrites `row_markers`; a pinned name that stops being examined is refused. And a new
`scripts/backlog_status.py` with a `_self_test`/`self_test` function is an ARRIVAL (`population_drift`: "newly discovered
and not pinned", exit 1), and every parameter of every new PURE function must be varied by two cases or exempted.
**Fix:** list `check-fixture-variation.py` in Task 1 (add the new file's key set), Task 5 and Task 6 (remove/rename the
pinned keys), and run `python3 scripts/check-fixture-variation.py` in each task's verification step.

### M2 — Medium — case 3.9 is kept after Task 7 deletes everything it needs
**Where:** Task 7 Files ("delete `WORD_MAP`, `first_word`, `classify`, `reasons`, … `migrate_line`'s idempotence check is
deleted with `migrate`, keep case 3.9 and the record reader"); Decision 8; case 3.9.
**Scenario:** case 3.9 re-derives the counts "from `git show <commit>:docs/backlog.md` plus the recorded answers" — and
`commit` is the commit the migration READ (pre-migration). Re-deriving needs `classify` (for clean rows), `decide` and
`migrate`, all deleted in Task 7. After Task 7 the case either cannot run or is rewritten to read the record against
itself (which is the mutation Task 3 Step 4 names). Spec §4's falsifier ("row 2's test pins the per-value counts") then
has no live test.
**Fix:** make the record also carry the POST-migration commit (the commit that wrote `docs/backlog.md`), and have the
surviving case count first words of `git show <post>:docs/backlog.md` through `parse` (no rule needed) against the
recorded counts. Keep the re-derivation from the rule only while the rule exists (S2), and say so in Task 7.

### M3 — Medium — the "stop at the first `)`" mutation survives case 1.6
**Where:** Task 1 Step 4, mutation "the skip stops at the first closing parenthesis"; case 1.6.
**Scenario (run):** with depth counting, `(was OPEN (see PR 12)) FIXED` → `FIXED`; with the first-`)` mutant the remainder
is `) FIXED`, the next strip removes `)`, and the result is again `FIXED`. `(was OPEN FIXED` → `""` both ways. The mutation
survives, so Task 1's FAILS IF trips on the plan's own manifest.
**Fix:** use an input where text sits between the inner and the outer `)`, e.g. `(was OPEN (see PR 12) then BUILT) FIXED`
→ `FIXED` (mutant: `then`).

### M4 — Medium — the 4.8 mutation cannot be killed by 4.8
**Where:** Task 4 Step 4, "the message lists a literal instead of `STATUSES` (4.8's)"; case 4.8.
**Scenario:** 4.8 checks the message "holds each value, in order" compared with `backlog_status.STATUSES`. A literal holding
the same four words in the same order produces the same message: the mutant survives in `gen-backlog-page`'s suite. (Case
1.2 in `backlog_status.py` would see the literal, but the harness runs the named script's suite and `expect` names 4.8.)
**Fix:** in 4.8, temporarily rebind the `STATUSES` that `gen-backlog-page` reads to a different tuple (e.g. with a fifth
value) and assert the message changes with it; or drop this mutation and rely on 1.2.

### M5 — Medium — case 1.2 forbids the independent literal the suites are told to write
**Where:** Decision 1 / case 1.2 ("an AST walk of every `scripts/*.py` except `backlog_status.py` finds no tuple, list, set
or frozenset literal holding all four words"); cases 4.1, 5.1–5.3, 6.5, 7.1.
**Scenario:** cases 4.1 ("four rows, one per value"), 5.1, 5.2 and 6.5 are naturally written as a loop over
`("open", "parked", "needs-you", "done")` in the self-test of `gen-backlog-page.py`, `goal-tree.py`,
`check-group-claims.py` — and this repository's own rule for a case over a set is to loop an INDEPENDENT literal, never the
code's own set. Case 1.2 then goes red over a test fixture, and the builder either rewrites the fixtures to iterate
`STATUSES` (the case then cannot fail on a missing value) or weakens 1.2. Conversely 1.2 does not see a dict, a
`"open parked needs-you done".split()` or a regex alternation, so it is both too strict and too loose.
**Fix:** scope 1.2 to module-level code outside self-test functions (skip any function in `SUITE_NAMES` and its nested
defs), and say in Decision 1 that test fixtures are expected to hold an independent literal.

### L1 — Low — `first_word`'s Interface is ambiguous in two places a builder must guess
**Where:** Task 1 Interfaces, `first_word`.
(a) "Strips leading characters that are not letters or digits … then any leading `(was …)`": `(` is not a letter or digit,
so the literal reading strips it and `(was OPEN) DONE` returns `was` (run: case 1.5 fails). Case 1.7 (`(partly) DONE` →
`partly`) needs the `(` stripped when it is not `(was`/`(filed`. (b) "returns the first run of `[A-Za-z]…`": `re.match`
(the measured 12 no-word rows) vs `re.search` (0). Fix: write it as an algorithm — strip characters that are neither
alphanumeric nor the `(` of a `(was`/`(filed` opener; skip the parenthetical by depth; repeat; then `re.match` at the
position. Optionally (owner's call on the ask, not the plan's) note that 9 of the 12 no-word rows are
`✅ <date> (…)` closed rows, so a "skip a leading ISO date" step would shrink the owner list by 12.

### L2 — Low — Decision 3 and `read_answers` disagree about what "explicit" means
Decision 3: the migration refuses "unless every owner-list row … has an explicit answer line". Task 3 `decide`: an owner
row with no line takes its proposal when `- all proposed` is given. `all proposed` is an explicit owner line, so it is
not the default spec §4 forbids — but Decision 3 should say "an explicit answer line, or the owner's `all proposed` line
plus overrides", so a reviewer does not read the two as contradicting. (H1 is why the recommendation matters.)

### L3 — Low — Task 5 Step 7's grep is narrower than the rule it rewrites
`grep -rn "✅ (was" …` misses `docs/backlog.md:16` ("On close, replace the marker with ✅ and keep the …"),
`docs/process-checklists.md:1187` (the `check-backlog-closure` row describing the Item-cell reading) and the skills under
`.agents/skills/` (the `needs-you` skill lives there, not under `.claude/skills/`). Fix: grep `✅` near `backlog`/`row`/
`close` in those trees, and include `.agents/skills`.

### L4 — Low — between S2 and S3 two readers disagree with the facet for owner-flipped rows
`check-group-claims.load_rows` reads "closed iff ✅ in the Status cell" until Task 6. A row the owner decides against its
✅ (a tick-contradicted row answered `open`, or backlog #822/#845 answered `done` with no ✅) reads differently on the
group-claims check and the page until S3 merges — the FAILS IF "any page shows an item's state that differs" is
knowingly false for that window. Fix: state the window under Slices, or move `load_rows`'s switch into S2 with the other
✅ readers (it is a five-line reader).

### L5 — Low — Task 6's second mutation is not an edit a builder can apply
"it ignores `state` for closed rows only (6.3's)" names no concrete edit to `needs_owner(row) = row["state"] == NEEDS_YOU`.
Fix: e.g. `needs_owner` returns `row["state"] != "open"` (a `parked` row then waits) → 6.3.

## Checked and found sound

- **No fifth value; no default:** the parser refuses outside `STATUSES` (4.2–4.4, 4.9); `needs-you` is never mapped
  (1.3 + mutation); an undecided row refuses (3.3, naming all). `all proposed` is an explicit owner act (L2).
- **Owner gate placement:** S1 holds no `docs/backlog.md` line (Task 2 Step 5 check); S2 starts after the answer; the
  migration refuses rows added after the ask (3.3, Task 5 Step 3/8 STOP).
- **Open-set property (3.10):** by construction every CLEAN row's reading is unchanged — clean `open`/`parked` rows have
  no ✅ in Status (so read open today), clean `done` rows read closed (the reverse is a listed reason). Measured, not only
  argued: the 825 clean rows split exactly so.
- **Other mutations** in Tasks 1–3, 5, 7 each change an output their named case asserts (checked by reading the case
  against the edit).
- **Readers via `parse`:** `gen-features-page` (reads `was`, `sev`), `gen-goals-page`, `brief-compose`, `check-features`
  are covered; `batch-ci`'s `rows` resolver merges row text and does not read state.

VERDICT: NOT CONVERGED
