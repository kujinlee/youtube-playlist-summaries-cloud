Reviewed head: ee81b899e0140b1e7b83c993b8f4024a99454350
## Findings

### CL1-1 — BLOCKER — docs/goal-threads.md:275-284 and :286 (claims F and B)
**Claim:** each line ee81b899e adds hangs under its goal and is read by the goal tree without a fault; the clone targets pass.

**True instead:** the goal tree refuses the whole file. Eleven of the fifteen added lines open with `follows` or `part of`,
which are not relations (`fix`, `blocker`, `bookkeeping`, `side`). `parse_threads` raises `Malformed`, so once this is on
master no snapshot is logged and the goal tree page is not rebuilt. Neither parent has the lines.

Evidence, all at this head:

1. `parse_threads(<docs/goal-threads.md>, read_tree(<worktree>))` from the worktree's `scripts/goal-tree.py`:

       line 275: relation 'follows' is not one of fix, blocker, bookkeeping, side
       line 276: a thread must be `- <relation> · <refs> · <what>`: '- part of · backlog #1115 · Task 4: ...'
       (the same as line 276 for 277, 278, 279, 280, 281, 282, 283, 284 and 286)

2. `check-explain-waves.py --wave 4 --run --only w4-clone-runner,w4-mutations-grew`, exit 1. The target is in CI's `--require`:

       NOT MET: w4-clone-runner — the command it names: rc 1 — goal-tree NOT rebuilt (exit 1) from origin/master
       ee81b899e014; the page: no page; the page lacks 45 of 45 goals

3. `goal-tree.py --self-test` in a copy of the tracked files: 1211/1212. The red case is
   `also: a line without it parses as before`. So the self-test step and `w4-suites-here` go red in CI too.

`check-features.py --goal-tree` exits 0 over the same file, so that step does not show the fault.

**Smallest fix:** delete the eleven lines. Line 271 already hangs backlog #1115 under this goal.
Changing only the relation to `side` is NOT enough. I tried it: a thread's key is its relation and refs, and it must be
unique in a goal, so all eleven become ``thread `side · backlog #1115` is declared twice``, and both clone targets stay
NOT MET. If a line per task is wanted, each needs refs of its own, such as its pull request.

Tested in a scratch clone with the eleven lines deleted: the file is read, `w4-clone-runner` and `w4-clone-command` are both
MET with 45 goals, and `goal-tree.py --self-test` prints 1212/1212.

The entries of `.claude/inflight.jsonl` for Tasks 3 to 9, 11 and 12 carry the same `follows` / `part of` threads. That file
is outside this tree, but the lines were probably copied from there, and the next join would copy them again.

### CL1-2 — MINOR — docs/goal-threads.md:285-289 (claim F)
**Claim:** the small defects of the second parent have their threads.

**True instead:** backlog #1136, closed by this tree, is in no line: `grep -n 1136 docs/goal-threads.md` prints nothing.
Backlogs #1124 and #1076 are only in the free text of the #1123 line, which is never read for refs, so they are not tied to
the thread. No gate asks for this.

**Smallest fix:** put them in the refs: `side · backlog #1123, backlog #1124, backlog #1076, backlog #1136 · ...`.

## Held

- **A.** Held. Merged = ours + theirs - base, compared as line multisets for each file both sides edited; a file only one side
  edited is identical to that side. The differences are count lines, pins and the one re-bound mutation. Entries (base / the
  two sides / merge): gen-features-page 144/145/147/148, goal-tree 1212/1213/1214/1215, regen-pages 96/97/98/99; none lost.
  Both sides' growth and decision-log rows are there. The eleven backlogs of the second parent read `done`, #1115 `open`.
  The lines `git show --cc 7b527b912` marks as in neither parent are the 138 twice, three pins, the separators in JSON, and
  the re-bound edit: all right.
- **B.** Held, except for CL1-1. No target quotes the old push text. The `not linked` readers are the wave 3 line rule and
  fixtures. MET at this head: w4-closure, -plain-builds, -print-out, -page-nodes-threads, -served, -backlog-page-unchanged,
  -missing-input-R1 to -R10, -mutations-grew, w3-links-present-only and w3-own-words. MET in the scratch clone, whose only
  difference was docs/goal-threads.md: w4-here-refuses, -features-links, -command-text, -command-followed,
  -main-state-report, -page-words and -no-sweep-lines.
- **C.** Held. Applied by hand in a scratch copy, the anchor is found once. The suite prints 175/176, and the only red case is
  the one the entry names ("a rebuilt page's line about links it left out is repeated, ..."). The #1136 entry beside it
  also reds only its own case. No manifest has two entries with the same edits or the same name.
  `check-plan-code.py --anchors` passes: 126 manifests, 11594 entries.
- **D.** Held. Printed now: gen-features-page 138 (docstring and W3_SUITE_LISTS say 138), regen-pages 176, explainer-serve 577,
  goal-tree 1212 cases (one red, CL1-1), backlog_vocab 13, backlog_status 107, session-state 221, gen-backlog-page 356,
  brief-compose 354. All are at or above the base counts. check-explain-waves.py: 144 + 96 + 101 + 176 = 517, as its
  docstring says.
- **E.** Held on this Mac; not measured in CI. Wall seconds in a copy of the tracked files, load average about 6 to 86:
  1, 47, 23, 65, 59, 83, 161 (gen-backlog-page, at load 86), 12, 117 (goal-tree, at load 16; an earlier run, under more
  load, did not finish in 165 s) = 568 s. The comment in ci.yml has 448 + 100 = 548 s for the same nine. With 568 its
  formula gives 1.25 x 1003 + 240 = 1494 s, under the cap of 1500 s, by 6 s. Each of these runs is under its own 240 s limit.
- **F.** Refuted: CL1-1 and CL1-2. The four lines that can be read (285, 287, 288, 289) hang under `harness-ships-elsewhere`.
- **G.** Held: the join loosens nothing that both parents kept.
  - The re-bound edit in scripts/mutations/regen-pages.json: not a loosening. It still reds its case.
  - The three pins in scripts/mutations/expected_mutations.py: not a loosening. Each is one above the higher parent.
  - `"written": 138` in scripts/check-explain-waves.py: not a loosening. It equals what the suite prints.
  - The wave 4 step's cap (25 min) and `wave1_suite_rule`'s aside and tally: not made by the join. One parent brought them,
    and its rulings settled them.

## Not checked

- **A:** nothing left out that I know of.
- **B:** w4-missing-input-R11 to -R13, w4-command-shipped, -main-page, -page-waiting, -page-links, -qbox-first-page, -subset-holds
  and -conventions were not run, nor the other targets of wave 3, nor waves 1 and 2. w4-suites-here was not run as a target;
  its nine suites were run through its own rule instead.
- **C:** the other mutations were not run; `--mutate` was not allowed.
- **D:** `check-selftest-counts.py` over every suite was started and stopped unfinished, for load, so the docstring counts of
  suites not listed above are not checked.
- **E:** no whole run of the wave 4 step was timed, and nothing was timed in CI. The 360 s and 75 s parts are the comment's figures.
- **F:** whether #906 and #1134 belong under `dev-speed` or `guard-and-gate-harness` instead is the coordinator's to judge.
- **G:** gates that only one parent changed were not judged again.

VERDICT: NOT CONVERGED
