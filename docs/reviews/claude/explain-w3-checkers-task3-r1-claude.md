Reviewed head: 04d95f654cde033e926ee40b6dcd34c22f8b84a6

Subject: `git diff d5527a7af..04d95f654`, Task 3 of the wave 3 checkers plan (cut N, `scripts/check-anchors.py`). Round 1, the Claude half.

## Findings

### CL-1 (MINOR): a new or renamed case in check-anchors.py turns CI red with a message that does not say which list to edit

- **Where:** `scripts/check-explain-waves.py`, `w3_suite_here_rule` and `w3_suite_world_rule`, now live over `W3_SUITE_LISTS["scripts/check-anchors.py"]`.
- **Claim refuted (H):** ordinary work turns nothing red without a message that says what to change.
- **What is true:** I gave the rules the suite's real output with one case added:
  - here: `check-anchors.py: printed and on neither list: a new case; 41 cases printed, 40 written`
  - world: `check-anchors.py: 40 ran and 1 NOT RUN, 40 written`

  The message names the case. It does not name `W3_SUITE_LISTS` or `scripts/check-explain-waves.py`, and `scripts/check-anchors.py` holds no pointer to them. The author edited only `check-anchors.py`. The world message does not name the case either.
- **Why MINOR:** the case is named by the `here` target, and a search for the target id finds the rule and the list. The rule text is Task 1's; this change is the first to make it required over a real list.
- **Fix:** when a rule's trouble is a name or a number, end the message with `(the lists: W3_SUITE_LISTS in scripts/check-explain-waves.py)`. One place serves Tasks 4 and 5 too.

No Blocker and no Major found.

## Held

- **A.** Here: exit 0, 40 `  ok     ` lines, no `NOT RUN: ` line, last line `40/40 self-test cases passed`. In a scratch project with the three scripts alone: exit 4, one `NOT RUN: ` line with the whole name, `1 cases NOT RUN`, 39 `  ok     ` lines, `39/39`. With a case made to fail in that project: exit 1, `38/39`, the NOT RUN line still there. With the marker and no data file: exit 1, `39/40`, a `[FAIL]` line for the shipped case.
- **B.** An audit hook on file opens and directory listings: here the suite reads, below the repository root, its own scripts and `docs/backlog-page.json`, nothing else. In the scratch project it reads only its own scripts. A project with a broken `docs/backlog-page.json` and a junk `docs/features.md` gives the same exit 4 and 39 passes. `read_data` returns only its two keys, so an edit of the data file's content does not move the case.
- **C.** Right when started from another folder, through a link to the repository, and through a link to the scratch project; the scratch copies had no git. A link to the script FILE alone, from another folder, ends in `FileNotFoundError` for `check-features.py`. `_load` uses an unresolved `__file__` and is unchanged from 57fb8e7e3, so this is not a finding against this change; it is a crash, not a wrong answer.
- **D.** The `[FAIL]` format string is the same text as before, moved into `_report_case`. `check-plan-code.py` reads lines opening with `[FAIL] `; `check-selftest-counts.py` reads the total and exit code 4. I found no reader of the old `  ✓ ` line of this suite. `check-selftest-counts.py` agreed on 108 suites, this one and the instrument included.
- **E.** With `fixture_git.report_not_run()` replaced by 0, the suite in a new project exits 0 with a case NOT RUN, and no case of the suite sees it here or there. The builder's statement is right. The target sees it twice: `exit 0, not 4`, and `no <k> cases NOT RUN line, for 1 named` (each checked on its own). That is enough, because `w3-anchors-suite-world` is in `WAVE3_REQUIRED` and in ci.yml's command. No case can see it from inside without a second process, and neither new case claims to.
- **F.** All 21 entries, run one by one in a staged copy: each ends exit 1 and its `expect` is read exactly once by the harness's own cut. The first new case splits its captured lines at `: got `, so its own red line holds that text once. The second one's values are names and booleans. The four new entries do what their names say.
- **G.** 40 written, 1 NOT RUN, 39 distinct must-run names; as a set they equal what the suite prints. Both targets MET by a real run. The rules refuse exit 0, a missing reason, a name cut to `G3`, a missing count line, a new case and a renamed case. Required and not-yet-required targets together are all 27; `pin_red` finds ci.yml's command equal to `W3_2`.
- **H.** An edit of `docs/backlog-page.json` turns nothing red here. A new case: see CL-1.
- **I.** Docstring 40, `expected_mutations.py` 21 and the manifest's 21 agree. The instrument's suite: 404/404, as its docstring says. Growth 1,666.2 s against an allowance of 1,667 s. `check-fixture-variation.py`, `check-ratchet-contract.py` and `check-plan-code.py --anchors .` pass. The plain run prints the same line, exit 0, as the 57fb8e7e3 script over the same docs.
- **J.** Choices the plan did not settle, each judged sound:
  - The reporter, the end of the suite and the shipped case are module functions that take their tally or recorder. This is what the plan's rule on reporter cases asks for.
  - The first new case also holds the exit codes 1, 4 and 0, beyond N-A1's printed lines.
  - The second also covers a new project that holds a data file of its own, which N-A2 does not list.
  - The case name is a literal in the test and a constant in the code, so a change of one is seen.
  - Four mutations where the plan asks for at least one.
  - The new functions stand before `self_test`, so behaviour 9's text search now covers them: stricter, not looser.
- Neighbouring targets MET by a real run: `w3-mutations-grew`, `w3-checkers-here`, `w3-closure`, `w3-closure-generator`, `w3-suites-fresh`, `w3-goal-tree-step`.

## Not checked

- CI's own mutation sweep and the duration of the wave 3 step on CI; the cap of 8 minutes is named out of scope.
- The other 15 required wave 3 targets were not run; the diff does not touch what they read, except the list they stand in.
- `check-selftest-counts.py` could not run four suites that need `node_modules`, which this worktree lacks. None of them is changed here.
- Python versions other than the one on this machine (3.14).

VERDICT: CONVERGED
