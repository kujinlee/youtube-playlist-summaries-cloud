# Plan 997-999, round 2 — coordinator fold

```yaml
round: 2
fixes_nontrivial: true
subject: plan-997-999
halves:
  codex: ran
  claude: alternation
findings:
  - {id: CX-1, severity: High, aim: deliverable, fix_induced: true, component: plan-997-999, disposition: fixed, summary: "accepted; round 2 found it in text the round-1 fold wrote (this document answers yes per finding)"}
  - {id: CX-2, severity: High, aim: deliverable, fix_induced: true, component: plan-997-999, disposition: fixed, summary: "accepted; round 2 found it in text the round-1 fold wrote (this document answers yes per finding)"}
  - {id: CX-3, severity: High, aim: deliverable, fix_induced: true, component: plan-997-999, disposition: fixed, summary: "accepted; round 2 found it in text the round-1 fold wrote (this document answers yes per finding)"}
  - {id: CX-4, severity: Medium, aim: deliverable, fix_induced: true, component: plan-997-999, disposition: fixed, summary: "accepted; round 2 found it in text the round-1 fold wrote (this document answers yes per finding)"}
  - {id: CX-5, severity: Medium, aim: deliverable, fix_induced: true, component: plan-997-999, disposition: fixed, summary: "accepted in part; round 2 found it in text the round-1 fold wrote (this document answers yes per finding)"}
```

Subject: `docs/superpowers/plans/2026-12-22-status-followups-997-999.md` (backlog #997, backlog #998, backlog #999).
Half: `docs/reviews/codex/plan-997-999-r2-codex.md` (CX-1..CX-5, reviewed head `51faf0baf`). Every finding was
checked against the plan and the code at this branch.

REVIEW GAP: claude — alternation (round 1 ran both halves; rounds 2+ alternate)

**Result: 5 findings; 4 accepted, 1 accepted in part (CX-5: the treatment is defined and tested; the "report it as
unreadable" preference is declined with evidence). No new task, no new scope. Every edit to a mutation states the
mutant, the case input and why that case goes red.**

| ID | Verdict | What changed (plan section) | Evidence |
|---|---|---|---|
| CX-1 (HIGH) | accepted | Task 10 mutation table: "printed BEFORE the first line" now names row 1, with the reason row 2 cannot see it | `_PRIMARY["status"]` is compiled `re.M` (`scripts/backfill-work-lines.py:788-789`), so `^(\S+\.md): (\d+)/(\d+) steps ticked` still matches the original line on line 2 |
| CX-2 (HIGH) | accepted | Task 2 row 11: the none world ALSO asserts the quiet paragraph's `title` holds the clause; the mutation is restated as "`needs_html` calls `needs_lines(snap)` without its `now`" and names that half | `needs_html` calls `needs_lines(snap)` (`scripts/goal-tree.py:4759`) and uses its first line only as the none state's `title` (`:4764`) and the not-read h2 (`:4766`); P2 keeps the not-read first line unchanged, so the `title` is the only place the passed `now` is visible |
| CX-3 (HIGH) | accepted | Step 1 of Task 1 (1 to 10), Task 2 (1 to 14), Task 8 Step 2 (1 to 17), Task 9 (1 to 10), each "every row of the table"; Task 9's rows 9 and 10 put in order | the plan's own steps named fewer cases than its tables |
| CX-4 (MEDIUM) | accepted | Task 11 Step 2 reads the runtime corpus (newest 500, `(#N)` only, not first-parent) and keeps a `lands-as:` line only if `--landed` names at least one task; zero at runtime is NOT DECLARED with its reason | `MERGED_DEPTH = 500` (`scripts/goal-tree.py:156`), `SUBJECT_PR_RE = re.compile(r"\(#(\d+)\)\s*$")` (`:161`), the read at `:2720` |
| CX-5 (MEDIUM) | accepted in part | Task 8 fenced matcher: a descending or over-`MAX_SPAN` range names NOTHING (three new asserts); row 8 gains `Tasks 1-30`, `Tasks 9-3`, `Tasks 2, 9-3`; one new mutation (endpoints named) → row 8; Slice C bound states it | DECLINED part — reporting it as unreadable: `git log origin/master --format=%s | grep -oE '\bTasks? [0-9]+[a-z]? ?[-–] ?[0-9]+[a-z]?'` gives 15 ranges in all history, none descending or wider than 20, so a report channel would be plumbing with no subject; naming nothing never over-credits |

## Kill proofs for every mutation this fold touched

- **CX-1.** Mutant: `run_status` prints `tasks: …` then the original line. Row 1 input: sentinel naming the declared
  fixture plan, 0/52, `landed` returning the 12-of-18 clause. Row 1 asserts line 1 equals
  `<plan>: 0/52 steps ticked, 52 remaining`; under the mutant line 1 begins `tasks: ` — red. Row 2 stays green
  (multiline regex), which is why it is no longer named.
- **CX-2.** Mutant: `lines = needs_lines(snap)` in `needs_html`. Row 11 none world: `at` before the end, `now` after,
  no item. `needs_lines` then resolves its clock from `at` (current) or from no clock (unread); either way
  `agenda_note` is None and its first line is master's `NEEDS YOU — nothing waits on you …`, so the `title`
  lacks `the agenda EXPIRED 2026-12-18 02:00 — no current agenda` — red. The visible-text assertions do not
  change under it, because `needs_html` draws the visible clause with its own `now`; that is the neighbour
  that cannot see it.
- **CX-5.** Mutant: the not-expandable branch leaves the range text in place (round 1's code). Row 8 input
  `Tasks 1-30` under the phrase: `TASK_ID` then finds `1` and `30`, expected `[]` — red. The existing "ranges are not
  expanded" mutant is still killed by `Tasks 13-15` (gives `[13, 15]`, expected `[13, 14, 15]`).
- **CX-3.** Task 2's `render_text` mutant: `agenda_lines(snap)` resolves to row 1's snapshot `at`
  `2026-12-17 20:00`, before the end, so the AGENDA line is the current form; row 14 expects expired — red.
  Task 9's all-`not named` mutant: row 10 expects `Task 3 — named by PR #731` — red. Both cases are now in the
  steps.

The fenced matcher was extracted and run: rc 0, no output (12 asserts).

## Cause — was it a line round 1's fold changed?

- **CX-1: yes.** Round 1 added Task 10 whole, including row 2 and "the derived line is printed BEFORE the first
  line | row 2".
- **CX-2: yes.** Round 1 rewrote row 11 (tags stripped, `title` goes with its tag) and added "`needs_html` … draws
  the clause itself" to Interfaces A; together they made the pre-existing "`needs_html` stops passing `now`"
  mutation unkillable.
- **CX-3: yes.** Round 1 added Task 1 row 10, Task 2 row 14, Task 8 rows 16-17, Task 9 row 10, and did not update
  the unchanged "Add cases 1 to N" step lines.
- **CX-4: yes.** Round 1 wrote Task 11 Step 2's `git log --first-parent origin/master` read.
- **CX-5: yes.** Round 1 added the range parse (`RANGE`, `MAX_SPAN`, `-|–` in `TASK_LIST`).

Five of five come from round 1's fold. Per `docs/review-method.md` → *The arming condition*, one round of
fold-caused findings is not yet THRASHING; a round 3 whose findings come from THIS fold's edits would be.

## Bet for round 3

Round 3 finds no HIGH, and no finding of any severity caused by a line this fold changed (Task 2 row 11 and its
mutation, Task 10's mutation row, the five step lines, Task 11 Step 2, the Task 8 matcher, row 8, the new
mutation, the Slice C range bound). **Fails if:** a round 3 finding cites one of those lines; that second
consecutive fold-caused round is THRASHING and arms Phase 6.
