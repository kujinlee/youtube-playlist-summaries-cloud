Reviewed head: c578f0610782ea8f5595ce30a8805c8f0511507a

## Findings

### CL-1 — MAJOR — the command file sends a project with a renamed threads file to the template, over its own work
- **Place:** `.claude/commands/goal-tree.md`, the paragraph after the two commands ("If the command it names copies a template, the project has no file of that name yet: run it"), with the refusal in `scripts/goal-tree.py` `main` (`copy = …_copy_command(THREADS_TEMPLATE, threads)`).
- **Claims:** A (never overwrites work), B (no case loses work), E (the command file followed to the letter in a new project).
- **What is true:** the refusal has two cases, and prints the `cp` in both: "If the project keeps its threads under another name, move that file there; if it has none, start from the shipped template". The command file drops the first case and says to run the command. Run in a scratch project that keeps its threads in `docs/our-threads.md`:
  - only the named command, as the command file says: the build then exits 0 and the page shows the template's example thread, and nothing of the project's own;
  - the file moved as the refusal says, then the named command run as the command file says: `cp` exits 0 and replaces the moved file. The project's text is gone from `docs/goal-threads.md` and, having been moved, from everywhere in the working tree (a committed copy is still in git). The `cp` has no guard.
- No target or case sees it: `w4-command-followed` starts with the threads file in place, and the suite's renamed project runs the `cp` without the move.
- **Smallest fix:** in the command file: "If the command it names copies a template, first look for the project's threads under another name: if there is such a file, move it there and do not run the command; if there is none, run it, say so, and run the first command again."

### CL-2 — MINOR — rule 1 of the command file is false here if read alone
- **Place:** `.claude/commands/goal-tree.md`, rule 1: "If the build exits 2 (CANNOT RUN), say so above the tree: nothing was logged."
- **Claim:** D.
- **What is true:** in this repository a runner is registered, so the first command always exits 2 with `CANNOT RUN` (read in `main`; the text ends "Nothing was logged or written"), and the runner it names then logs. Rule 1 has no exception for that, so it asks for a false line above every good tree. The paragraph above it states the condition correctly ("named no command, or the command it named said so"); the two disagree. The old text had one command, so its rule 1 was true.
- **Smallest fix:** "If the build ends with nothing logged (above), say so above the tree."

### CL-3 — MINOR — the template turns the shipped `check-features.py` from pass to CANNOT RUN, and nothing says so
- **Place:** `scripts/goal-threads-template.md`, "the three files work together as they are".
- **Claims:** C, E.
- **What is true:** in the scratch project, with no threads file `check-features.py` exits 0. After the template is copied it exits 2: "CANNOT RUN — …goal-tree-answers.json FileNotFoundError, so G2 cannot check its `goal:` keys". The goal tree's own page does work with the three files. The check's behaviour is older than this branch; the sentence is new.
- **Smallest fix:** say "the goal tree page works with the three files as they are", and name the answers file `check-features.py` also wants.

### CL-4 — MINOR — a folder name with a backtick breaks the printed command
- **Place:** `scripts/goal-tree.py`, the refusal's `` `{copy}` ``.
- **Claim:** A.
- **What is true:** the command itself is quoted correctly and works, but it is printed between backticks, so with a backtick in the path the text between the first pair is not the whole command (tried with a folder named ``b`id`t``). Rare, and a reader who copies the whole line by eye is unaffected.
- **Smallest fix:** print the command on its own line, as `gen-features-page.py` does.

## Held

- **A, the rest:** `_copy_command` run from `/` put the template at the wanted path for folders with a space, a single quote, a double quote and `$HOME`. A project with no `docs` folder: the suite's case runs it and passes. An empty threads file exits 1 (malformed) and names no copy command, so nothing is overwritten. An unreadable threads file ends in a PermissionError traceback with exit 1 and no copy command; the read is not guarded, and this diff did not add it.
- **B:** the refusal's own words are right for a renamed file. The loss needs the command file's instruction as well (CL-1).
- **C, the rest:** the template parses with the features and backlog templates and draws one goal with one thread. Its grammar sentences agree with `parse_threads`. It names nothing of this repository. It carries no date that expires.
- **D, the rest:** the sentences lost from `e0c41213c` (git-ignored log, fresh origin tree, "the edit itself also triggers a snapshot", the port) are covered by new wording or change no step. "origin's default branch" is true here.
- **E, the rest:** in the scratch project the two commands exit 0, the page is written and the thread is printed. With no threads file and no renamed one, following the text works. In a project whose default branch is `main` the sentence "origin's default branch" becomes true only with Task 8, a merge-order matter and no finding.
- **F:** `--closure … --subset explain-wave-4`: 0 gaps. Both files are listed once, under `goal-tree`. With the command file taken out of the map, `w4-command-shipped` goes NOT MET.
- **G:** all four targets are MET at this head. In a scratch copy: a template without its thread, `w4-command-followed` NOT MET; a refusal without the template's name, `w4-missing-input-R1` NOT MET; a first command that no longer builds, `w4-command-followed` NOT MET; a command file without `CANNOT RUN`, `w4-command-text` NOT MET. The thread's words stay typed in the instrument, so the copied template cannot prove itself.
- **H:** `goal-tree.py --self-test` 1161 of 1161. `check-plan-code.py --anchors .`: 126 manifests, 11412 entries, each count equal to its pin. I applied the two new mutations by hand and ran the cut 6 cases: each reddens the case its `expect` names. The re-bound `--agenda` entry, with the whole suite: its named case is red, so it still holds its rule. `check-sweep-growth.py`: covered (771.8 of 772 s).
- **I:** `check-docs.py`, `check-reference-namespace.py` and `check-fixture-variation.py` pass. False or incomplete sentences are CL-1 to CL-3.
- **J:** not a loosening. Four targets are added to the required list in `WAVE4_REQUIRED` and `.github/workflows/ci.yml`; the re-bound mutation keeps its rule; no case or requirement is removed.

## Not checked

- **A, D:** the runner (`regen-pages.py --page goal-tree`) in a scratch clone. The CI-capacity hook refused that trial twice and I did not override it. So I did not see the runner build the page, nor which path the refusal names when the runner's private clone has no threads file (it may name the temporary clone). A linked worktree was not tried either.
- **F:** `check-shipping-sets.py --self-test`, `check-selftest-counts.py` (stopped unfinished, too long).
- **G:** the other targets of wave 4, and those of waves 1 to 3.
- **H:** CI's own mutation run; the two new mutations against the whole suite; the self-test of `check-explain-waves.py`.
- **I:** `check-features.py` against this repository.
- **B, C, E, J:** nothing further left out that I know of.

VERDICT: NOT CONVERGED
