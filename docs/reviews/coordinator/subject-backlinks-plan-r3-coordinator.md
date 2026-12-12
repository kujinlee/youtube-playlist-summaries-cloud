# Round 3 — `subject-backlinks-plan` — coordinator — ❌ NOT CONVERGED (Claude) · THRASHING → REDESIGN

REVIEW GAP: codex — alternation (round 3 is Claude's turn).

```yaml
round: 3
fixes_nontrivial: true
subject: subject-backlinks-plan
halves:
  codex: gap
  claude: ran
findings: [R3-CL-H1, R3-CL-M1, R3-CL-L1, R3-CL-L2, R3-CL-L3]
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
