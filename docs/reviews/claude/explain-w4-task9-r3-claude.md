Reviewed head: 048abcf1a81fca00675778d406752f73bc4b9eb6

# Review — explain wave 4, Task 9, round 3, Claude half

All trials ran in a clone and in scratch projects under one `mktemp -d` folder, with their own HOME, TMPDIR and page root.

## Findings

### CL3-1 — MAJOR — with a registered page runner, the printed copy command cannot work, and following the file loops

- **Place:** `scripts/goal-tree.py`, the missing-threads refusal in `main` (`_copy_command(THREADS_TEMPLATE, threads)`); `.claude/commands/goal-tree.md` lines 14–20.
- **Claim:** A and C: the printed command puts the template where the builder reads it, and the file can be followed through the registered-runner ending.
- **What is true:** the runner builds in a private clone and removes it, so both paths of the command name a folder that is gone. Trial: this repository's files with `docs/goal-threads.md` removed on the branch of a scratch origin.
  1. `goal-tree.py`: rc 2, "run `python3 scripts/regen-pages.py --page goal-tree`".
  2. That command: rc 2, the threads refusal, then `cp -n …/tmp/regen-pages-<random>/tree/scripts/goal-threads-template.md …/tmp/regen-pages-<random>/tree/docs/goal-threads.md`.
  3. The `cp`: rc 1, "No such file or directory". The project still has no threads file.
  4. With `docs/goal-threads.md` then made by hand in the project and not committed, step 2 refuses again in the same words: the runner reads origin's branch, not the working tree. "Run the first command again" never ends, and nothing says the file must be merged first.
- **Bound:** no file is lost. A project of the goal-tree subset alone has no runner; there the command works.
- **Smallest fix:** when the build runs inside the runner's clone, print the template's name and "add the file and merge it" in place of a `cp`; and one sentence in the command file for a refusal that came from the runner.

### CL3-2 — MAJOR — the page's FAILED marker and the runner's `--all` line lose the reason

- **Place:** `scripts/regen-pages.py`, `report` and `mark_pages` (both keep `[-200:]` of the joined output), fed by the new two-line refusal.
- **Claim:** E: everything that reads the builder's output is still right.
- **What is true:** the `cp` line alone is longer than 200 characters, so it is all that is left. The marker written beside the page in the trial (`<scratch>` shortens the path here):
  `exit 2: en-pages-8o0_wmp7/tree/scripts/goal-threads-template.md <scratch>/tmp/regen-pages-8o0_wmp7/tree/docs/goal-threads.md`
  and `regen-pages.py --all` prints "goal-tree NOT rebuilt (exit 2) — its page is STALE:" followed by the same kind of path. With macOS's ordinary temporary folder the `cp` line is 209 characters by calculation, so the reason is lost there too. The one-line refusal of `e0c41213c` ("CANNOT RUN — docs/goal-threads.md does not exist, so there is no tree to draw.") fits in the 200.
- **Smallest fix:** the CL3-1 fix, if its text is short; or put the `CANNOT RUN` line in the marker and report instead of the last 200 characters.

### CL3-3 — MAJOR — a failed build that is neither CANNOT RUN nor a named line has no instruction, and the old tree is printed as if fresh

- **Place:** `.claude/commands/goal-tree.md` lines 22–26 and rule 1 (lines 34–37).
- **Claim:** C: every ending has an instruction, and the reader is told the truth.
- **What is true:** with a snapshot already logged, each of these ends rc 1 without the words `CANNOT RUN` and without naming a line of the threads file, while `--print` then exits 0 with the previous tree:
  - an empty threads file: "MALFORMED — no `## GOAL <slug>` is declared, so there is no tree to draw";
  - a threads file that cannot be read (mode 0): a Python traceback, `PermissionError`;
  - a threads file that is not UTF-8: a traceback, `UnicodeDecodeError`.

  The file asks for a warning above the tree only after `CANNOT RUN`, and tells the reader "the snapshot was taken a moment ago". Here that is false: nothing was logged.
- **Same gap, less harm:** a malformed `.claude/agenda-log.jsonl` gives rc 1 although the snapshot was logged and the page built. A malformed `.claude/goal-tree-log.jsonl` makes both commands exit 1 naming a line of the log. Neither has an instruction.
- **Smallest fix:** key the instruction on the output: "unless the build said `snapshot logged`, nothing was logged; if a tree is printed it is an old one: say so above it, and give the build's message."

### CL3-4 — MINOR — with a snapshot, a missing features file refuses the second command too

- **Place:** `.claude/commands/goal-tree.md` lines 22–26.
- **Claim:** C: after a `CANNOT RUN` that names no command, the printed tree is the last snapshot; the second command is refused only when there is no snapshot.
- **What is true:** snapshot logged, then `docs/features.md` removed: the build is rc 2, and `--print` is also rc 2, "docs/features.md cannot be read". No tree is printed, though a snapshot exists. Both refusals are visible, so the reader is not misled for long.
- **Smallest fix:** "If the second command is refused too, there is no tree to show: give both refusals."

### CL3-5 — MINOR — a folder at the threads path swallows the template

- **Place:** `scripts/goal-tree.py`, the test `threads.is_file()` and the text "does not exist".
- **Claim:** A: the command puts the template where the builder reads it.
- **What is true:** with a folder at `docs/goal-threads.md`, the refusal says the file does not exist. `cp -n` exits 0 and writes `docs/goal-threads.md/goal-threads-template.md`, so the next build refuses in the same words.
- **Smallest fix:** say "is not a file" and print no command when something is at the path.

## Held

- **A.** The printed command, run from `/`, in 297 trials over 11 folder names (spaces, both quotes, `$HOME`, backquotes, a leading dash, a newline, non-ASCII, `;&`, `!`, `*?`), three shells (sh, bash, zsh) and the states of the path (none, file, empty, unreadable, link, broken link, folder, no `docs/`). No existing, empty or unreadable file and no link target was changed. It also worked in a linked worktree under zsh. With a broken link, `cp -n` keeps the link and writes the template at the link's target; the command file says to stop in that case. Exceptions: CL3-1, CL3-5.
- **B.** `gen-features-page.py --self-test`: 132 of 132. Only it and `goal-tree.py` call the helper.
- **C.** With no snapshot: threads missing, then also features, the backlog, or the asks folder missing. Each fits the "no snapshot yet" sentence. The plain route (refusal, copy, build, print) ends with a snapshot, a page and the template's thread. A renamed file, once moved, builds. Backlog missing with a snapshot: rc 2, and the last tree is replayed, as the file says.
- **D.** After the copy and with no answers file, `check-features.py` is rc 2, CANNOT RUN; with `{"answers": []}` it is rc 0.
- **E.** `--agenda` and `--snapshot` with no threads file: rc 2, both lines. The session-start hook runs `--owed-idle`, which is dispatched before this refusal. The changed `--agenda` case still checks rc 2, "does not exist" and nothing written. Exception: CL3-2.
- **F.** The four targets were MET at the head. Each went NOT MET when its product was broken in the clone:
  - `w4-missing-input-R1`: the refusal no longer names the template;
  - `w4-command-shipped`: the command file removed from `shipping-sets.json`;
  - `w4-command-text`: the file runs `regen-pages.py`, "no script of the subset";
  - `w4-command-followed`: the same break, and separately a block that logs a snapshot but builds no page ("the page: no page").
- **G.** `check-plan-code.py --anchors .`: every anchor resolves once and every count equals its pin.
- **I.** Not a loosening. By reading the diff: no check is removed or made to pass on less, and the wave's target list grew.

## Not checked

- **A.** GNU `cp` (only macOS `/bin/cp` was available).
- **B.** Wave 3's P3 going red on a plain `cp` was not re-run.
- **C.** A malformed line with a snapshot already logged was not run as its own trial; rule 1 has an instruction for it. Whether the tracebacks in CL3-3 are older than this branch.
- **E.** The FAILED banner as the page server shows it: the marker file was read, not the page.
- **F.** One or two breaks per target, not every clause of each.
- **G.** The mutations were not run, so whether each case goes red for its named fault rests on the anchors only. The growth row was not re-derived.
- **H.** The shipping sets were read only for this command file; the comments and docstrings were not read one by one, and `check-shipping-sets.py --self-test` was not run.

VERDICT: NOT CONVERGED
