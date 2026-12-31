Reviewed head: 7ba0249e84fd8dc0053c58cd4c8078b9ef31b83f

All runs: scratch projects of the shipped files only (24 components), branch `main`, a bare origin, a stand-in `gh`, scratch HOME.

## Findings

**CL1-1 — MAJOR — `scripts/goal-tree-conventions.md`, "What must be there": two projects on one computer replace each other's page, and the page does not say so.**
Without `EXPLAINER_SERVE_ROOT` the page goes to `~/explainers/goal-tree.html`, one path for every project. Ran two scratch
projects A and B with one scratch HOME and the variable unset: both exit 0, both print `<home>/explainers/goal-tree.html`, and
after B's build the file holds B's request (`grep -c BBB` = 2). No warning. The cure is written in another shipped file
(`.agents/skills/shared/explainer-delivery.md:86-90`), which this page neither repeats nor names.
On the machine of this repository it is worse: the same file (lines 98-100) says `~/explainers/` is a link to this repository's
`docs/explainers/`, so (INFERRED from that text, not run) a reader's first build in a new project there replaces this
repository's served goal tree. Not a Blocker here: this commit changes no code, and the default folder is not its doing.
Smallest fix: "The page goes to `~/explainers` unless `EXPLAINER_SERVE_ROOT` names another folder. Set it to
`$PWD/docs/explainers`, from the project's top folder, so that two projects do not replace each other's page."

**CL1-2 — MAJOR — same section: the Python version is a need, and it is not named.**
`/usr/bin/python3 --version` = 3.9.6 on this Mac. `/usr/bin/python3 scripts/goal-tree.py` in a complete scratch project ends in a
traceback: `scripts/ask_answerer.py", line 840 ... TypeError: unsupported operand type(s) for |: 'type' and 'NoneType'`. No page,
no message that a reader can act on. Smallest fix: a row "Python 3.10 or later".

**CL1-3 — MAJOR — the `docs/asks/` row: "one file for each question" is an instruction whose follower gets no page.**
In a complete project, `docs/asks/colour.md` holding a question: exit 2, "the name is not YYYY-MM-DD-<slug>.md", and no page. The
table "When a file is there but cannot be read" has no row for it. With a right name and free text the build is exit 0, but the
tree says "flagged [needs-you] but names no decision — add a '**Decide:** <question>' line with at least two options". The page
gives neither form, and neither do the three templates. Smallest fix: the form of the name, the `**Decide:**` line with its
options, and a row in the third table.

**CL1-4 — MINOR — the `origin` row does not say that `origin` must be on GitHub.**
The real `gh pr list` in a project whose `origin` is on another host: rc 1, "none of the git remotes configured for this
repository point to a known GitHub host". A failed `gh pr list` is row R6: exit 2, no page. The row asks only for "a git remote
named `origin`", and the `gh` row blames the login. Smallest fix: "a git remote named `origin`, on GitHub".

**CL1-5 — MINOR — "When the work is finished ... The thread then leaves the page": two surprises are not told.**
Following the page's own example, `--done setup-note` prints "⚠ this entry's thread is on NO tracked goal on origin/main ... add
under `## GOAL welcome-screen`" (exit 0). That reads like an error and asks for something the page does not. After the next build
the thread is gone from the current tree (`--print`: 0 lines), but its words are still twice in the page, in its earlier trees.
Smallest fix: "leaves the current tree at the next build; the command warns you when the thread is not in the threads file on
`origin`, which is expected in this example".

**CL1-6 — MINOR — claim D: `w4-conventions` accepts an example block that fails when pasted.**
`w4_examples` takes the `--add` line out of all fenced text and ignores the other lines. With `cd /no/such/folder && exit 9` put
first in the bash block it returns the same example as for the real page, so the rule sees no difference, while its docstring
says "its first example runs". Smallest fix: refuse a first block that holds another command, or state the bound.

## Held

- **A.** Rows run by hand, each with and without an earlier complete run: R1 to R6, R8 to R13, and an `origin` without the
  default branch. Exit code, message and page (untouched, built from the old snapshot, none, or new) agree with the page in
  each. R7: every project was on `main`, with no `master`, and was built. R13 with three wrong shapes; `{"answers": []}` and one
  full answer are accepted without a warning. `asked` may be left out, though the page says each answer has four texts (harmless).
- **B.** Both examples pasted into bash 3.2 and zsh: exit 0, the entry is "declared in the ledger", the blocker line is under its
  goal, `--done` exit 0. The `.gitignore` lines hide all three files. A clone without `.gitkeep`: exit 2, `docs/asks/ is
  missing`. The default branch renamed on origin: exit 2 in the clone, then the page's two commands, then exit 0.
  `check-ask-store.py` plain: exit 1. `session-state.py` plain: nothing about a nightly run.
- **C.** From an empty folder, step by step in the order of the page, with the three templates: the page is built at the last step,
  exit 0. Before `git init` the refusal names git. The gaps are CL1-1 to CL1-4.
- **D.** Both targets are in ci.yml, in `WAVE4_REQUIRED` and in both literals of the suite. The two targets with `--only` and
  `--require`: 2 met, rc 0. `--self-test`: 500/500. The real page less any one of its 13 table rows is refused for a missing line
  (either answers-file row gives R13). From the suite's cases, not re-made by hand: a missing example, an example that exits
  non-zero, no `.gitkeep` sentence.
- **E.** components.json +1 line; shipping-sets.json +3 -1: the page in two lists, and `expected_count` 3 to 4. Closure: 0 gaps.
- **F.** Not a loosening: two targets become required (ci.yml, `WAVE4_REQUIRED`) and `W4_NOT_YET_REQUIRED` is emptied by that. No
  target leaves a list.

## Not checked

- A real GitHub remote with a real login: `gh` was a stand-in, except in CL1-4. The full wave 4 run and the mutation sweep.
- The page in a browser: its text was read, not looked at.
- Linux, and Python 3.10 to 3.13. Runs were on 3.14, and 3.9 fails; "3.10" in CL1-2 is INFERRED from the `X | None` that fails.

VERDICT: NOT CONVERGED
