# Architecture review (Phase 6, narrow): the words of the result (`w4-t14`, backlog #1115)

**Verdict: LAND WITH A NAMED SMALL EDIT.** One sentence of row 1115 is false on this tree, and it is false for the
same cause as the findings of rounds 2 and 3: the row repeats a fact that another file owns. The edit deletes that
sentence. After it the row states no need of its own and only points to the page that owns the list.

In `docs/backlog.md`, row 1115, **Result**:
- **Old:** `page once the project is set up as the shipped page `scripts/goal-tree-conventions.md` says. It needs Git 2.47 or later too: CI ran 2.56.1, and an older git gets no page (backlog #1144). What the command`
- **New:** `page once the project is set up as the shipped page `scripts/goal-tree-conventions.md` says. What the command`

**This verdict is wrong if** a project that holds the 30 files of the subset `explain-wave-4` and is set up as
`scripts/goal-tree-conventions.md` says gets no page from `python3 scripts/goal-tree.py`; or if, after the edit, row
1115 still states a need of a new project in its own words.
**Subject:** the joined branch at `34e12a6a4`. **Armed by** rounds 2 and 3 of `w4-t14`, "the words of the result".

## 1. Each finding of the component: its cause

| Finding | Cause | Caused by the fix before it? |
|---|---|---|
| CX1-1, CL1-1 (round 1) | The result repeated the row's own test, "only the shipped files", as what was built, and named no input. | No: first round. |
| CX1-2 (round 1) | "today" stood in a sentence about the day of filing. | No. A word that lagged; prose floor. |
| CX2-1 (round 2) | Round 1's fold wrote six inputs into the row. The shipped page has eight lines of needs, so the copy lacked Python 3.12 and the page folder. | Yes. The fold made a second list. |
| CL3-1 (round 3) | Round 2's fold replaced the list with a pointer, and added "that page is the full list". The page did not name the git version that `git refs verify` needs. | Partly. The claim "full list" was the fold's. The gap between page and program was older (PR #718). |
| New, found here | Round 3's fold wrote the git fact into the row. On this branch backlog #1144 changed the program and the page (`8f1a84545`), and the row's copy stayed. | Yes. See section 4. |

Three folds in a row each put a fact about needs into the row, and each time its owner said something else: one cause.

## 2. Who states what a new project needs

| Place | What it says | Role |
|---|---|---|
| `scripts/goal-tree-conventions.md`, *Before the first run*, *What must be there*, *What may be missing* | Python 3.12, a page folder, three documents, `docs/asks/`, `origin`, `gh`. Git: any; an older one is named as tried. | **The owner.** It is shipped, and it is the only one a new project can read. |
| The wave 4 spec, table R1 to R13 | What the command answers when an input is missing or wrong. | Owns the answers, not the setup. R1 to R6 are the six rows of *What must be there*. |
| `docs/backlog.md` row 1115, **Result** | Points to the page, then adds "It needs Git 2.47 or later too". | A pointer, plus one copied fact. |
| `docs/backlog.md` row 1144, **Result** | "The page is now built with it", for git 2.43. | Owns the history of the git defect. |
| `docs/marketplace/wave-4-acceptance.md` (*How to read it*) and `.claude/commands/goal-tree.md` | The first sends the reader to the spec's table; the second says what to do at a refusal. | Neither states a need. |

**Where they disagree today:** row 1115 against the page and against row 1144, on git only. Nowhere else.
**The owning page against the program (run).** Two projects from the 30 files, each set up as the page says: three
templates copied, `docs/asks/.gitkeep`, branch `main` in a bare `origin`, a stand-in `gh`, its own HOME and
`EXPLAINER_SERVE_ROOT`. Both ran `python3 scripts/goal-tree.py`, with Python 3.14.4 on macOS.

- With git 2.49.0: exit code 0, `goal-tree.html` written.
- With a stand-in `git` that refuses `refs` and answers `git version 2.43.0`: exit code 0, `goal-tree.html` written. Its
  log shows one `refs verify` and one `version`: the path of `refs_problem` in `scripts/goal-tree.py`.

So the page's git line is true on this tree, and I found no need that the page leaves out.

## 3. Can a redesign remove the cause?

Yes, and it is small: **the row points and states nothing.** This is not the prose floor. The prose floor is a
sentence that lags its own subject; here the row kept a copy of another file's subject, and a copy can be removed.
- Round 2's ruling, "the row lists nothing, so it cannot leave anything out", named the right design. It was not
  carried out: the fold added "that page is the full list", which is a claim about the whole list.
- Round 3's ruling, "the row now names the version and claims no full list", went back on that design. Naming the
  version is a list of one. It was false within a day, on the branch that lands it.
- Round 3 answered "prose" to *thrashing or prose floor?*. Not for this component: two rounds and this review each
  found a fold-caused fault of one kind, and removing the copy ends it.

The present text is not yet the redesign: one copied fact remains, and the edit removes it. The claim that stays,
"set up as the page says, one command builds the page", is tested by one run, and section 2 ran it.

**What no edit of the row removes:** nothing compares the page's list with what the program reads. The R targets prove
that the program names each missing input; none proves that the page lists each one. CL3-1 was that gap. It belongs
to the page and a check, not to this record. NOT FILED: this review may write one file only.

## 4. Is any sentence false on this tree?

| Document | Result |
|---|---|
| Row 1115, "It needs Git 2.47 or later too: CI ran 2.56.1, and an older git gets no page (backlog #1144)." | **FALSE.** Run: the stand-in 2.43 got a page. Read: the page says "With an older one (tried with 2.43) the page is built too"; row 1144 says "The page is now built with it." The sentence is true on `origin/master`, where `goal-tree.py` has no `REFS_VERIFY_SINCE` and the page says "Git 2.47 or later". |
| Row 1115, the other sentences and the status cell | None found false. "One command builds the page" was run. The four pull requests and "37 targets MET" agree with the record and the roadmap (read). |
| `docs/marketplace/wave-4-acceptance.md` | None found false. It says nothing about git or setup (`grep`, and the first 40 lines read). |
| `docs/roadmap-to-launch.md`, the wave 4 line | None found false. It agrees with the record on the step, the 37 targets, the four pull requests, 1.69 and 255 minutes (read). |
| `docs/marketplace/spend-log.md`, the wave 4 part | No sentence on git or setup (`grep`). Its figures: NOT CHECKED. |

**Seen, outside this component, a lead only:** with the whole package's files, `scripts/regen-pages.py` among them, the
plain command exits 2 and names the runner. The spec puts the runner outside wave 4. I did not run the runner.

## Ran, read, not checked

- **Ran:** the two builds above and the one with 40 files, in scratch folders with their own HOME;
  `subset_files(…, "explain-wave-4")` of `scripts/check-explain-waves.py` for the 30 files; `git show origin/master:…`
  for the page, the program and both rows; `python3 scripts/check-docs.py`.
- **Read only:** the three rulings, rounds 2 and 3 in full, round 1 through its ruling, the spec's table, ADR titles.
- **NOT CHECKED:** a real git older than 2.47 (row 1144 says one was run; I used a stand-in). Python 3.12 or older.
  Linux. A real GitHub remote and `gh` login. The CI log. The spend log's figures. Any suite or mutation.
  `gen-backlog-page.py` and `check-review-recorded` on a tree with the edit: whether the final-tree gate then asks for
  more is NOT VERIFIED.
