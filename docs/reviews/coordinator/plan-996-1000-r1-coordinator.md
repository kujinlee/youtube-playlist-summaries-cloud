# Round 1 — `plan-996-1000` — coordinator — ❌ NOT CONVERGED (both halves)

```yaml
round: 1
fixes_nontrivial: true
subject: plan-996-1000
halves:
  codex: ran
  claude: ran
findings: [R1-CX-1, R1-CX-2, R1-CX-3, R1-CX-4, R1-CX-5, R1-CX-6, R1-CX-7, R1-CX-8, R1-CX-9, R1-CL-1, R1-CL-2, R1-CL-3, R1-CL-4, R1-CL-5, R1-CL-6, R1-CL-7, R1-CL-8, R1-CL-9, R1-CL-10, R1-CL-11, R1-CL-12, R1-CL-13, R1-CL-14]
```

Plan `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md` at `10e895fc3`. Codex
(`docs/reviews/codex/plan-996-1000-r1-codex.md`, numbered 1–9 there; `R1-CX-N` here): 1 BLOCKER, 6 High, 2
Medium. Claude (`docs/reviews/claude/plan-996-1000-r1-claude.md`): 1 BLOCKER, 3 High, 5 Medium, 5 Low. The two
halves found the BLOCKER independently: 2 BLOCKERs and 9 Highs as filed, 1 BLOCKER and 7 distinct High defects after
merging (R1-CL-2; R1-CL-3/R1-CX-5; R1-CL-4/R1-CX-2; R1-CX-3; R1-CX-4; R1-CX-6; R1-CX-7). Every finding is round 1, so none is fix-induced (`fix_induced: false`
for all). The fold is written by a fresh implementer subagent, not the coordinator.

Each finding was checked against the code at `10e895fc3` before it was ruled on — a proposed fix is a
hypothesis. The checks that settled a ruling are named in its row.

## Rulings — 23 findings, 23 ACCEPTED, 0 rejected; 9 merges

| Finding | Severity | Ruling and evidence | Fixed where |
|---|---|---|---|
| R1-CL-1 = R1-CX-1 | Blocking | **Accept.** `row_fates` (goal-tree.py:2396) returns EVERY Items row, `None` for a live one, so the reference's `n in src["fates"]` read every open row as met. Deeper: the evaluator was a second copy of `_blocker` (:743), which `after` already reads through `declared_prerequisites` (:635) and `_declared_blockers` (:660). Measured: the real `_blocker` against a constructed `src` gives open for a live row, abandoned for a fated one, unread for a missing one. The evaluator now calls `_declared_blockers`; `done_when` is stored in `after`'s string form; `src["all_rows"]` is dropped; `_blocker` is not edited (its output is in logged snapshots) | Architecture; Global Constraints (One rule); P2; Interfaces; the reference block, re-run against the REAL module; Task 2 rows 10, 13, 14 and its manifest |
| R1-CL-10 | Low | **Accept.** P5 called a fated row met while a closed-unmerged PR was dead. With `_blocker` both are `abandoned`, so both read "can never be met · re-declare" — consistent with `after` | P5 (restated, ⚑); Task 2 row 4; Review Focus 1 |
| R1-CL-7 | Medium | **Accept.** `declared_prerequisites` turns a non-list or a malformed element into an `unread` blocker; measured, `"PR #7"` and `[["PR",7]]` both give `unread`. Free with the reuse | Interfaces (`eval_done_when`); Task 2 row 15 and its manifest |
| R1-CL-11 = R1-CX-3 | Low / High | **Accept, restated.** `_pr_state` (:1197) answers `merged` from the merged log before it reads `errors["gh"]`. Measured: PR on the log with only `gh` unread → done; both unread with `merged_by_pr` None → unread. The log is git, so the first is correct; the FAILS IF now names both sources | Task 2 FAILS IF, rows 8 and 8b; Review Focus 2 |
| R1-CL-2 | High | **Accept.** An age in stored text would change the fingerprint every build. No time-relative text is stored; the age is computed at render from `since` by the existing `idle_days` (:974). The round-0 sentence "the helper the ledger lines already use" was false: there was none (`_age_hours`, :1151, takes full stamps only) | Global Constraints; Interfaces (`age_text`); Task 3 sentence table, rows 8b and 10 |
| R1-CL-9 = R1-CX-4 | Medium / High | **Accept.** `"nv": true` on every undeclared entry contradicts "fingerprint unchanged". The `nv` and `done_q` keys are dropped; NOT VERIFIED is derived at render from an absent `dw` | P13; Interfaces; Task 3 rows 6 and 8 |
| R1-CL-5 + R1-CL-6 + R1-CX-5 (placement) + R1-CX-9 | Medium ×2 / High / Medium | **Accept.** Verified readers of flying work: `flying_here` (:1310), the `flying` clause (:1384), `bucket` (:1174), `derive`'s `placed`/`loose` (:1498–1527), `agenda_digest`'s Now/Owed, `owed_idle_lines` (:4614), `changes()` (:1648–1675). A thread-matched entry is never in `placed` (it is excluded from `unnamed`), so round 0's Task 3 rows 1 and 3 could not both hold. Fix: one `flying` predicate; a met unnamed unparked entry moves to a new `looks_done` key, so every flying reader misses it by structure; thread entries carry `dw`; one Task 3 row per reader; the Task 4 literal gains thread `entries`, `looks_done`, owed-idle and the timeline; Task 4 row 1 uses only valid (site, verdict) pairs | P14; Task 3 seam, rows 1, 3, 9 and manifest; Task 4 literal, rows 1 and 3 (bound stated) |
| R1-CL-3 + R1-CX-5 (NEEDS YOU) | High / High | **Accept.** `needs_from_ledger` (:2255) runs in `collect` (:2668), before `derive`; its predicate is `waits_on_owner` (session-state.py:943), not a `kind`. Fix: a post-pass in `derive` attaches `dw` to `needs` items whose `source` is `ledger`, by `ref` (= id), including `also` sub-items (`consolidate`, :2312); no text is appended, so `identity` is unchanged | P7 (restated); Task 3 seam, rows 4 and 4b and manifest |
| R1-CL-4 = R1-CX-2 | High / High | **Accept — OWNER-VISIBLE FORK.** The round-0 replay gave all nine entries refs; P1's own measurement says three had none. The fixture now mirrors the measured split (six met, three `none` → NOT VERIFIED); row 3, the undeclared control, is stated as exactly what the owner sees on day one. A new [COORDINATOR] Task 9 re-declares every live entry after S1 merges. A new plan section says plainly what holds "from now on" and what does not | *What the owner sees on the day S1 merges*; P1; Task 5 fixture and rows; Task 9; Gates (S1 PR body); Bounds |
| R1-CL-8 = R1-CX-6 | Medium / High | **Accept.** `collect`'s errors keys are `merged`, `gh`, `ledger`, `backlog` (through the loop variable `key`), `asks`, `documents`, `ANSWERED_KEY`, `plans`; `fates_error`, `branch_rows_error`, `checkouts_error` are `src` keys. `documents` feeds NEEDS YOU (`NEEDS_SOURCES`, :148), not the plans block. `behind` preceded Task 8 and contradicted P12. The table is rewritten in two columns; row 3 is an AST walk that fails on an unknown key shape; `behind` leaves Task 7; the agenda log is its own row | Task 7 table, rows 3 and 5; Bounds |
| R1-CL-12 | Low | **Accept.** Measured: `_pr_state(1, {})` raises `KeyError: 'merged_by_pr'`, so the sever went red by crash. It now substitutes a `src` with `errors["merged"]` set and `merged_by_pr` None, which `_pr_state` answers today with unread | Task 3 manifest, last row |
| R1-CL-13 | Low | **Accept.** `CONTEXT.md:128`, `docs/goal-threads.md`, `docs/dashboard-entries.md`, `docs/memory/i-propose-goal-names-the-owner-picks.md` show `--add`; the round-0 glob `docs/*.md` missed the nested ones and `CONTEXT.md`. The grep is recursive and names what is skipped | Task 1 Step 6; File map |
| R1-CL-14 | Low | **Accept.** An absent `dw` renders NOT VERIFIED, so old snapshots carry the mark on ledger lines; a stored `(declared)` in an old `detail` is a stated bound | Task 4 row 7; Task 6 row 7 and Step 6; Bounds |
| R1-CX-7 | High | **Accept.** `expected_mutations.py` pins (`goal-tree.py` 832, `session-state.py` 180) are refused on drift in every shard, so a task's mutation run before its pin bump fails. Each task now bumps its own pin in the same commit, before the run; the coordinator keeps `sweep-growth.jsonl` and the ticks | Standard footer; File map; every task's Files line |
| R1-CX-8 | Medium | **Accept, three parts.** (a) the `nv` mutation is gone with `nv`; a met entry's sentence holding no NOT VERIFIED is row 6b. (b) Task 5's fixture hangs replay-1 … replay-3 on threads, so the `flying` mutation goes red. (c) Task 4 row 4 is an explicit tag stack over `html.parser` events | Task 3 row 6b; Task 5 fixture and Step 1; Task 4 row 4 |

## Merges

R1-CL-1 = R1-CX-1; R1-CL-11 = R1-CX-3; R1-CL-9 = R1-CX-4; R1-CL-5 + R1-CL-6 + R1-CX-5 (placement half) +
R1-CX-9; R1-CL-3 + R1-CX-5 (NEEDS YOU half); R1-CL-4 = R1-CX-2; R1-CL-8 = R1-CX-6. R1-CL-10 and R1-CL-7 are
fixed by R1-CL-1's reuse.

## Owner-visible forks (⚑)

1. **Day one.** Every entry already in the ledger reads NOT VERIFIED when S1 merges. Recommended: Task 9 — the
   coordinator re-declares every live entry. Alternative: leave them until each is closed.
2. **P5 restated.** A done-when naming a superseded or withdrawn row now reads "can never be met · re-declare",
   not met. Recommended: keep (one reader, consistent with `after`).
3. Unchanged and still flagged: P1 (declared, never inferred), P3 (no plan-task form until backlog #999), P6
   (`DONE?` does not remove the entry), P11 (`(declared · NOT VERIFIED)`).

## Adapted rather than literal

- R1-CL-1's own fix offered a `key=` parameter on `declared_prerequisites`. Wrapping the value as
  `{"after": entry["done_when"]}` reaches the same reader with no signature change, so no `after` caller moves.
- R1-CL-5's fix offered a filter at each reader. A structural move (`looks_done`) was chosen instead, so a
  future reader of `inflight_loose` cannot forget the filter.

## Next

Round 2 alternates to **Codex**; `REVIEW GAP: claude — alternation` will be recorded there. The decision-log row
for this subject is appended with this fold.
