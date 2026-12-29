Reviewed head: 6064cf0874f97174a077c5e45c6371486952c98c

Round 1 of the join, the Claude half. Only the join was reviewed, not the three branches again.

## Findings

**CL-1 — MINOR — `.claude/hooks/block-implementation-before-plan-gate.sh`, the last `cannot_tell` (the `*)` case).**
The advice says that `python3 -c 'import json'` in the same folder "shows whether it does" (run again). That is true for a
python3 that is missing, that fails, or that finds a broken `json.py` in the folder. It is not true for the third cause the
message names, "gave an unknown answer".
Evidence, `/bin/bash` 3.2.57, a copy of the hook in a scratch folder with the marker there: a `python3` that prints one
line of its own and then runs the real one gives rc 2 and this message. The advised command then exits 0 and only prints
that extra line. A reader who looks at the exit code concludes that python3 is fine and sends the call again, which is
refused again. The gate itself is right: it refuses.
Fix: `(python3 -c 'import json' in this folder must exit 0 and print nothing)`. No mutation manifest and no case of
`scripts/check-plan-gate-marker.py` holds the present text (searched), so nothing else moves.

**CL-2 — MINOR — `docs/backlog.md`, row 1092, the "done — PR #818" sentence.**
It says that the goals page, the goal tree, the backlog page and the features page "all read their options with" `home_path`.
`scripts/goal-tree.py:6586` still declares `--record-agenda` with `type=pathlib.Path`, so `--record-agenda=~/a.txt` keeps
its tilde. Read in the code, not run. It is an input option, outside the fault the row describes, and a missing file there
is reported as CANNOT RUN; only the sentence is too wide.
Fix: "all read the options that name an output file with it".

## Held

A. The merges.
- `origin/master` is `979b6418f`, with the same tree as `58d7a9a35`. By script, the lines added and removed from
  `origin/master` to the last merge `02ecfb7bd` equal the sum of the three branches' own changes since `fc265cafb`, for
  every file, the four hand-resolved ones included. Nothing lost, doubled or reverted.
- `decision-log.jsonl` (761 lines) and `sweep-growth.jsonl` (462) parse line by line, with no repeated line.

B. The branches together.
- `check-plan-code.py --anchors`: pass, 126 manifests, 11205 entries, counts equal to the pins.
- All 1710 mutations of the four manifests (572, 354, 290, 494) edit the same enclosing function at the head as on their
  branch, and as on master where master has them. The new ones sit in the functions their names claim.
- Master's change to `check-plan-code.py` since the branches' base (row 1090) does not overlap `pin_drift` or `--anchors`.
- `home_path` serves every `--out` and `--fragment-only` of the four generators; no `_home_path` copy is left; each of the
  six options has its mutation.

C. The join's own commit.
- `_at_home`: everything else is restored before the `os.chdir` that can fail. `gen-goals-page.py --self-test`: 118/118.
- 1.25 x 168 + 240 = 450 s, so 8 min. No workflow, script or hook states 15 for W3-2. The plan's lines agree: it "starts at
  15 minutes" and the cap is then set from the run. A working step would have to be 2.86 times slower than the measured
  one to be cut. The basis is one CI run.
- `sweep-growth.jsonl`: 6 x (61 - 30) = 186 s. `check-sweep-growth.py --base origin/master`: 1270.6 s against 1271 s.
  `sweep-costs.py --fit`: fits, 3% to spare on the schedule and 1% on other events.

D. The backlog. The sentences of 1041, 1049, 1088, 1099 and 1103 agree with the code; 1092 does too, except for CL-2.
Rows 1104 to 1107 each have a "Fails if" that can be observed. The case name in 1104 exists; `REPO_ROOT` and the
per-checkout launch in 1105 are as described; 1107's 61 s and 1% are what the cost table and `--fit` give.

E. The hook. Run on 17 inputs under bash 3.2: no marker; review agent; build agent; not JSON; empty; a list; `tool_input`
null, a list and absent (Agent and another tool); python3 missing, failing and noisy; a `json.py` in the folder; bad UTF-8;
a lone surrogate; very deep nesting; a list as the skill name. Each refusal was exit 2 with the message of its own cause,
and no refusal of the two `cannot_tell` kinds repeated the input. The one doubt is CL-1.
Note: the wording edit is in `66c56b261`; `fd08e51aa` itself holds only review documents.

F. The page.
- No email, token, home path or account name in either file. Every line of the fragment is in the page.
- The two quoted lines of `compaction-state.py`, the phrase of `run-hook.sh`, the snapshot chained to the PreCompact hook,
  the `no-headroom` log word and the states of rows 361, 362, 366, 391, 396, 440, 457 and 460 all hold.
- Its table says "none found" for the row of its first recommendation. That was so at its stated time, 11:10; row 1106 was
  filed later and names the page. The page dates itself, so this is not a finding.

`check-docs.py`, `check-review-rounds.py`, `check-anchors.py` and `check-page-types.py --base origin/master`: pass.

## Not checked

- The hook under a Linux bash: none is on this Mac. By reading, it uses nothing that differs between 3.2 and 5.
- The page's numbers from the session transcript and from `.claude/compaction-boundary.log` in the main checkout (32
  compactions, 75 log rows, token counts), and its statements about Claude Code's own documentation (no network).
- Whether the 168 s of W3-2 is typical: the CI run was not opened (no network).
- The self-tests other than `gen-goals-page.py`, and the mutation sweep. `check-test-counts.py` could NOT RUN: there is no
  jest result file in the worktree.
- The order of lines in the merged files; only which lines are there, and how often.

VERDICT: CONVERGED
