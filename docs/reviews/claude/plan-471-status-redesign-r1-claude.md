Reviewed head: 2a212636940b826fdbceca7d0bb512d724206cac

# Plan backlog #471 (status facet) — redesign round 1, Claude half

**Subject:** `docs/superpowers/plans/2026-12-13-backlog-status-facet.md` at `6f50557d6` (fold `3c1d40532`, design (c),
"a pending set that only shrinks"). **Reviewer:** Claude (adversarial design review). Findings on the old design were
not reopened. Open question 5's reading of the spec's parser falsifier was not re-litigated.

## Summary

The pending-set mechanism holds up. The row key (`section/num`) does not change when other rows are added, moved or
edited. A deleted row is caught by clause 1, and a renamed section or a row moved to another section fails loudly,
because the strict parser then refuses the row once it has no word. Every sum I checked is correct (listed under
*Checked and correct*). I found no leftover of the removed machinery outside the deliberate history line (lines
11–13). I ran both harnesses: every mutation named for case 5.2 and case 7.1 turns its case red.

The design's weak points are in how it is wired, not in the idea:

- **H1.** The pending binding depends on Python module identity, and the plan never pins that down. Run as
  `python3 scripts/backlog_status.py`, the script's own `bound_pending` will not reach `parse`.
- **H2.** Task 3's cases and the `--write` re-read need the parser branch that only Task 5 adds.
- **H3.** Task 5's red run uses a parser that does not yet refuse, so the list it measures is incomplete. That list is
  what Decision 11's binding coverage and Task 6's scope are built on.
- Clauses 2 and 4 of the gate prove that an answer is on file. They do not prove the row's word *is* that answer.

## Findings

### H1 (High) — `bound_pending` rebinds a different `backlog_status` module from the one `parse` reads, in the CLI and in this script's own suite

**Where:** Decision 9 (line 228), Decision 11 (lines 244–250); Task 1 Interfaces (line 342: `backlog_status` loads
`gen-backlog-page` by path); Task 3 Interfaces (`classify_rows` at line 511, the CLI at lines 540–544).

**Failing scenario.** `python3 scripts/backlog_status.py --migrate --write` runs the module as `__main__`. That module
loads `gen-backlog-page` by path, and from Task 5 `gen-backlog-page` gets `_BS` with `import backlog_status`. That
import creates a SECOND module object named `backlog_status`, which loads `PENDING` from the record again.
`classify_rows` runs `bound_pending(EVERY_ROW)` on `__main__.PENDING`, but `parse` reads `backlog_status.PENDING`. The
classifier therefore reads every unworded row strictly:

- at Task 5, `state = None` and `closed = False` for all of them, so every DONE row looks like `done-word-reads-open`;
- after Task 6, every unworded row is refused.

The same split hits the suite. `python3 scripts/backlog_status.py --self-test` binds `frozenset()` on `__main__`, and
the binding never reaches the parser (cases 3.3, 3.10, 3.11, 3.13, 3.16).

A second route causes the same split. If `gen-backlog-page` obtains `_BS` by the house's load-by-path pattern (the
pattern the plan prescribes for every other cross-script load), each `goal-tree._sibling("gen-backlog-page")` gets a
fresh `backlog_status`. `_sibling` re-imports on every call outside a sweep (`scripts/goal-tree.py:214–228`). Each fresh
copy holds the REAL record's `PENDING`, whatever goal-tree's suite bound.

`verify` (iii) would probably catch the classifier case loudly. The suite case could pass or fail depending on whether
the fixtures' numbers fall in the real pending set.

**Fix.** Add to Decision 9 or Decision 11 a sentence that `_BS` is always the single `sys.modules["backlog_status"]`:

- `gen-backlog-page`, `goal-tree`, `check-docs`, `check-group-claims` and `check-backlog-closure` use a plain
  `import backlog_status as _BS`, never a load by path;
- `backlog_status.py`'s `main` runs through that same module (for example
  `sys.modules.setdefault("backlog_status", sys.modules["__main__"])` before it loads any sibling, or `main` calls
  `import backlog_status as _self` and binds on `_self`).

Add one case per entry point: from the CLI's own process, and from goal-tree's suite through `_sibling`, bind `PENDING`
to `{Items/1}` and assert that `parse` reads row 1 by today's rule. Add a mutation: the `setdefault` line removed.

### H2 (High) — Task 3 needs a parser that only exists after Task 5, but S2's order is 4, 3, 5, 6

**Where:** Slices (line 285, "4, 3, 5, 6, in that order"); Task 3 case 3.10 (line 557); Task 3's `--migrate --write`
re-read (lines 540–542); Decision 8 (iv) (line 213).

**Failing scenario.** At Task 3, `parse` has no pending branch and no `state` key, so `bound_pending` changes nothing.
Case 3.10 says "after (`migrate` then `apply` one answer, `parse` under the record's set)". Take a clean fixture row with
Status `FIXED 12-01` and Item `✅ (was 🟡) **T**`. Today's parser reads it closed through `sev == "done"`. After
`migrate_line` the Item is `🟡 **T**` and the Status is `done FIXED 12-01`, which has no ✅. Today's parser then reads it
OPEN. The symmetric difference contains a row that is not in `decided`, so 3.10 is red at Task 3.

If the builder picks fixtures that avoid that shape, 3.10 passes for an ambient reason. The `--write` re-read
("re-reads the file through `parse` under the new record's set and compares per-value counts") cannot count per-value
states at all, because `state` does not exist yet.

**Fix.** Pick one:

- (a) move `parse`'s pending branch and the non-refusing `state`/`prose` keys into Task 3. They are inert while no
  record exists, so S2's mergeability argument still holds;
- (b) keep the order, defer case 3.10 and the re-read's count comparison to Task 5, and say so in Task 3's Steps.

(a) is simpler, because Task 3's own suite then exercises the real reader.

### H3 (High) — Task 5's red run uses a parser that does not refuse, so the suite list, Decision 11's binding list and Task 6's file list are all incomplete

**Where:** Task 5 Step 1 (lines 743–747) and Step 2 (lines 748–752); Task 6 Files (lines 810–811) and Step 3 (lines
836–837); Task 5 FAILS IF ("a suite that reaches `parse` runs without binding the pending set", line 802).

**Failing scenario.** At Task 5, a non-pending row with no word reads `state = None` and `closed = False`. It is
refused only from Task 6. So a fixture row with Status `OPEN x` reads open under both rules, and the suites holding such
rows stay green at Task 5. By the plan's own grep, `check-features.py` has 18 status-cell rows and `batch-ci.py` has 14.

Those suites are left off the red list, so they get no `bound_pending(frozenset())` entry (Step 2 adds it only "to every
suite on the red list"). At Task 6 the refusal turns them red. Task 6 Files names only `gen-backlog-page.py` and its
manifests, and its Step 3 expects every self-test to PASS, so the builder has to edit an unplanned set of files.

Even after their fixtures are repaired, those suites run unbound. A fixture row numbered 13, 17, 20, … would then be
read by today's rule under the real record, and its reading would change over time as the owner answers rows. Nothing
mechanical checks the FAILS IF clause about unbound suites, and case 6.11 covers only `gen-backlog-page`'s own suite.

**Fix.**

- Define the binding set statically, not by a red run: every script whose module loads `gen-backlog-page` (a grep for
  `gen-backlog-page` in `_sibling(`/`spec_from_file_location` calls). List it in Task 5 Files.
- Do Step 1's measurement with a temporary strict switch (the Task 6 refusal behind a flag), so the red list is the
  full list.
- Better still, remove the class instead of auditing it. Load `PENDING` empty by default, and from the record only
  through an explicit `load_pending()` that each real-file entry point calls (`main` of `gen-backlog-page`,
  `goal-tree`, `check-docs`, `backlog_status`). A suite then cannot see the real record unless it asks to.
- Either way, add Task 6's real file list (every fixture file the strict run turns red).

### M1 (Medium) — the gate proves that an answer is on file, not that the row's word is that answer

**Where:** Decision 10 clauses 2 and 4 (lines 235–238, 242–243: "no pending row can acquire a word without an answer on
file").

**Failing scenario.** The owner answers backlog #N `parked` in ask A. A later PR (an agent by hand, or a botched rebase
of the S2b apply PR) writes `done` on row N, removes N from `pending` and sets `decided[N] = A`. Clause 2 finds a
`- backlog #N:` line in A, clause 4 finds N in `decided`, and the gate passes. The row's word contradicts the owner's
answer: the "no default" property broken by a substitute rather than a default.

**Fix.** In clause 4, for each key that left `pending` and is still in the file, require the head line to equal
`migrate_line(base_line, answer)`, where `answer` comes from `read_answers` of the ask named in `decided` — the
PR-only shape of `verify` (ii). Add a case to 3.13: a key moved to `decided` with a word that differs from the answer
gets named. Add a mutation: the comparison removed.

### M2 (Medium) — a pending row edited to begin with a facet word is read by today's rule, so the page contradicts the row

**Where:** Decision 6 ("The pending test comes FIRST", line 188); Open question 8 (lines 1002–1007); Task 5 Step 7's new
preamble (lines 787–789).

**Failing scenario.** After S2 the preamble teaches the four words. An agent closing pending row 31 writes
`done BUILT 12-01 — merged in PR 900` with no ✅. The row is still in `pending`, so today's rule reads it: no ✅, Item
does not lead with ✅, so OPEN. The page shows `undecided-open`, every reader says open, and the row's first word says
`done`. That is the backlog row's own FAILS IF ("any page shows an item's state that differs from the backlog row's
status"). No gate fires: the pin mismatch only shows up later, as a skipped answer.

**Fix.** Add a PR-only clause 5: a key pending on both sides whose head first token is in `STATUSES`, while its base
first token was not, is an error ("a pending row gets its word only through `--apply`; to close it now, use today's ✅
convention (Open question 8) or answer it"). Add a case to 3.13. Alternatively, have `parse` raise on that shape. The
PR-only clause is narrower and does not touch the 10 rows that legitimately begin `open`.

### M3 (Medium) — an answered ask is append-only, so a prose note under `## Answer` either blocks the apply or turns master red for good

**Where:** Task 3 `read_answers` (lines 514–517: "a line in no recognised form after `## Answer`" RAISES); Decision 10
clause 2 (line 235: runs on EVERY CI run); `.agents/skills/needs-you/SKILL.md:50–58` (the answer is free prose, and "a
later change of mind is another note appended below the answer, never a rewrite of it"); `check-ask-store` (the store
only grows).

**Failing scenario.** The coordinator follows the needs-you skill and writes `## Answer` followed by
`The owner answered by selection card, 2026-12-20.` and then the `- backlog #N:` lines. `read_answers` raises on the
prose line, so the whole apply refuses.

Worse: after a successful apply, the owner changes their mind and the coordinator appends `- backlog #31: done` below,
as the skill instructs. If clause 2 reads the ask through `read_answers`, it now raises on "row answered twice". It does
so on every CI run, on every branch, and the ask cannot be edited back, because the store only grows.

**Fix.** Pin this down in Decision 10 and in `read_answers`:

- clause 2 uses a tolerant scan, presence of a `- backlog #N:` line, and never raises on the rest of the ask;
- `read_answers` ignores lines that do not begin `- backlog #`, and refuses only malformed `- backlog` lines;
- a change of mind is answered in the NEXT ask, never in an applied one. Task 5 Step 7 says so in the needs-you skill
  and in the ask's grammar text.

Add cases: a prose line under `## Answer` is ignored; a duplicate line appended to an already-applied ask does not make
`--check` fail.

### M4 (Medium) — case 6.11's second input cannot fail, and its setup cannot be built

**Where:** Task 6 case 6.11 (line 832); its mutation "`PENDING` captured at import (6.11's)" (line 843).

**Failing scenario.** The fixture row 13 `open x` reads `open` (not closed) under the strict rule AND under today's
rule. So whether the suite binds `PENDING` empty or reads the real record (where `Items/13` is pending), the expected
"the fixture row reads `open`" holds. Removing the suite's entry binding leaves 6.11 green. "With a record on disk
listing `Items/13`" also cannot be arranged inside a running suite: `PENDING` is loaded at import from a fixed path.

**Fix.**

- Use a fixture whose two readings differ: `open ✅ x` reads closed with `state None` by today's rule, and `open`, not
  closed, strictly.
- Make the record part explicit: write a temp record and load it through `load_record` into a fresh `PENDING`, or (with
  H3's `load_pending()`) call the loader against the temp path.
- Add a mutation, "the suite's entry `bound_pending(frozenset())` removed", whose expect is 6.11's title.

### M5 (Medium) — `gen-features-page` reading `state` miscounts a pending closed row as an open gap

**Where:** inventory row for `gen-features-page` (line 136: "reads `sev` and `state`"); Task 5 case 5.6 (line 680).

**Failing scenario.** Pending row 54 reads closed today (Status `✅ shipped`), so its `state` is `None`. If the open-gap
count is written as `state != "done"` (Task 7's projection, line 892), row 54 is counted open on the features page while
the backlog page shows it `undecided-closed`. Neither 5.6 (worded rows only) nor any other case catches this during the
window.

**Fix.** During the window `gen-features-page` reads `closed` for openness. Only Task 7, after the set is empty,
switches to the projection. Add a case to 5.6: a pending row that reads closed is not an open gap. Add a mutation: open
gaps read `state != "done"`.

### M6 (Medium) — Open question 6 says a new row joins `pending` after S2, which Decision 6 and clause 3 forbid

**Where:** Open question 6, lines 992–994 ("After S2, a new row without one of the four words is classified at the next
`--migrate`: an unanswered marker makes it a candidate, and it joins `pending`"). It contradicts Decision 6 (line 183,
"nothing enters it after landing"; lines 197–198) and Decision 10 clause 3.

**Failing scenario.** A filer reads Open question 6 and runs `--migrate --write` on a post-S2 PR. `migrate` (Task 3)
happily adds the row to `pending`, and the PR goes red on clause 3. The plan contradicts itself, and `migrate` gives no
hint that it is S2-only.

**Fix.** Rewrite the bullet: after S2 a new row without one of the four words is refused by the parser, and its filer
writes the word. Make `migrate` refuse when the record's `build_commit` is an ancestor of `origin/master`, or give it an
explicit `--s2` flag, with a case.

### M7 (Medium) — Open question 5 asks the owner about one sentence of the spec, but design (c) also departs from two others

**Where:** Open question 5 (lines 987–989); spec `docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md`
§4: "**The owner decides, at row 2's build,** every row the rule cannot settle" and "The Item cell's `✅` is removed".

**Scenario.** Under design (c) the owner decides AFTER row 2's build (S2) lands. Pending rows keep their Item ✅ until
they are answered, and that can be indefinite (the stop condition only notifies). Open question 5 quotes only the
parser falsifier. The owner can confirm it and still not have agreed to the timing change. This is not a re-litigation
of Open question 5's reading: it covers two spec sentences Open question 5 does not name.

**Fix.** Extend Open question 5 to quote all three sentences and ask one confirmation covering them.

### L1 (Low) — the filter buttons' counts are not defined for `undecided-*` rows

**Where:** Task 5 (line 646: "`build` counts from `state`, pending rows counted apart"); case 5.3.

**Scenario.** The open filter shows `undecided-open` cards (through `stateShown`). If the "open (N)" label counts only
`state` in the three open values, the label and the visible cards differ by the number of pending rows.

**Fix.** Derive each button's count from `state_shown(filter, card_state)` over the cards. Add a pending row to case
5.3's second input.

### L2 (Low) — `record["asks"]` is keyed by the PATH string as typed

**Where:** Task 3 CLI (lines 542–544).

**Scenario.** `--ask --write ./docs/asks/x.md` followed by `--apply --ask docs/asks/x.md` skips every row as `not in
this ask`.

**Fix.** Normalise to the repo-relative POSIX path in both flags (and in clause 2). Add a case.

### L3 (Low) — "no owner gate" for S2, yet Open questions 5 and 6 are "the owner's before S2 merges"

**Where:** line 9 ("No slice waits on the owner"), line 285 ("No owner gate"), line 959 ("Questions 5 and 6 are the
owner's before S2 merges"), line 989.

**Fix.** Say which one it is. If the owner's confirmation gates S2's merge, that is a HOLD, and the Slices table should
say so.

### L4 (Low) — case 5.16's expected value changes at Task 6, but Task 6 does not list editing it

**Where:** case 5.16 (line 690: "refused by the parser (after Task 6) or `state` `None` and not listed (at this
task)"); Task 6 Steps.

**Fix.** Add "re-point case 5.16's second input to the refusal" to Task 6 Step 1, or make 5.16 assert only the pending
half and leave the refusal to 6.2.

### L5 (Low) — when two asks list the same row, the first apply wins, however old its answer

**Where:** Decision 3; Task 3 `apply`.

**Scenario.** Row 40 is listed in ask A (unanswered for a while) and again in ask B, where the owner answers `parked`.
A late answer `done` in A, applied first, settles the row and turns B's answer into a skip. The pin still matches,
because the row did not change.

**Fix.** Skip as `asked again later` an answer from ask A for a row that a later ask in `record["asks"]` also lists.
Add a case to 3.3.

### L6 (Low) — case 5.2's harness lets a failing `node` crash instead of reporting

**Where:** case 5.2's harness (line 720, `check=True`).

**Measured (node v20):** a syntax error in the emitted function raises `CalledProcessError` out of `case_5_2`, with no
sentence. **Fix:** catch it and return `["node failed: <stderr>"]`.

The BOUND sentence at line 736 ("A call with swapped arguments would pass") is wrong in the safe direction. I ran
`stateShown(st, f.state)`, and the harness reports `call site not exactly once`. Correct the sentence: a call written
any other way is a false red, never a false green.

### L7 (Low) — where the record path resolves from is unstated

**Where:** Decision 9 (line 228: loaded "at import").

**Fix.** Resolve `scripts/backlog-status-migration.json` from `pathlib.Path(__file__).parent`, never from the current
directory. Otherwise a run from another directory sees "no record" and reads every pending row strictly.

## Checked and correct

**Sums:**

| Total | Sum | Result |
|---|---|---|
| New cases | 15 + 11 + 16 + 4 + 16 + 11 + 4 | 77 |
| New mutations | 8 + 6 + 12 + 2 + 15 + 8 + 4 | 55 |
| Task 3 mutations, counted one by one | — | 12 |
| Task 5 mutations | 6 (gen-backlog-page) + 2 (check-docs) + 1 (gen-features-page) + 6 (goal-tree) | 15 |
| Task 6 mutations | — | 8 |
| `backlog_status.py` pins | 8 → 14 → 26 → 26 − (6 + 6 + 12) + 4 | 6 |

Of Task 1's 8 mutations, 6 are anchored in deleted code; "a fifth value" and "the case walk" stay. The cases deleted in
Task 7 are 13 + 11 + 16 + 3 + 2 = 45.

**Measured table:**

| Check | Sum |
|---|---|
| Clean rows plus the owner list | 515 + 302 + 3 = 820; 820 + 90 = 910 |
| The owner list by first reason | 56 + 25 + 2 + 0 + 7 = 90 |
| `unmapped` rows | 31 + 25 = 56 |
| The first-word frequencies | 910 (with 18 singletons) |
| Words mapped to `open` | 368 + 121 + 50 + 1 = 540; minus 515 clean = 25 `contradicted-by-tick` |
| Words mapped to `done` | 311 = 302 clean + 2 + 7 |
| Words mapped to `parked` | 3 |
| Unmapped words | 910 − 540 − 311 − 3 = 56 |
| Item cells leading with ✅ | 350 + 2 + 8 = 360 |

**Harnesses run:**

- Case 5.2 (node v20). The model page gives `[]`. Each named mutation is reported: `state_shown` treating `parked` as
  closed, the JS built from a literal, and the call reverted (two sentences). Extra probes: dropping `undecided-closed`
  from the JS gives `node differs`; `node` absent gives `CANNOT RUN: node`.
- Case 7.1, with stand-in readers. The real table gives `[]`, and all 12 DROP and ADD stubs name their reader and row.
  I checked that `goal-tree.row_fates` keys every Items row (`None` for a live row; `scripts/goal-tree.py:2354–2378`),
  so the universe claim for `closed_rows` holds.

**Leftovers:** a grep for `pre_facet`, `pre-facet`, `--revise`, `revises`, `--name`, `merge_answers`, `list-commit`,
`pin:`, `addendum`, `count check`, `one sitting` and `all-or-nothing` hits only lines 11–13 (the deliberate history)
and line 467 (case 2.6, which asserts that NO `pin:` line exists). Neither is stale.

**Key collisions:** `check-docs.py:358–380` already refuses a duplicate backlog id, so `row_lines`' dict does not
overwrite a row in silence on a file that passes CI. The Bundles and Sequence sections hold no numbered table rows.

**Item 4:** the `--ask --write` move into Task 3 is sound (S1 writes no ask, and Task 2's FAILS IF guards that).
`SHOWN_CLOSED = CLOSED | {"undecided-closed"}` is sound. Task 5's 15 mutations each kill a case (measured for 5.2).

## Verdict

**Findings:** 3 High, 7 Medium, 7 Low, 0 BLOCKER.

**The mechanism holds; how it is wired does not yet.** H1 and H2 are build defects the plan as written would produce.
H3 leaves Decision 11, the rule that every suite binds the pending set empty, without a complete list of suites to
apply it to.

VERDICT: NOT CONVERGED
