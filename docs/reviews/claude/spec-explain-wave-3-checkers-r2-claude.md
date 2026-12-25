Reviewed head: 9a8268b3587e106dfef9e4276fa872c0a1e523b4

# Explain plugin wave 3, checkers spec: round 2, Claude half

Subject: `docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-checkers-design.md` ("the spec"). The companion is
`docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md` ("the page spec").

**The suite (the commands of §3): 36 rows, 36 ran, 36 reproduced, 0 could not run.** Each ran at this commit with a
scratch `HOME`; every pasted line was compared in order, and the line count too unless the row holds `[…]`. Control:
with one pasted value changed in F19 and in F44, the same comparison reported both as different.

2 MAJOR, 5 MINOR. No BLOCKER. No false sentence about present behaviour was found outside §3.

## Findings

### CL-1 (MAJOR) — C4 (c) passes while the case it exists for, both files gone, is unguarded

- **Place:** the spec, C4 (c); risk 1 of §4; the unnumbered last row of C2's table. Kind: (c).
- **Input:** cut L built as option A says, and the CI step of C4 (c) being today's own step, `python3
  scripts/check-features.py` (`.github/workflows/ci.yml:659`).
- **What happens:** C4 (c) asks for exit 0 with both files there, and a non-zero exit naming the file "with either
  removed". `check-features.py` alone does all of that, because situations 8 and 9 stay refusals. So C4 (c) is met with
  no new step, and deleting both files here passes CI in silence. That is the harm risk 1 names, and the table's last
  row promises "the CI step of C4 (c) fails" for it. No lettered observation removes both files.
- **What should happen:** C4 (c) also observes both files removed at once: non-zero, naming them.
- **Evidence run:** a scratch copy of `check-features.py` with option A prototyped, in a scratch world:

  | Goal-tree files | Exit | Output |
  |---|---|---|
  | both there | 0 | `feature map: 4 nodes …` |
  | threads file removed | 2 | names `docs/goal-threads.md` |
  | answers file removed | 2 | names `docs/goal-tree-answers.json` |
  | **both removed** | **0** | `feature map: 4 nodes …; no goal tree` |

- **Caused by the fold:** yes. Round 1's ruling took the both-deleted situation out of C2 because "C4 (c) covers it",
  and the fold's new wording of C4 (c) tests only one removal at a time.

### CL-2 (MAJOR) — each cut turns CI red unless the wave-3 step's list changes, and no cut or part names that

- **Place:** the spec, the Files column of cuts L and N, and the parts table of §2; the page spec, P1 (e). Kind: (c).
- **Input:** the page spec is built, so CI runs `--wave 3 --run --require` "naming every case of P1 to P8". The first
  slice here adds C1 to C4 as cases. Then cut L makes C1 and C2 met.
- **What happens:** the instrument is a two-way ratchet: a case that is met and not in the list is exit 1 (`run` in
  `scripts/check-explain-waves.py`, "add it to --require"). So the pull request of cut L fails that step, and cut N's
  fails for C3. The change needed is the step in `ci.yml`, and, if wave 3 is pinned as wave 2 is, the constant in the
  instrument that repeats the command (`W5`) and the case that lists the wave's targets. Wave 2 changed `W5` in Tasks 7,
  9 to 13 and 15, as its own comments say.
- **Not named:** L's "one CI step" is the step of C4 (c), a different one. N names no CI step. The part "Set" names no
  file at all, though it edits the instrument. The page spec stops at P8. Nothing in either document says that C1 to C4
  are ever required in CI.
- **What should happen:** L and N name the wave-3 step's list (and the instrument, where it pins that list), or C4 says
  that CI requires C1 to C4.
- **Evidence run:** the instrument's `run` with two stand-in cases, `p1` required and `c1` not:

  | `c1` | Exit | Line printed |
  |---|---|---|
  | not met yet | 0 | `NOT MET: c1 — checkers` |
  | met, list unchanged | **1** | `MET: c1 — checkers — add it to --require` |

- **Caused by the fold:** in part. The page spec's P1 (e) is new in the fold and draws the line at P8. The omission from
  L and N is older.

### CL-3 (MINOR) — cut L names the pin file but not the growth line that goes with it

- **Place:** the spec, cut L, Files. Kind: (c).
- **Input:** cut L adds one entry to `scripts/mutations/check-features.json`, for example for its new branch.
- **What happens:** `check-sweep-growth.py`, a CI step on pull requests, refuses the branch until a line is added to
  `scripts/sweep-growth.jsonl`. L names the pin file, which moves only if the number of entries moves, and not the
  growth file. N names it, and the page spec says it is needed for its own cuts.
- **Why MINOR:** L could re-bind entries and add none, and then neither file changes. The refusal also prints the line
  to add.
- **What should happen:** L names the growth file, or says that its entry count does not change.
- **Evidence run:** `run_check` on a scratch repository holding this list, less one entry at the base: exit 1,
  `REFUSED — this branch raises the sweep's predicted cost by 5.1 s`, contributor `scripts/check-features.py`.
- **Caused by the fold:** yes. The fold wrote both Files cells out.

### CL-4 (MINOR) — C3 needs each suite to name the cases that ran; two of the three do not in a form the instrument reads

- **Place:** the spec, C3 (b) and (d), and cut N's description. Kind: (c).
- **Input:** a passing case in `check-features.py --self-test`.
- **What happens:** nothing is printed for it: the whole output of its passing run is the line `132/132 self-test cases
  passed`. `check-anchors.py` prints `  ✓ <name>`. The instrument's rule reads names only from lines
  `  ok     <name>`, which `gen-features-page.py` alone prints. "Every must-run name ran" therefore needs a new line per
  case in one suite and a new form in another. No row of §3 shows this and cut N does not say it.
- **Why MINOR:** both files are already in cut N, and the plan can settle it. It is work that the 4.0 h does not mention.
- **What should happen:** cut N says that each suite prints each case that ran by name.
- **Evidence run:** the three suites here, by lines printed for a passing case: 80 `ok` lines of 80 cases, 0 of 132, 38
  `✓` lines of 38. The names are distinct in all three, so a list of exact names can work.
- **Caused by the fold:** yes. The must-run names are the fold's answer to round 1's CL-2.

### CL-5 (MINOR) — C3's "Before" cites rows that do not show (a) or (d) red

- **Place:** the spec, C3, "Before: (a) to (d) red for all three, exit 1 [F31] [F32] [F33]". Kind: (a), an uncited
  claim, not a false one.
- **What happens:** those rows show exit 1 and the failing lines, which covers (b) and (c). Their commands keep only
  lines matching `FAIL|passed$`, so they cannot show whether a suite printed a `NOT RUN` line, which is (a). (d) is
  about two lists that do not exist yet, so no run can show it. By the spec's own rule, a part no row ran says NOT RUN.
- **What should happen:** a row that counts the `NOT RUN` lines, and NOT RUN for (d).
- **Evidence run:** in a new world the three suites print 0, 0 and 0 `NOT RUN: ` lines, so (a) is red for any suite
  whose list is not empty.
- **Caused by the fold:** yes, for (d), which it added under the old citation.

### CL-6 (MINOR) — C4 is a case of the instrument, and C4 (d) is a run of the instrument that includes C4

- **Place:** the spec, §1 ("Each is a named case of the wave instrument"), C4 (d), and §2 ("the page's run with four
  more cases"). Kind: (c).
- **What happens:** the acceptance run holds the page's eight items and C1 to C4. C4 is met only if (d) holds, and (d)
  is that the acceptance run passes. Read as written, the case waits for its own result. (d) also needs the record file,
  which is written after the run. C3 (f) has the same shape and says so ("the instrument runs no mutation"); C4 (d) has
  no such sentence.
- **Why MINOR:** the plan can make (d) a person's observation without a new decision.
- **What should happen:** (d) says that the instrument does not observe it.
- **Evidence:** by reading; there is no wave 3 to run.
- **Caused by the fold:** no.

### CL-7 (MINOR) — "at the merge base" does not name a commit that works on the merged tree or for the second run

- **Place:** the spec, C4 (a) and C4 (d); the page spec, P7 (a) and (d). Kind: (c), at the boundary.
- **Input:** the second acceptance run, on the merged tree, after the page's cuts are on `master`.
- **What happens:** on the merged tree the merge base with `master` is the same commit. Then C4 (a), "none with fewer
  cases than at the merge base", compares a suite with itself and cannot fail. The page spec's P7 (d) wants each list to
  hold more entries than at the merge base for each page cut; compared with itself, or with any base after the page's
  merge, it is red. C4 (d) requires P7 to pass.
- **Why MINOR:** the instrument can hold two written commits, one for each build, and the plan can choose them.
- **What should happen:** C4 says which commit it means for its own (a), and that P7 keeps the page build's.
- **Evidence:** by reading both documents.
- **Caused by the fold:** the clash with P7 (d) is, since the fold added P7 (d). The wording of C4 (a) is older.

## Held

- **Facts.** 36 of 36 rows. The sentence in §3 that `git diff --stat ab5a8ba71 30f7f8801 -- scripts .claude .github
  docs/marketplace` prints nothing is true, and nothing under those paths changed up to the reviewed head.
- **Round 1's findings**, each looked for in the text:

  | Finding | Answered by | Result |
  |---|---|---|
  | CL-1, CL-5, CX-2 | C2's numbered table, with today's exit and the words required | held |
  | CX-1 | the both-deleted row, moved to C4 (c) | **not held: CL-1 above** |
  | CL-2 | C3 (b) and (d): exact lists, must-run names, a cap | held; the cost of printing names is CL-4 above |
  | CL-3, CX-4 | F7 pastes exit codes only | held |
  | CL-4, CX-3 | situations 7, 19 and 20, with F78 | held |
  | CL-6 | staging: cut L waits | held |
  | CL-7 | C3 (f), CI's observation | held |
  | CL-8 | the pin file, in both cuts | held; its companion file is CL-3 above |
  | CL-9 | C3 (e), with F80 | held |

- **C2.** Every "Today" cell agrees with the row it cites. Situations 1 to 6 are the red ones. In the prototype the four
  situations tried (1, 8, 9, 10) gave column A's exit code.
- **Q2 option A loosens only the neither-file case.** `main` in `check-features.py` is the one reader of either file in
  that script. Its exit code is used by `ci.yml:659` and by one wave-2 case of the instrument, both over this
  repository's tree, where both files are present. No hook runs it. The other scripts that load it call its functions,
  not `main`.
- **Owner questions.** Q1's and Q5b's "Today" cells agree with their rows. I found no missing situation or plainly
  better option that would change a recommendation.
- **Hours.** 1.0 + 5.5 + 1.0 = 7.5; 1.5 + 4.0 = 5.5; 13.0 + 7.5 = 20.5; 18.5 + 2.0 = 20.5. Q1 B 10.5, Q2 B 7.0, Q2 C 5.5
  and Q5b B 3.0 follow. The page spec states the same totals.
- **Build order.** Page spec first, then red cases, L, N and the run. No cycle between the two documents.
- **C3 (f), "no fewer entries than today".** The page spec raises one of the lists first, but §2 has the rows run again
  after that merge and corrected here, so "today" moves with F44.

## Not checked

- Whether at most one case in ten of each suite reads a real file. The spec carries this to the plan and says what
  happens if it is false. In the world `check-features`' suite ends early, so the number cannot be read from a run.
- C2's situations 2 to 7 and 11 to 26 against the option A prototype. Their "Today" cells were run.
- The mutation sweep and `check-explain-waves.py --wave N --run`: the brief excludes both.
- The refusals about names inside a readable threads file (a repeated `also`, a second `PRIORITY` line and others) are
  in no C2 situation. The checker's own suite has cases for that function; I did not match every refusal to a case.
- The page spec's own facts rows, except those both documents share.

VERDICT: NOT CONVERGED
