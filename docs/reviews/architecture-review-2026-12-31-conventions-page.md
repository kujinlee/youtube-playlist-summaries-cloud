# Architecture review, narrow: the conventions page and the check that reads it (2026-12-31)

**Recommendation: leave it as it is.** No code, no words, no backlog row. Of the three findings, a check that runs the
thirteen rows catches none, and its cheap form passes the page that held the wrong exit code (run below).
The page at head `bb68f5951` is right in every state I ran, and the rule already says it does not judge the page's truth.
All runs under Python 3.12.9, in a scratch folder with its own HOME and EXPLAINER_SERVE_ROOT, deleted after.

## 1. One cause or three?
One cause in how the work was done: a fold wrote a sentence about a state that nobody ran before the commit.
Three in kind, for a check: none caught with today's states, one with new ones.

| Finding | What it was | A check that runs R1 to R13 | A check that runs every row of the page |
|---|---|---|---|
| CX2-1 | a pointer to a file a new project lacks | no: it is no row | no |
| CX2-2 | exit 2 written for a question with no choices; the run gives 0 | no: the state is not in `W4_ROWS` | yes, with a new state |
| CL3-1 | words exact for one of three messages | no: an exit code is not words | no |

## 2. The candidate, and its refutation
**Built and run.** A text join of about 30 lines: for each row of `W4_ROWS`, find the table rows of the page that name its
input, read the code from the row's cell or from the sentence over the table, compare with `Row.exit_code`. It starts no
command; the thirteen `w4-missing-input` targets already hold `exit_code` to the runs. Cost: 0 s a run, one case, about two
mutations (the comparison; the sentence fallback).

| Page | Join says | Should say |
|---|---|---|
| `d17dc7125` (round 2's subject, CX2-2 in it) | **pass** | red |
| round 1's and round 3's subjects, and head | pass | pass |
| head, ledger row 2 changed to 1 | red, R12 | red |
| head, "stops with exit code 2" changed to 1 | red for R1, R2, R3, R5, R6; **not R4** | red for six |
| head, question row 0 changed to 2 (CX2-2 again) | **pass** | red |
| head, right, reworded "ends with code 2" | **red** for five | pass |

**Three refutations, each seen above.**
- **Rows with no state.** The third table has six rows. Four have a state (R10, R11, R12, R13). Two have none: the file in
  `docs/asks/` with a wrong name or first line, and the question without enough choices. Both findings on exit codes and
  words (CX2-2, CL3-1) are in these two rows.
- **It vouches for a wrong row.** A page row is tied to a state by the input's name. The wrong row of `d17dc7125` names
  `docs/asks/` and says 2. R4 (the folder is gone) is also `docs/asks/` and 2. The join took the wrong row as R4's, and
  passed. For the same reason the sentence changed to 1 is not seen for R4.
- **It fails a right page.** The codes of nine rows are in two sentences, not in cells. A reword of a sentence turns five
  rows red. The check would then fix the page's wording: a guard that orders the form it audits.

**The strong form** needs a state for each of the two rows, and a row id on each page row to end the name tie.
Measured: one row target is 8.5 s (R4) and 8.7 s (R12) with the starting projects cached (5.6 s once). Two more targets:
about 17 s a run, two more ids in `ci.yml`, `WAVE4_REQUIRED` and the suite's two literals, a case and a mutation each. It adds
R14 and R15 to the spec's table, which is fixed at R1 to R13. It still catches only CX2-2.

## 3. Leave it, the candidate, or fewer words
| Choice | Cost | Catches of the three | Risk |
|---|---|---|---|
| Leave it | none | 0 | a later fold adds a sentence that is not run |
| Text join | ~30 lines, 1 case, ~2 mutations, 0 s | 0 | passes a wrong row; fails a right page |
| Strong form | 2 states, ~17 s a run, spec table grows | 1 | a spec change for one finding |
| Fewer words | a reword of rows a reader ran in round 3 | 0 to 1 | a new sentence from a fold, the cause itself |

**Leave it.** The page is read by a person and changes rarely. Round 3 ran every row. I ran the two rows with no state
again, each from no page and after a built page:

| State | Exit code, both starts | Page | The page's row |
|---|---|---|---|
| ask file named `Bad.txt`; ask file whose first line is not `# ` | 2 | none, or the old one with "could NOT run" | right |
| question with no `**Decide:**` line; with one choice; with a blank line before two | 0 | built, with "names no decision", "offers 1 option(s)", "offers 0 option(s)" | right |
| question in the page's form (control) | 0 | built, no warning | right |

Fewer words is already done where it paid: round 3 changed the question row to "a warning on it says what is missing".
A further cut is one more fold of the page, which is what made each finding. Not a backlog row either: the text join is
refuted, and the strong form waits on a spec change nobody asked for.

**4. Words or code:** none. `w4-missing-input-R4`, `w4-missing-input-R12` and `w4-conventions` are MET here at head.

## 5. Does it change the spec or loosen a refusal?
No. Spec P9 (a) to (d), lines 177 to 181, stands as written. The rule's line "Whether what the page says is true is for its
reader: this does not judge it" stands. No target, case or mutation is added, changed or removed.

## Not checked
- The mutation cost in seconds: no mutation was written or swept. "About two" is a count of the join's two branches.
- The join is a prototype, deleted with the scratch folder. A join by a row id on each page row was not built.
- Ten of the thirteen row targets were not run again here. `R4`, `R12` and `w4-conventions` were.
- CX2-1's class at head: I did not search the page for another pointer to a file that is not shipped.
