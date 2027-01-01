Reviewed head: 11f4645b551341e6681f0fd4902341099ad27e84

Trials ran on a scratch export of this head beside origin/master's script, each plan text through both `check` functions.

## Findings

**CL1-1 — MINOR — `scripts/check-plan-task-order.py` `check`, backlog row 1007.**
Claim: an unreadable task heading with interfaces under it is CANNOT RUN "with its line".
True instead: when NO heading of the plan is readable, the older "no Interfaces blocks parsed" stop comes first. The run is rc 2, but it names no heading and no line. 27 of the 115 plans on disk hold a heading `heading_faults` refuses (26 begin with `## Task 1:` or another `## Task N:`, one with `### Task 1.1:`), and all 27 get only that message: `CANNOT RUN: no Interfaces blocks parsed from ... the plan's shape changed or the parser is broken`. Two `### Task 5:` headings with no interfaces get the same message, so those are not named either.
Fix: compute `heading_faults` before the empty check and print its sentences there too (this changes the output for those plans, not their rc); or say so in the docstring and the row.

**CL1-2 — MINOR — `_TASK_LIKE`, its comment, and the docstring's bound.**
Claim: the comment says "a heading that names a task in any spelling"; the docstring's bound says only a heading that does not say `Task` and then a number is missed.
True instead: the pattern needs `Task` to be the FIRST word, with the digit straight after it. Each of these, placed between Task 5 and Task 6 and consuming what only Task 6 produces, is rc 0 "no forward references" (also rc 0 on origin/master): `### DONE Task 5b: x`, `### [x] Task 5b: x`, `### New Task 5b: x`, `### Phase 2 / Task 5b: x`, `### Tasks 5b: x`, `### Task No. 5b: x`, `### Task_5b: x`, `> ### Task 5b: x`. The first four do say `Task` and then a number.
No plan on disk that the check judges has such a heading with interfaces under it, so nothing is hidden today.
Fix: correct the comment and the bound ("does not BEGIN with `Task` and a number"). Widening the pattern needs a corpus run first: `## Verification (post Task 3)` is honest prose.

**CL1-3 — MINOR — `heading_faults`, honest plans refused.**
Claim: a refused heading has interfaces that "would be lost or read as another task's".
True instead: three honest shapes are refused (old rc 0, new rc 2), and the sentence is false for them:
- `### Task 5: a`, then `#### Task 5 context`, then Task 5's own `**Interfaces:**`: the parser reads that block correctly as Task 5's.
- `#### Task 5a - part` whose only interfaces are a sample inside a code fence (`_INTERFACES` searches the raw lines, not `prose`).
- a last section `## Task 5 review` whose prose mentions `**Interfaces:**`, or that is followed by `## Contract` with a bullet `- Produces a page` (the text runs to the next TASK heading, not the next heading).
No plan on disk is refused, and CI reads only the slice A plan.
Fix: search `prose[n:end]` instead of `lines[n:end]` (removes the second shape), and state the other two in the docstring.

**CL1-4 — MINOR — `heading_faults`, a fault hidden by a fence.**
Claim: an unreadable heading with interfaces under it is a fault.
True instead: two shapes still pass with rc 0 (also rc 0 on origin/master):
- `### Task 5B: q`, a fence that quotes `### Task 7: eg`, then 5B's interfaces. The fenced heading ends 5B's text, so 5B has "no interfaces", and its Consumes is charged to Task 7.
- a fence never closed, closed with fewer or other marks, or a "```md" block that holds a "```bash" block. Everything below is read as fenced, so a real `### Task 5B:` there is not seen, while `parse_plan` still reads the readable headings there. The docstring says a fenced unreadable heading does not count; it does not say an unclosed fence switches the check off for the rest of the plan.
Fix: end the text only at headings that stand outside a fence; add the unclosed fence to WHAT IT CANNOT SEE.

## Held

- **A.** One plan and a run over several: a repeated key with interfaces is rc 2, with every heading and its line, also with CRLF line ends, `Task 7`/`Task 07`, and a second heading without interfaces. There is no other answering mode. Exception: CL1-1.
- **B.** Refused with their line: `### Task 5B:`, `### Task 5b` without a colon, `### Task (5b):`, `### ~~Task 5b~~`, a heading with a symbol before `Task`, and the twelve spellings of the case. The choice not to refuse a heading without interfaces hides no fault on disk: the only two such headings in judged plans are `#### Task 3a` and `#### Task 3b` of `2026-09-04-banner-guard-inverse.md`, neither with interfaces. It can hide one when the interfaces are spelled in a way the parser does not read under a good heading either (`- **Consumes:**`, `#### Interfaces`): an older limit, the same for `### Task 5b:`.
- **C.** 115 plans, each alone, with an empty export set and with the real one (594 names): rc and output are equal for all. With the real set: 66 rc 2, 45 rc 0, 4 rc 1. All plans in one run, and the 49 judged plans in one run: equal. No trial went from refused to passed; a plan with a forward reference and a repeat goes from rc 1 to rc 2.
- **D.** Fences of three and four backticks, of tildes, and indented by two spaces hide an example heading with its interfaces, and a real one after the close is seen. Four spaces is no fence, as in CommonMark. A readable heading in a fence counts, as stated. No judged plan on disk has a readable task heading in a fence. Exceptions: CL1-3, CL1-4.
- **E.** All 20 mutations die through the case they name (20 measured, 0 not ok). `--anchors .` is clean. The self-test is 33/33 in the worktree, in an export without `.git`, and in the C locale with UTF-8 mode off. The cases use no permission, clock or network, so root and load do not matter to them.
- **F.** 33 cases and 20 mutations are right (10 + 3 + 7). `page_markup.py` reads as `page_markup`, and `scripts/page_markup.py` names nothing. `check-sweep-growth.py` against the base branch: growth 0.4 s, allowance 1 s, covered. The self-test costs the same as before within noise. The rows are right, except the words "with its line" (CL1-1).
- **G.** No id was given, so by place:
  - `check`, the new `if faults` return 2: not a loosening. It only adds refusals, after the two older rc 2 stops and before any pass.
  - `check(paths, preexisting)`: not a loosening. The one caller passes `repo_exports()`, as the function did itself.
  - `_TASK_HEAD = _WORK_LINES.TASK_HEAD`: not a loosening. Same object, loaded once.
  - `_TASK_LIKE` and `_INTERFACES`: not a loosening. New patterns, used only to refuse.
  - The edited anchor of the older lettered-task mutation: not a loosening. It still dies through the same case.
  - The pin 10 -> 20: not a loosening. It rises with the manifest.
  - The growth row of 1 s: not a loosening. It covers 0.4 s of real growth.

## Not checked

- A real Linux machine and a run as root: judged by reading and by the C-locale and no-`.git` runs.
- `check-selftest-counts.py` over the whole repository: NOT RUN to its end (stopped after about 12 minutes on a loaded machine). The one count this change moves was checked by hand: the docstring says 33 and the suite runs 33.
- Claims A to D, F and G: nothing else left out. Also run with rc 0 in this worktree: `check-fixture-variation.py`, `check-ratchet-contract.py`, `check-docs.py`, `check-features.py`, `check-backlog-closure.py`, `gen-backlog-page.py --self-test` (356/356).

VERDICT: CONVERGED
