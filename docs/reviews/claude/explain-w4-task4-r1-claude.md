Reviewed head: d2c1f6706207ac47c3704be62c26ff73b08dd91c

Subject: `git diff 7519ce2ab..d2c1f6706` (wave 4 plan Task 4). Claude half, round 1. Read independently of the Codex
half. Trials ran in a scratch clone; "rule on X" below means the module of this head was loaded and the named function
was called on X.

## Findings

### CL-1 (MAJOR) `w4-command-text` says MET for a command file that names a port
- **Place:** `scripts/check-explain-waves.py:5717` (`W4_PORT`), used at `w4_command_text_rule`; its message says "no port".
- **Claim:** spec P7 (b): the text names "no port number". Plan Task 4: a port is, among others, "`port` followed by a
  number". The docstring: the command file names "no port".
- **True instead:** the pattern reads only a lower-case `port`, with nothing but spaces, `:` or `=` before the number.
  A capital letter or Markdown's own backticks defeat it. `w4_command_text_rule` on a text that is otherwise MET, plus:

  ```
  'on port 7391'     (False, 'a port: port 7391')
  'on Port 7391'     (True, '2 scripts, each of the subset; no port, no row; the four kept things are there')
  'on port `7391`'   (True, '2 scripts, each of the subset; no port, no row; the four kept things are there')
  'port number 7391' (True, '2 scripts, each of the subset; no port, no row; the four kept things are there')
  ```

  Also by the real command: in the clone, with Task 10's likely result in place and the sentence "the page on port
  `7391` (Port 7391, port number 7391, backlog row 363)" in the command file, `--wave 4 --run --only w4-command-text,…`
  printed `MET: w4-command-text — … no port, no row`. Task 10 rewrites this very sentence, and the address in it today is
  refused only for its `127.0.0.1` and its `:`.
- **Bound:** today's file is refused correctly. The false MET needs a future text.
- **Smallest fix:** ``re.compile(r"127\.0\.0\.1|localhost|:\d{2,5}(?!\d)|\bports?\b(?:\s+number)?[\s:=`*]*\d+", re.I)``,
  and one refused text each for the capital and the backticks in the case.

### CL-2 (MINOR) "Cell by cell" does not compare three things in the spec's table
- **Place:** `scripts/check-explain-waves.py:10838` (`_w4_spec_rows`) and the case at `:10858`.
- **Claim:** the case's name: "each row says what the spec's table says, cell by cell".
- **True instead:** the spec was changed in the clone, one change at a time, and the case was run on each. It stayed green
  with the two page columns' headings swapped, with R7's input as "a branch not named `master`", with R7's words cell as
  "none, but a warning", and with R1's "and never the path of the shipped template". Controls: R2's exit code 3 and R9
  dropped each turned it red. By eye, all thirteen rows equal the spec today, so no row is wrong.
- **Smallest fix:** compare the heading line with a literal, and hold the first cells and the prose of the words cells as
  literals in the case.

### CL-3 (MINOR) The follower gives a trailing comment to the program as arguments
- **Place:** `follow_command_file`, `shlex.split(line)` in `refused` and in `run`.
- **Claim:** it does what the command file says.
- **True instead:** `python3 scripts/goal-tree.py --print  # the tree` runs with
  `['scripts/goal-tree.py', '--print', '#', 'the', 'tree']`. A reader's shell drops the comment. The likely effect is a
  false NOT MET, not a false MET. `~` and `*` are likewise passed as they stand, though only a shell expands them.
- **Smallest fix:** `shlex.split(line, comments=True)` in both places; add `*`, `~` to the held characters, or say the bound.

### CL-4 (MINOR) `w4_followed_rule` does not ask what its docstring says of the named command
- **Place:** `w4_followed_rule`.
- **Claim:** "exits 2 naming one command, which is the next one run and exits 0".
- **True instead:** a named command that itself exits 2 naming a third is accepted. The rule on
  A (2, names B), B (2, names C), C (0, prints the thread), page new: `(True, '3 commands, the thread printed, the page built')`.
  `follow_command_file` never returns that chain (it stops after B), so no target is wrong today.
- **Smallest fix:** ask that the next entry's exit code is 0, with this chain as a case.

### CL-5 (MINOR) No case holds "the follower ends when the named command fails"
- **Place:** the last `if run(names[0])[0] != 0: return did` of `follow_command_file`; the case at `:11105`.
- **Claim:** docstring: "It ends at any other exit that is not 0."
- **True instead:** with those two lines replaced by a plain `run(names[0])`, every case of `_w4_row_cases` and
  `_w4_words_cases` stayed green (`13 follower goes on after named command fails | red: []`). The rule still refuses the
  failed command, so the effect is only that later lines run.
- **Smallest fix:** a case where the named command exits 1 and one more line follows; the line is not run.

## Held

- **A.** The thirteen rows equal the spec's table in exit code, words and both page columns, read row by row. The case goes
  red for a changed exit code and a dropped row. Its gaps: CL-2.
- **B.** `--only` the eleven required rows: 11 MET, 60 s. In the clone, dropping the judgement of the first build, of the
  traceback, or of "the input was changed" each turned the one-field-at-a-time case red.
- **C.** Dropping the control for the words turned that same case red.
- **D.** Two blocks, none, a held character, a repeat and an unnamed exit end the run, and nothing uses a shell. Allowing a
  repeat turned its case red. Except CL-3, CL-4, CL-5.
- **E.** Scripts and `#N` rows are caught; the port is not always (CL-1). "backlog 363" without `#` passes, as the plan's
  pattern says. Task 12 is possible: a page with the spec's own first cells, the `.gitkeep` sentence, a two-line `--add`
  example and a 200-character thread line read MET. Two notes for its author: the ledger example must use a backlog row that is
  not already in the threads file (mine first used #1 and read "the entry search-box is not shown as declared in the
  ledger"), and R10 to R12 need the words "goal heading", "not a thread" and "ledger line".
- **F.** All eight are NOT MET for the reason printed, and each reason is its later task's work (R1 only the template's path;
  R7 and main-page `couldn't find remote ref refs/heads/master`; the report `NOT CHECKED`; the command file's port, rows,
  script and `;`; the page absent). In the clone with Tasks 10 and 12 imitated, `w4-command-shipped`, `w4-command-text`,
  `w4-command-followed` and `w4-conventions` all read MET. With the report's world on `master`, today's product adds both
  threads with exit 0 and says "on NO tracked goal" for the second alone, so that rule can be met.
- **G.** Worlds are built in the run's own temporary folder with their own home and page root, by reading and by the runs above;
  the worktree's `git status` showed nothing of mine after them.
- **H.** The step's list is the nineteen of `WAVE4_REQUIRED`. 1.25 × 360 + 240 = 690 s gives 12 min. `verify-2`: 17 min 48 s
  plus at most about 6 min stays under its 30 min cap and the plan's 25 min line, with little room under the latter.
- **I.** The self-test passed once in the worktree, 484 of 484 in 1 min 56 s, at load about 24. No case was seen to pass for
  another reason beyond CL-2.
- **J.** All five new mutations were applied in the clone: each turned red the case its `expect` names. `check-plan-code.py
  --anchors .`: 126 manifests, 11406 entries, counts equal the pins. `check-sweep-growth.py`: "OK — covered by the allowance."
- **K.** `subset_files`, `_ships` and `w4_absent` are plain extractions by reading, and the earlier waves' cases pass.
- **L.** Except CL-1, CL-2, CL-4, the comments, docstrings and messages read match the code.
- **M.** **Not a loosening.** `.github/workflows/ci.yml`, step W4-2: eleven targets are added to `--require`, none is removed;
  the cap goes from 9 to 12 minutes for the added work. The changed cases ask more than before.

## Not checked

- **A, B, C, D, E, F, L, M:** nothing named by the brief was left out, beyond the bounds stated above.
- **F:** `w4-missing-input-R1`, `R7`, `w4-main-page` and `w4-main-state-report` were not seen MET; their products do not exist
  yet, and only the report's was imitated in part.
- **G:** two runs at the same time were not tried. A run killed half-way was not tried.
- **H:** no CI run was read for the time of the step or of `verify-2`; the figures are the brief's and the step's comment's.
- **I:** not run under another clock, time zone, load or case order, nor without a network.
- **J:** the full mutation sweep (not allowed here). `check-selftest-counts.py` was stopped by me after 15 minutes without a
  result, and `check-fixture-variation.py` was therefore not run: treat both as NOT RUN.
- **K:** waves 1 to 3 were not run with `--run`; only their cases were.

VERDICT: NOT CONVERGED
