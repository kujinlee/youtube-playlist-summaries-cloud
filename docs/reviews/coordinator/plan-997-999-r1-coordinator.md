# Plan 997-999, round 1 — coordinator fold

```yaml
round: 1
fixes_nontrivial: true
subject: plan-997-999
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: High, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CX-2, severity: High, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted in part; round 1"}
  - {id: CX-3, severity: High, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CX-4, severity: High, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CX-5, severity: High, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CX-6, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CX-7, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CX-8, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CX-9, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CX-10, severity: Low, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-1, severity: High, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-2, severity: High, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-3, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-4, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-5, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-6, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-7, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-8, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-9, severity: Low, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-10, severity: Low, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-11, severity: Low, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
  - {id: CL-12, severity: Low, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted; round 1"}
```

Subject: `docs/superpowers/plans/2026-12-22-status-followups-997-999.md` (backlog #997, backlog #998, backlog #999).
Halves: `docs/reviews/codex/plan-997-999-r1-codex.md` (CX-1..CX-10), `docs/reviews/claude/plan-997-999-r1-claude.md`
(CL-1..CL-12). Every finding was checked against the code at this branch's base, `da86da277`.

**Result: 22 findings; 21 accepted, 1 accepted in part (CX-2: the count fix is accepted, the `--first-parent` code
change is declined with evidence). Same-defect folds: CX-3 = CL-1 = CL-4 (with CX-9's P2 point); CX-4 = CL-3;
CX-7 = CL-9; CX-6 = CL-6; CX-1 = CL-8 (with CX-9's P7 point); CX-2 = CL-11; CX-9's P4 point joins CL-2's ask
naming.**

| ID | Verdict | What changed (plan section) | Evidence |
|---|---|---|---|
| CX-1 (HIGH) | accepted | P7, P8 rewritten; Interfaces C gains `landed_task_lines` and a per-task `--landed`; Task 9 rows 8 and 10; new Task 10 (`--status` line); new Task 11 (phrase declared on committed open plans); "Later" backfill row removed | the row asks for each task's state on existing plans; `open_plans` reads only `.claude/plans` (`scripts/goal-tree.py:2920-2940`) |
| CX-2 (HIGH) | accepted in part | Measurement paragraph: 13 phrase subjects, 11 naming tasks, PR #677 and PR #727 named; fenced git block with results, pinned to `da86da277`; Task 8 corpus and negatives; Bounds name the non-first-parent read | DECLINED part — adding `--first-parent`: `git log origin/master --merges` newest is 2026-07-30, so the newest 500 hold 0 merge commits and both corpora give 13 today; the difference is stated as a bound, not fixed in code |
| CX-3 (HIGH) | accepted | P2 (no longer an owner fork); Interfaces A "NEEDS YOU"; Task 2 rows 8, 9, 11 (none, items, not-read; text with tags stripped); two new mutations | `needs_html` none state puts the heading only in `title=` (`scripts/goal-tree.py:4757-4771`) |
| CX-4 (HIGH) | accepted | Task 2 row 1 world: `at` before the end, `now` after; mutation replaced by "`agenda_html` passes `snap.get("at")` to `agenda_heading`" → rows 5 and 1 | `agenda_html` never draws `_agenda_body_lines`' heading for `ok` (`:4909-4931`) |
| CX-5 (HIGH) | accepted | backlog #997's tick moves to Task 2 Step 5 (before slice A's PR opens); Task 3 step 3 removed | a merged PR cannot take an edit |
| CX-6 | accepted | Task 5 row 4 keeps only dated adjacent names (adds `<slug>-b`); undated `<slug>.md` moves to row 8 (exit 2); asks read only when a stop fired | `scripts/check-ask-store.py:496-500` reports an undated name as a problem |
| CX-7 | accepted | Task 4 Files: the ONE stop site; one mutation for rows 1-2; new mutation "line printed before the answered check" → row 3; row 4 dropped | single `print(...Stop: Human step H4.)` + `return 3` (`scripts/check-inventory.py:880-881`) |
| CX-8 | accepted | Task 7 row 2: one fixture with both `serving:` and `lands-as:`, each varied alone | — |
| CX-9 | accepted | P2 → presentation (see CX-3); P4 → digits-only tail, a slug may not end in `-<digits>`, shadowing check removed (Task 5 rows 9, 11, 12); P7 → Task 11 | — |
| CX-10 (LOW) | accepted | Architecture + share table: "files every slice edits" and the merge rule | the ledgers (`expected_mutations.py`, `backlog.md`, `sweep-growth.jsonl`) are shared |
| CL-1 (HIGH) | accepted | folded with CX-3 | as CX-3 |
| CL-2 (HIGH) | accepted | Task 6 row 1: replay SYNTHESISED on today's tree (answer nulled, then a fitting ask added in the same run: rc 1 then rc 0); why no historical tree | PR #773 (`3a52d9c89`) introduced `checkpoint_answer` already answered |
| CL-3 | accepted | folded with CX-4; Interfaces A adds pure `agenda_heading`, `now` resolved once | `:4924` calls `_agenda_body_lines` with no `at`, malformed kind only |
| CL-4 | accepted | folded with CX-3 (not-read state specified) | — |
| CL-5 | accepted | Task 1 Files adds `scripts/check-page-types.py` fixture; Step 4 runs its self-test and `check-plan-code --anchors .` | `scripts/check-page-types.py:1010` |
| CL-6 | accepted | folded with CX-6; Interfaces B: every `read_asks` problem → exit 2 when a stop fired | — |
| CL-7 | accepted | Task 5 Files: `check-guard-coverage.py` removed, `check-selftest-counts.py` POPULATION added | `check-guard-coverage.py` enumerates `pg_catalog` guards only |
| CL-8 | accepted | folded with CX-1; Gates C name the acceptance witness (`--landed`, `--status`) | wave-2 plan is under `docs/superpowers/plans`, not `PLANS_REL` |
| CL-9 (LOW) | accepted | folded with CX-7 | — |
| CL-10 (LOW) | accepted | Interfaces A + Task 1 Step 3: `until:` read on any line, like `window:`; Task 1 row 10 | `parse_agenda` has no position rule (`:3446`) |
| CL-11 (LOW) | accepted | folded with CX-2; Task 8 row 16 pins the mixed-plan bound (`['5','9']`); ranges (`13-15`, en dash, `5b-5c`) supported in the fenced matcher and row 8 | the fenced block now asserts all four; it runs rc 0 |
| CL-12 (LOW) | accepted | Global constraints: begin-plan re-arm imports `LANDS_AS`/`TASKS_FROM`; one merged-log reader `parse_merged_log`; `agenda_expiry` vs `until_state` split named | — |

## Bet for round 2

Round 2 should find at most wording or line-pointer slips in the NEW material — Task 10 (`check-plan-progress
--status`, its 30 s subprocess and the backfill parse contract), Task 11 (a by-eye phrase choice), the range
expansion in `tasks_named`, and the `agenda_heading` split — and nothing in the folded areas. It should NOT find:
a NEEDS YOU state where the expired clause is invisible on the page, a mutation whose named case cannot kill it,
a [COORDINATOR] step ordered after a merge, an ask-store problem read as "no ask", or a corpus count that does not
match the commands. **This fold failed if** round 2 reports any of those five again, or if running the plan's
fenced blocks at `da86da277` gives a number other than the one written beside it.
