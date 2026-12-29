Reviewed head: a47a0320193d3acfbdbb13342d35103b9f822aaa

Explain wave 3 checkers, Task 6, review round 1, Claude half. Subject: `git diff d162ae0bd..a47a03201`.

## Findings

### CL-1 — MINOR — a suite that overwrites the reader's page passes the acceptance
- **Where:** `scripts/check-explain-waves.py`, `accept_wave3` (steps 7 to 9) with `suite_seen`.
- **Claim:** the four steps make the targets' own checks in the one world a new reader would have. The rule's words are
  "no file more or less than before".
- **What is true:** `suite_seen` compares file NAMES. In a target's fresh world the page root has no page, so a suite that
  writes `docs/explainers/features.html` adds a name and is NOT MET. In the acceptance's world the page's steps have
  already left `features.html`, `backlog-table.html`, `goal-tree.html`, `questions.md` and `.claude/regen-pages.lock`, so
  the same suite replaces the reader's page and the step is MET.
- **Evidence:** `suite_seen` and `w3_suite_world_rule` over a stand-in world, with a runner that writes that file and then
  prints what the lists hold. Page absent: `(False, 'check-anchors.py: a file more: tree/docs/explainers/features.html')`.
  Page present: `(True, 'check-anchors.py: 39 ran, 1 NOT RUN, as written')`, and the page's text was replaced.
- **Bound:** no shipped suite adds a file today: all three suite targets are MET in fresh worlds (run here), and CI's W3-2
  step would name one that did. The acceptance is weaker than the target here, not wrong about today's code.
- **Fix:** have `suite_seen` carry each file's digest beside its name (leaving out the audit log as now) and the rule name
  "a file changed"; or state the bound in `accept_wave3`'s docstring.

### CL-2 — MINOR — the case on the steps' output holds the three suites' sizes a second time
- **Where:** `scripts/check-explain-waves.py`, `_w3_accept_cases`, the case "the acceptance's four steps after the page's
  are the checker with no goal tree and the three suites ...".
- **Claim:** each step reads its own command's output.
- **What is true:** that holds, but the wanted value also writes out `39 ran, 1 NOT RUN`, `150 ran, 6 NOT RUN` and
  `128 ran, 4 NOT RUN`. The stand-in's output is made from `W3_SUITE_LISTS`, so these numbers check no suite; they repeat
  the lists' lengths. A correct later change that adds a case to one of the suites and updates its list turns this case
  red.
- **Evidence:** in a copy, with one more name in `check-anchors.py`'s `must_run` and `written` at 41, this case alone of
  the acceptance's 16 is red, reading `40 ran, 1 NOT RUN, as written`.
- **Fix:** work the numbers out from `W3_SUITE_LISTS` in the wanted value. The different texts still show that each step
  reads its own command.

## Held

- **A.** One real `--wave 3 --acceptance` run in an empty folder: rc 0, nine steps MET, 33 s. By the code, a non-zero
  or unexpected exit is NOT MET (rc 1); a child that hangs (240 s), dies by a signal, prints nothing or cannot be started
  is a `NotRun` or an `OSError`, which `attempt` turns into CANNOT RUN (rc 2). The loop breaks at the first word that is
  not MET. No case shows a CANNOT RUN at one of the four new steps: a mutant that accepts it only there stayed green. That
  mutant adds a special case; the shipped loop is one for all nine steps, and the "no driver" case holds it at step 3.
- **B.** The four steps call `checker_seen`, `suite_seen` and the targets' rules with the acceptance's `world`, `tree`
  and `run`; no rule is copied. `wanted=1` leaves out C1 (b), one more node counted. The plan says so: "one for the
  acceptance run, C1 (a)".
- **C.** Apart from CL-1, I found no leftover that changes an answer: the same four targets are MET in fresh worlds, and
  the three suites give the same numbers there. `hookdir` in `StandinIso` is a path only: no folder is made, and no older
  case reads it.
- **D.** All four cases go red when what they name is removed. Also tried, not in the manifest: the checker on the real
  runner, the suites on the real runner, the last suite in a new world; each is red by the A7 or A9 case. A8 lists the
  nine targets and four cut entries by hand, and goes red for a real removal from either constant. A9's replacement of
  `wave3_world` cannot reach another run on the shipped code, because no acceptance path calls that function. The
  acceptance cases ran 21 times unmutated, 18 of them three at a time: no red.
- **E.** Nothing under `scripts/` or `.github/` names `W3_NOT_YET_REQUIRED`; only the plan and past reviews do. The
  ratchet still prints "add it to --require" for a target that is MET and not required. The count case is red when a
  target is not required.
- **F.** All nine new entries, and the ten older ones that change `accept_wave3` or expect one of its cases, turn the
  expected case red, exactly once. Every `old` text in the manifest is present once and every mutant compiles. "The
  acceptance does not judge the checker" was also run through the whole suite: attributed. The first 338 entries are
  unchanged.
- **G.** The three link cases still want rc 1, NOT MET, not accepted, and the same five page steps; before, those were
  the whole of `names`. The held words are read from the line after the last step, as before. `_standin_told` has the
  body of the old `told`.
- **H.** A wrong `W3_SUITE_LISTS` or `tree_nodes` cannot show through this stand-in, which reads them too. The real suites
  and checker in real worlds show it: the targets `w3-no-goal-tree` and the three `...-suite-world`, required in CI by
  W3-2.
- **I.** `check-selftest-counts.py --only check-explain-waves.py` (408), the pin (347 entries), `check-plan-code.py
  --anchors .`, `check-fixture-variation.py`, `check-sweep-growth.py` (2,214.5 s against 2,215 s allowed) and
  `check-docs.py` pass. The `ci.yml` comment is right.
- **J.** Not settled by the plan, and sound: `_standin_told` at module level, since two groups of cases use it;
  `hookdir` in `StandinIso`, which `suite_seen` needs; three mutations of the constants beyond one per new step. The
  sizes written out in the A6 case are CL-2.

## Not checked

- Eight of the nine new entries through the whole suite: they ran only against the group of cases holding the expected
  one.
- The mutation sweep itself, and any run on Linux.
- A suite or checker that really hangs, or dies by a signal, at a new step: read in the code, not run.
- Two acceptance runs taking the same free port. The cases now start 20 runs in one pool, up from 15; no red was seen in
  the runs above, but that does not rule it out.
- The suite ran in a copy without `node_modules` (this worktree has none); it was still 408/408.

VERDICT: CONVERGED
