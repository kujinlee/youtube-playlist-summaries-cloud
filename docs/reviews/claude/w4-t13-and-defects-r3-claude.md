Reviewed head: f142bee3b03badf4673ad38f9ce5a34a4e455787

# Wave 4 Task 13 and the small defects as one tree: round 3, Claude half

Started 2026-12-31 10:45 PST, ended 11:30 PST. Trials ran on scratch copies with a scratch HOME; this file is the only change in the worktree.

## Findings

### CL3-1, MINOR: no case says that the suite's children start from the light copy

- Place: `scripts/compaction-state.py`, `_self_test_on_light`, the line `globals()["__file__"] = str(light / Path(real).name)`.
- Claim: "The suite, its children started from the light copy of this script (backlog #1134)."
- What is true: it holds today, but nothing would notice if it stopped. In a scratch copy of the tree I replaced that line by the bare expression `str(light / Path(real).name)`, so that the children start from the real file. The suite still passed, 243/243, rc 0, in 41 s (the clean copy: 243/243 in 26 s; other work was running on the Mac, so the two times are not a measured difference). It is 243 and not 245 because the mutation marker was set.
- Effect: speed only. The children then run the same code with the suite's body in it, so no verdict changes.
- Smallest fix: one case in `_self_test_body` that `Path(__file__).parent` is `light`, and a mutation that names it. It need not hold this change back.

## Held

- **A.** `check-fixture-git-isolation.py` exits 0: 132 self-test scripts inside `isolated()`, 0 exempt. By meaning: with GIT_DIR, GIT_WORK_TREE, GIT_CONFIG_GLOBAL (hooks path, fsmonitor, user), GIT_CONFIG_COUNT/KEY/VALUE and a HOME with a `.gitconfig` planted, a logging `git` first in PATH saw 472 calls under Python 3.14.4 and 469 under 3.12. None carried a planted value, no planted hook ran, and the victim repository stayed byte-identical.
- **B.** 245/245, rc 0, under 3.14.4 and `/usr/local/bin/python3.12`; TMPDIR empty after both. In one process (3.14): `_light_scripts` raising after its folder is made, raising inside `py_compile`, a KeyboardInterrupt in it, a SIGINT 6 s into the body, and planted failing cases (242/245, rc 1). Each put back `__file__`, `run_capture`, the environment and the working folder, and left TMPDIR empty. SIGINT to the process group at 0.3, 0.6, 1.5, 5, 12 and 20 s under both Pythons: nothing left, no process alive.
- **C.** Compared as syntax trees, the light copy lacks `_self_test_body` and nothing else (147 top-level units against 146, the rest equal and in order), and no sibling script is missing. Four mutations applied by hand each turned the case they name red: "CR1: the capture's calls run in their OWN groups again", "#407: the capture child is given the print child's deadline", "#1129: the capture child waits at its end for the calls of a late source", "#1129: the child is not told when the parent kills it". The unmutated copy was green. No mutation in the manifest names the entry or `_light_scripts` itself (CL3-1).
- **D.** Parents 49e8cadbb and b7c01ff49, merge base 85386b85a. The Task 13 side changes production code only in `check-explain-waves.py`. The small-defects side changes functions in agent-watchdog, check-compaction-boundary, check-idle-stop, check-stalled-work, compaction-state, explainer-serve, gen-features-page, goal-tree, regen-pages and session-state. Every top-level unit that one parent alone changed is in HEAD as that parent has it, except the two of this repair. The place where one side reads what the other changed is `w4_suites_rule`, which reads the suites' output: given the real output of its nine suites from this tree, it answers `(True, '9 suites, 3154 cases, none fewer than at 024d25dbc')`. No caller was found that expects an old meaning.
- **E.** Run alone, each rc 0. Self-tests: goal-tree 1212/1212, regen-pages 176/176, check-page-links 109/109, check-main-drivable 462/462, check-publishability 194/194, check-fixture-variation 87/87, gen-features-page 138/138, session-state 221/221, gen-backlog-page 356/356, brief-compose 354/354, explainer-serve 577/577, backlog_status 107/107, backlog_vocab 13/13. Checks: check-publishability scan, check-fixture-variation, check-main-drivable, check-page-links `--sources`, check-shipping-sets `--map` (0 gaps).
- Two reds in E were not defects of the tree:
  - check-main-drivable's self-test first gave 459/462 ("the live reconcile finished within 45 s") at a load average near 60. Alone at a lower load: 462/462 in 21 s.
  - check-page-links `--build --ci` was red in my scratch clone because the clone's `origin` was a local path, so no key could become a GitHub link. With the real address: rc 0.

## Not checked

- **check-shipping-sets `--self-test` has NO result.** I stopped it at my own limit four times, the longest at 166 s alone, and it had printed nothing. Treat it as NOT RUN; CI must answer it. The part a join can break, its pinned edge set, I computed directly on this tree: 495 edges, `11878b3ec48a0386`, equal to the pin.
- check-shipping-sets `--closure` and its `--subset` forms: one stopped at my limit after 25 s, the others not started.
- Of the slow self-tests: check-plan-code, check-explain-waves, check-plan-leak, check-rc-contract, check-run-hook, ci-capacity, the push-command test; also the wave-1 and wave-2 checks and jest.
- The self-tests of agent-watchdog, check-compaction-boundary, check-idle-stop, check-stalled-work and check-canonical-source, apart from what `w4_suites_rule` covers.
- The other mutations of compaction-state.json: four of 212 were tried.
- E ran under Python 3.14 on macOS only, not CI's 3.12 on Linux.

VERDICT: CONVERGED
