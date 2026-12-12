# Round 3 — `subject-backlinks-plan` — coordinator — ❌ NOT CONVERGED (Claude) · THRASHING → REDESIGN

REVIEW GAP: codex — alternation (round 3 is Claude's turn).

```yaml
round: 3
fixes_nontrivial: true
subject: subject-backlinks-plan
halves:
  codex: gap
  claude: ran
findings:
  - {id: R3-CL-H1, severity: High, aim: deliverable, fix_induced: true, component: home-page-unchanged-proof, disposition: fixed}
  - {id: R3-CL-M1, severity: Medium, aim: deliverable, fix_induced: true, component: home-page-unchanged-proof, disposition: fixed}
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: docstring-case-counts, disposition: fixed}
  - {id: R3-CL-L2, severity: Low, aim: deliverable, fix_induced: true, component: home-page-unchanged-proof, disposition: fixed}
  - {id: R3-CL-L3, severity: Low, aim: deliverable, fix_induced: true, component: home-page-unchanged-proof, disposition: fixed}
```

Claude on 13ac8c1d2 (round 2's fold): one High, one Medium, three Low.

## Thrashing or prose floor? (review-method §Q5, the round-3 question)

**THRASHING, and a redesign removes it.** Fix-induced findings in two consecutive rounds, one component: the
plan's proof that a home page is **unchanged when no subject page exists**.

| Round | Finding | Caused by the previous round's fix? |
|---|---|---|
| r2 | R2-CX-M1: the identity cases compared the new builder with itself | **Yes**, r1's fold added the whole-page identity cases (R1-CX-M2) |
| r2 | R2-CX-H1: the HEAD checks ran before the commit existed | **Yes**, r1's fold added the HEAD-built checks (R1-CX-H1) |
| r3 | R3-CL-H1: the goals golden freezes a live count of specs and plans (216 today) | **Yes**, r2's golden file |
| r3 | R3-CL-M1: both goldens freeze output owned by `page_chrome`/`ask_answerer`/backlog constants | **Yes**, r2's golden file |
| r3 | R3-CL-L2: Task 4 Step 6 says "equal but for the stamp and sha" with no command | **Yes**, the r1/r2 HEAD-check folds |
| r3 | R3-CL-L3: Task 4 Step 0 edits a script without the anchor check | **Yes**, r2's Step 0 |
| r3 | R3-CL-L1: touched scripts' docstring case counts are not updated | No, pre-existing |

**Can a redesign remove it? Yes, so this is a MECHANISM defect, not branch coverage.** "Byte-identical to
before" is a property of a CHANGE (two versions of code), and every round has tried to make it a PERMANENT
self-test case. A permanent case asserting a cross-version property needs a frozen artifact, and a frozen
artifact drifts with everything the page reads (live repo counts, shared chrome). No patch to the golden file
fixes that: masking one line leaves the next.

## The redesign (coordinator's decision, reversible, made AFK)

1. **The cross-version check runs ONCE, at build time, never as a permanent case.** Step 6 of Tasks 3/4
   builds each home page from the FORK POINT and from HEAD into a temp dir (`--out`), and compares them with
   ONE exact masked diff command. The command is defined once in the plan's Global constraints and cited by
   both steps, so the mask is never invented per task (closes R3-CL-L2).
2. **Permanent cases assert only what stays true of the code:** with no subject page, the built page carries
   no `explained` markup and no `.explained` CSS rule; with one subject page, exactly the subject's card gains
   the link and the rule appears once. These read nothing live, so they cannot drift (closes R3-CL-H1 and
   R3-CL-M1 by removal).
3. **Golden files, Step 0 and `GOLDEN_RECORDS` are DELETED from the plan**, and so is R3-CL-L3's subject (Step 0).
4. **R3-CL-L1, accepted:** each task that adds cases to a script whose docstring states a case count updates
   that count, in the same step as the cases.

**Next round is a DESIGN review of this redesign, not another defect hunt** (review-method → *The stop
condition*). It is round 4, so the round cap applies: a new finding there is FILED unless it is a BLOCKER.

## Redesign applied

Applied 2026-12-12 to `docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md`, on top of `a41be4994`.
Line numbers are the plan's at the commit that adds this table.

| Item | What the plan now says | Plan lines |
|---|---|---|
| Point 1: one cross-version check, at build time | Task 4 Step 6 builds both home pages twice (the fork point's generators, then HEAD's) with `--out` into a temporary directory and compares them with the masked diff; Task 3 Step 6 cites that one run. The command is defined once, under Global constraints | 168–255 (the command, its three answers, the masked fields, the measured results, the bound); 545; 602–631 |
| Point 2: permanent cases assert only drift-free properties | A Global constraint states the rule. Cases 3.1 and 4.1: no subject page, so no element of class `explained` and no `.explained` rule. Cases 3.10 and 4.9: one subject page, so exactly that card holds the link and the rule appears once. Each is built from the suite's own fixture | 141–146; 518; 527; 578; 586 |
| Point 3: golden files, Step 0 and `GOLDEN_RECORDS` deleted | Both tasks say "NOT created"; no Step 0 remains; the words survive only in notes that say they are gone | 499; 558 (notes at 14, 138, 790) |
| Point 4: docstring counts | See R3-CL-L1 below | 156–163 |
| R3-CL-H1 (the golden file drifts with live counts) | Closed by removal: no case reads a frozen page. The live counts that moved the golden file are now equal on both sides of the two-build check, which builds from the same files | 133–140; 602–631 |
| R3-CL-M1 (the golden build of `SAMPLE` was not pinned) | Closed by removal: there is no golden build | 499; 518 |
| R3-CL-L1 (docstring case counts) | Each task's Step 1 sets the count in the step that writes the cases, and names it: `page_markup.py` 272, `brief-compose.py` 317 (raised again in Task 2b), `gen-backlog-page.py` 254, `gen-goals-page.py` 95, `check-page-types.py` 64; `ask_answerer.py` 136 and `check-explain-wave1.py` 176 gain no case. Each Step 3 or 4 runs `check-selftest-counts.py` | 156–163; 344; 407; 411–415; 471; 529; 588; 697 |
| R3-CL-L2 (the mask was invented per task) | One command, one caller; seven masks over six kinds of field, each listed with why it differs; a mask that matches nothing answers CANNOT RUN, exit 2 | 168–255 |
| R3-CL-L3 (Step 0 edited a script without the anchor check) | Closed by removal: Step 0 is gone from both tasks | 499; 558 |

**Mutation pins, recomputed** (plan line 785): 131, 196 then 200, 90, 47, 81. No mutation was deleted or
rebound to a new case: the two that named the golden cases name 3.1 and 4.1, which still exist and now fail on
the rule's presence.

**The masked diff was run, as the plan prints it** (extracted from the plan's fenced block):

| Before | After | Answer |
|---|---|---|
| HEAD, built 09:14 | HEAD, built 09:15 | exit 0, two `ok - ` lines |
| `origin/master`'s `scripts/` over HEAD's other files | HEAD | exit 0, two `ok - ` lines |
| a whole `origin/master` checkout | HEAD | exit 1: `/backlog-table` ok; `/goals` DIFFERS in 2 hunks (76 → 77 documents, and this plan's own card) |

**Adapted, and why:**

- **"Fork-point build" means the fork point's `scripts/` over HEAD's other files.** The third row above is the
  measurement: a whole fork-point checkout differs from HEAD by every document the branch adds, which is a true
  difference the mask must not hide. Step 6 therefore checks out HEAD in a temporary worktree and takes only
  `scripts/` from the fork point.
- **The check lives in Task 4 Step 6 and Task 3 Step 6 points at it**, so one run covers both pages after both
  tasks' code is committed.
- **A field the redesign did not foresee: the row age** (`13d ago` against `14d ago`, 898 rows). It is computed
  from the build clock, so two builds either side of a row's minute differ. Only the word is masked; the date
  and minute beside it are not.
- **Cases 2.4, 2.5 and 2b.9, and Task 2's FAILS IF, were reworded** from "the page equals today's" to
  properties of the page itself. S1 has no two-build check: the round-4 design review should say whether it
  needs one.
- **Each generator gains a constant `EXPLAINED_RULE`**, so "the rule appears once" is counted against the
  code's own text.
- **The docstring total is the stated count plus the helper calls written**, not plus the table's rows: one
  numbered case may be several calls.
