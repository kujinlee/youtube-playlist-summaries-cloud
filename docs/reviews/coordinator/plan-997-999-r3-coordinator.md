# Plan backlog #997-#999, round 3 — coordinator ruling and fold

```yaml
round: 3
fixes_nontrivial: true
subject: plan-997-999
halves:
  codex: alternation
  claude: ran
findings:
  - {id: CL-1, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted and folded into the plan (Task 5 mutation table); the round-3 review records Cause: round-2 fold line — no"}
  - {id: CL-2, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted and folded into the plan (Interfaces B (`main`), Task 5 row 10 and its mutation); the round-3 review records Cause: round-2 fold line — no"}
  - {id: CL-3, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted and folded into the plan (Task 7 row 5); the round-3 review records Cause: round-2 fold line — no"}
  - {id: CL-4, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted and folded into the plan (Interfaces C (`plan_landed`), Task 8 row 14 and its mutation); the round-3 review records Cause: round-2 fold line — no"}
  - {id: CL-5, severity: Medium, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted and folded into the plan (Task 1 Step 1 (the `until` value is fixed), Task 2 Step 1 (three restated cases)); the round-3 review records Cause: round-2 fold line — no"}
  - {id: CL-6, severity: Low, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted and folded into the plan (Global Constraints, report formats); the round-3 review records Cause: round-2 fold line — no"}
  - {id: CL-7, severity: Low, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted and folded into the plan (Task 2 row 9); the round-3 review records Cause: round-2 fold line — no"}
  - {id: CL-8, severity: Low, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted and folded into the plan (Interfaces A (`parse_agenda`), Task 1 row 4, one new mutation row); the round-3 review records Cause: round-2 fold line — no"}
  - {id: CL-9, severity: Low, aim: deliverable, fix_induced: false, component: plan-997-999, disposition: fixed, summary: "accepted and folded into the plan (Task 10 Interfaces ("Moves")); the round-3 review records Cause: round-2 fold line — no"}
```

Subject: `docs/superpowers/plans/2026-12-22-status-followups-997-999.md`. Review folded:
`docs/reviews/claude/plan-997-999-r3-claude.md` (NOT CONVERGED; 0 BLOCKER, 0 HIGH, 5 MEDIUM, 4 LOW).

REVIEW GAP: codex — alternation (round 3 is the Claude half)

This is the last fold. Under the round cap (`docs/review-method.md` §0 Q4c), findings from round 4 on are FILED
unless they are a BLOCKER. Every edit below is narrow. Each mutation or case this fold touches carries its mutant,
its input, and the reason that case goes red.

| Finding | Ruling | Plan section | Evidence | Kill proof |
|---|---|---|---|---|
| CL-1 MEDIUM | accepted | Task 5 mutation table | `read_answered_asks` is `return read_asks(directory, want="answered")` (`scripts/check-ask-store.py:475-480`), so it returns the same problems. A mutant that drops only `read_asks`' list survives | Mutant: `main` passes `problems=[]` to `judge`, a single edit at the call site that covers both lists. Input: row 8's world with `docs/asks/` missing. Both reads return no stems and one listing problem. The mutant hands `judge` no stems and no problems, and the stop fired, so `judge` returns 1. The case expects 2, so it goes red |
| CL-2 MEDIUM | accepted | Interfaces B (`main`), Task 5 row 10 and its mutation | `STOPS` is a module constant, and no interface let a case inject stops or fix their order | `main(argv, stops=STOPS)`, with paths relative to `--root`. Row 10 lists the code-1 stop (fired, no ask) FIRST and the unreadable stop (code 2) second. Mutant: the exit is the first stop's code. It returns 1 where the case expects 2, so it goes red |
| CL-3 MEDIUM | accepted | Task 7 row 5 | The `SERVING`-shape regex (`scripts/gen-work-lines.py:90`) requires `<!-- … -->`. Bare words do not match either form, so the old row 5 could not tell them apart | Input: `- [ ] mention <!-- lands-as: x --> here`. Anchored: `^<!--` fails on `- [ ]`, so the result is None. Mutant with `^` and `\s*$` dropped: it matches and gives `x`. The case expects None, so it goes red |
| CL-4 MEDIUM | accepted | Interfaces C (`plan_landed`), Task 8 row 14 and its mutation | `collect` appends rows in `git log` order, newest first (`scripts/goal-tree.py:2725-2733`) | "Oldest" is now the LAST naming row in `merged_rows`. The fixture lists PR 790, then PR 776. Mutant: keep the first seen (the newest). It gives `["5", 790]` where the case expects `["5", 776]`, so it goes red. A "first seen" implementation fails the same row, so the wrong reading can no longer pass |
| CL-5 MEDIUM | accepted | Task 1 Step 1 (the `until` value is fixed), Task 2 Step 1 (three restated cases) | Exact heading assertions on master: `scripts/goal-tree.py:12619`, `:12729`, `:13401`. A grep for `the current plan` over goal-tree, check-page-types and check-stalled-work finds no other assertion site | Each new expected string is derived from the Interfaces headings. `:12615` gets an explicit `now`, so no `at` is added and no context line moves. `_a509` (`:12642`) has no `until`, so it reads undeclared, and the meta form is pinned. `AG` (`:12131`, the only `AG =` up to `:13394`) gets `until: 2026-12-25 02:00` and the snapshot is taken at `2026-11-04 12:02`, so that case reads current |
| CL-6 LOW | accepted | Global Constraints, report formats | `_PRIMARY["status"]` is compiled with `re.M` (`scripts/backfill-work-lines.py:788-789`) | — (prose) |
| CL-7 LOW | accepted | Task 2 row 9 | `needs_lines` emits the groups, then the `⚠ NOT READ —` lines, then `mark_lines(snap)` (`scripts/goal-tree.py:4718-4727`) | The row now pins the index: the clause goes immediately before `mark_lines`. The mutation "drops the clause line when items wait" still goes red, because the output no longer equals master's plus one line |
| CL-8 LOW | accepted | Interfaces A (`parse_agenda`), Task 1 row 4, one new mutation row | Run here: `strptime("2026-1-5 2:00", "%Y-%m-%d %H:%M")` parses, and the round trip gives `False` | Mutant: check with `strptime` alone. Input: `until: 2026-1-5 2:00`. It parses, no `Malformed` is raised, and the case expects `Malformed`, so it goes red. The other row 4 inputs (`02:00:00`, month 13) raise under `strptime` too, so only this input separates the two |
| CL-9 LOW | accepted | Task 10 Interfaces ("Moves") | `run_status` prints `next:` at `scripts/check-plan-progress.py:600-601`. `grep -rn "next: " scripts .claude/hooks` finds only that print | — (prose) |

Nine accepted, none declined. No task or scope was added. The one new mutation row (CL-8) pins a round trip that
Interfaces A now states.

## Was any finding caused by the round-2 fold?

No. The reviewer marked all nine "round-2 fold line — no". I checked that against the round-2 coordinator's list
of changed lines: none of the nine cites one of them. The round-2 bet held, and this round is not thrashing.

## Bet for round 4

Round 4 finds no BLOCKER, and no finding caused by a line this fold changed. Those lines are: the Global
Constraints `re.M` line; Interfaces A's round-trip sentence; Interfaces B's `main` signature; Interfaces C's
oldest-by-position sentence; Task 1 row 4, its new mutation row and Step 1's `until` value; Task 2 Step 1's three
restated cases and row 9; Task 5 row 10 and its two mutation rows; Task 7 row 5; Task 8 row 14 and its mutation
row; Task 10's "Moves" line.

**Fails if:** a round 4 finding shows that one of those lines is wrong. Examples: a restated expected string that
the Interfaces headings do not produce, or a kill proof above whose mutant survives its named input. A second
consecutive fold-caused round would be THRASHING and would arm Phase 6. Under the cap, anything short of a
BLOCKER is filed.
