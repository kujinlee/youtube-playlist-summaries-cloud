# Round 3 — `comp-suite-plan` — coordinator — ⟳ NOT CONVERGED (Claude half); THRASHING in `composer`, Phase 6 redesign folded; 5 fixed

```yaml
round: 3
fixes_nontrivial: true
subject: comp-suite-plan
halves:
  claude: ran
  codex: alternation
findings:
  - {id: R3-CL-H1, severity: High, aim: deliverable, fix_induced: true, component: composer, disposition: fixed}
  - {id: R3-CL-M1, severity: Medium, aim: deliverable, fix_induced: true, component: composer, disposition: fixed}
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: composer, disposition: fixed}
  - {id: R3-CL-L2, severity: Low, aim: deliverable, fix_induced: true, component: answered-asks, disposition: fixed}
  - {id: R3-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: approval-client, disposition: fixed}
```

REVIEW GAP: codex — alternation

Subject: `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` at `0efa560e` (reviewed, the round-2
fold); the round-3 fold is the commit after it. It implements the APPROVED spec
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`; the owner's answers are not reopened, and
this fold does not change the spec.

- Claude half: `docs/reviews/claude/comp-suite-plan-r3-claude.md` — 1 HIGH, 1 MEDIUM, 3 LOW. NOT CONVERGED.
- Codex half: not run this round (alternation, `docs/review-method.md` → *Round topology*).

## Thrashing or prose floor? (the question round 3 owes — `docs/review-method.md` §0 Q4c, Q5)

**Thrashing, in ONE component: `composer`.** Per finding:

| Round | Finding | Caused by the previous round's fix? | Evidence |
|---|---|---|---|
| 2 | R2-CX-H1 (`composer`) | yes — the round-1 fold wrote the "`--out` exemption is a BOUND" text | spec §5: the clause is DECIDED and absent from the BOUND list |
| 3 | R3-CL-H1 (`composer`) | yes — the round-2 fold added `--untyped`, case 8.14's refusal, and the answerer's call | `ask_answerer.write_into_page` recomposes the page's own fragment; one typed by Task 8 would be refused, so the answer is never written into the page |
| 3 | R3-CL-M1 (`composer`) | yes — the claim arrived with the flag | `regen-pages._self_test`: *"No generator runs: every launch is a fake"* |
| 3 | R3-CL-L1 (`composer`) | yes — 8.13 is new in the round-2 fold | measured: an untyped `--out` compose with no tray source exits 1 for the missing tray |
| 3 | R3-CL-L2 (`answered-asks`) | yes — 6.5(a) is the round-2 fold's | `goal-tree.py`'s asks assembly: other-checkout copies and an unnameable main checkout are also `problems` |
| 3 | R3-CL-L3 (`approval-client`) | no — the trigger text predates round 2 | `brief-compose.sent()` empties the box and offers only `change` |

Not the prose floor: R3-CL-H1 is a behaviour the built code would have had (answers silently not written into
every page typed after Task 8), not a sentence that could be read two ways. `answered-asks` has a fix-caused
finding in rounds 2 and 3 as well (R2-CX-H2, R2-CX-M2; R3-CL-L2), but round 3's is a missing control in one case,
with no design behind it to restructure; it is fixed in place and named here so the count is not hidden.

`scripts/check-review-decision.py --subject comp-suite-plan` could not be read for this at `0efa560e`: it printed
`CANNOT RUN — … finding 'R1-CL-M3' has disposition='rejected', not one of ['declined', 'filed', 'fixed',
'refuted']`. **Corrected in this fold:** the round-1 header's two `rejected` values (R1-CL-M3, R1-CL-L4) become
`refuted` — the header's word for *checked and judged not a defect*, which is what round 1's prose says of both.
R1-CL-M3's refutation was itself reversed in round 2 (R2-CX-H1); the round-1 record states what round 1 decided,
and the round-2 document carries the reversal. After the correction the script runs (`ROUND_OWED`, exit 1).

## Phase 6 — outcome

`docs/reviews/architecture-review-2026-12-09-comp-suite-composer.md`. **Verdict: REDESIGN, and it does not change
the spec.**

The round-2 design had the caller declare the fragment untyped (`--untyped generator|recompose`): a second
statement of what the fragment already says. Withdrawn. `brief-compose.main` now resolves every compose from one
of three facts, each read where it already lives, or refuses:

1. the fragment declares a type → that type (nothing else is consulted, so no option can fail a typed fragment);
2. else `--slug` is a generated type with `--out` → a generated page. All four generators pass exactly that
   today, so **no generator is edited**;
3. else a page exists at `--replaces` (default `--out`) and declares no type → a recompose of a legacy page.
   `ask_answerer` passes `--replaces <the real page>` always, without reading the fragment.

Spec §5's clause — *"FAILS IF a new page is composed with no type, or the composer's own suite or any generator's
composed page changes otherwise"* — is still enforced at compose time; generators' argv and bytes are untouched.

## Per finding

| Id | Finding | Verified against | Disposition — where fixed |
|---|---|---|---|
| R3-CL-H1 (fix-caused) | `--untyped recompose` is passed for every recompose, and 8.14 refuses the flag on a typed fragment — so no answer reaches a typed page | `ask_answerer.compose_with_brief_compose` (one argv for every page); `write_into_page` composes the page's own fragment; `regenerated_by` returns early for generated pages, so the population is hand-written pages | **Fixed by the redesign, not by r3's proposed branch** (the caller reading the fragment's type would be a second reader of one declaration). Task 8 rule 1 and rule 3, `--replaces`, `Composer`'s fourth argument; cases 8.15, A1 (RED against the round-2 draft), A2, A3 |
| R3-CL-M1 (fix-caused) | "a caller missing the flag is red at once" is false for three of four generators | `regen-pages._self_test` launches fakes; `gen-features-page.py`'s and `gen-goals-page.py`'s suites never compose; `gen-backlog-page.main` exits 0 on a refused compose | **Fixed.** There is no flag to miss (rule 2 reads the `--slug` each generator already passes); the false sentence is deleted; Step 3 runs the three real generators once and reads `id="qbox"` and `Ask tray lifted`, never the exit code alone; what is NOT guarded after that is BOUND (d) |
| R3-CL-L1 (fix-caused) | 8.13's green half and 9.16 cannot exit 0 with no tray source | measured, isolated root: exit 1, `no page in … contains an Ask tray` | **Fixed.** 8.8, 8.13, 8.14, 8.15 and 9.16 each pass `--source` the suite's tray fixture |
| R3-CL-L2 (fix-caused) | 6.5(a) can pass without reaching the missing-key path | `goal-tree.py`'s asks assembly: `if problems: errors["asks"] = …`, and `problems` has three sources | **Fixed.** 6.5(a) opens with a control in the same world: `read_answered_asks` not raising leaves `"asks" not in errors` |
| R3-CL-L3 | 9.15's third click has nothing to click | `brief-compose.sent()` | **Fixed.** The trigger ticks, clicks `change`, sets `'unread'`, clicks a choice |

Sibling search for R3-CL-H1's class (*an option that can fail a correct compose*): the plan's other composer
options are `--exclude`, `--source`, `--replaces`; none is read by rule 1. Sibling search for R3-CL-M1's class (*a
claim that a suite composes through the real composer*): the plan's remaining such claims are `goal-tree.py`'s
suite (it does: the whole-compose reference call) and `ask_answerer.py`'s end-to-end fixture (it does); no other
found.

**Mutation arithmetic after the fold:** `brief-compose.py` 150 → **158** (Task 8, 8) → **160** (Task 9, 2);
`ask_answerer.py` 66 → **67** (Task 8, 1; the measured pin joins the plan's table). Every other pin is unchanged
from round 2, and Task 8 no longer touches `goal-tree.py` or the three generators.

**`fixes_nontrivial: true`** — a withdrawn flag, a new admission rule, a new option and a changed callable
signature.

## The Claude half's verdict record

The verdict was first recorded at `0efa560e` before three line-reference corrections to the review text, so its
recorded overlay named a blob (`923d8de1…`) that was no longer the file (`ad225cd5…`). No check objected
(`check-review-recorded.py`: *no guarded path changed*). The record was nevertheless deleted and RE-RECORDED by the
tool (`scripts/record-review-verdict.py --review-id comp-suite-plan-r3-claude --head 0efa560e…`, exit 0), in the
reviewed tree and before any fold edit; it now names the file as committed. Not hand-edited. The verdict itself
(NOT CONVERGED) is unchanged, and neither file had been committed before this commit.

## Next

Round 4, ONE half by alternation (Codex), against this fold — owed because the fold is non-trivial and the
redesign is unreviewed. It is past the round cap (`docs/review-method.md` §0 Q4c): its findings are FILED unless a
BLOCKER. Decision log: the accrete bet is recorded `continued`; a `redesign` row carries the bet for round 4.

**Verdict: ⟳ NOT CONVERGED** — round 4 follows, under the cap.
