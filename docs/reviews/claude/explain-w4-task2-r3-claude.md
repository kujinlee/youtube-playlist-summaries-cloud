Reviewed head: 82c68393b6f9f9e4771147915bb7d15369b4dddf

## Findings

- **CL3-1 (MINOR)** `docs/backlog.md:1058`: the row of backlog #1089 is marked done with the placeholder `PR #TBD`. It is the only placeholder that the joined diff adds. Fill in the number before the merge.

## Held

- **A. The merge lost nothing.** I compared the changed lines of the three diffs. The only line of either side that is missing from the joined diff is the earlier wording of backlog row 1128, which ac07ab461 replaced with a longer one. The lines that only the joined diff has are that row, the goal-threads row for backlog #1120, two decision-log bets and the pin with its comment. In the append-only files no row is missing and none was added twice.
- **B. The promise of Task 2 holds on the joined tree.**
  - Scratch project with no registered runner: the plain command (`main([])`) gave rc 0 and wrote `goal-tree.html` in the scratch page root. The page in the scratch home folder was unchanged. After I registered a runner in the same project, the same command gave rc 2 and the page was byte for byte the same.
  - This repository, with a scratch HOME and page root: the plain command, `--page --out` to the served path, `--page --out` to the home folder's page, and `--page --out` through a symbolic link to the served page all gave rc 2. Both old pages were unchanged.
- **C. The pin is right.** `edge_pairs` over the 140 tracked .py files gives `(494, "e705dcce5a4d7290")`, equal to the pin. Gained since origin/master: only `goal-tree.py -> explainer-serve.py`. Lost: none. The comment names the use rightly; it does not say that the main checkout's registration is asked too, which I do not count as false.
  The link is a real run-time dependency. No set has to change: package `comprehensibility` has both components, subset `explain-wave-4` already has `explainer-serve`, and the closure of `goal-tree` adds nothing outside that subset. `--closure --subset` reports 0 gaps for explain-wave-1, -2, -3 and -4.
- **D. Pins, anchors and growth rows are right.** `check-plan-code.py --anchors .` rc 0 (126 manifests, 11442 entries), `check-ratchet-contract.py` rc 0, `check-selftest-counts.py --only scripts/goal-tree.py` rc 0. `check-sweep-growth.py` rc 0: growth 353.0 s, allowance 353 s from 2 rows (287 + 66).
- **E. Row 1128 agrees with the code.** The two reads share one deadline of `LEDGER_BUDGET_S` (4.0 s, in `scripts/agent-watchdog.py`), the ledger pass comes first, and `fresh_watches` returns an empty set once the deadline is spent, so the refusal then says that no fresh heartbeat names the worktree. Measured: the ledger pass took 2.95 s at a load of about 8.5; `fresh_watches` gave 0 with a spent deadline and 7 without one.
  For whoever builds the row: the suite of `check-idle-stop.py` has a case that wants a block when the deadline is spent ("#848 r2 H2"). The row does not mention it, and a change of the refusal's meaning has to keep or restate it.
- **F. Two loosenings, both already decided; no new one found.**
  - `scripts/goal-tree.py`, the served-page guard in `main`: a loosening. A direct run may now write the served page where neither the tree nor its main checkout registers a runner. This is the approved spec's behaviour and was ruled on in round 2. It does not apply in this repository, which registers a runner.
  - `scripts/check-explain-waves.py`, `W3_SET_ASIDE`: a loosening. The wave 3 home-page comparison now sets aside one more legend paragraph. The wave 3 spec (P7 c) records the owner's agreement, a case holds that nothing beyond it is set aside, and `WAVE3_HELD_WORDS` holds the new words.
  - The rest of the diff: not a loosening.

## Not checked

- The full self-tests of `check-shipping-sets.py` and `check-explain-waves.py`, which the brief leaves to the coordinator.
- `check-shipping-sets.py --closure` over the whole package, without `--subset`: not finished. That call passed 260 s, was moved to the background by the tool, and I stopped it. This broke the brief's rule of foreground calls only.
- The building run in B used the suite's own fixture project, with stand-in answers for git and gh (`_t8_fake_world`, `_missing_batch`). A run with real git in a scratch project got no further than refusals for missing or malformed input files in `docs/`; the repository's command hooks refused my next set-up commands, so I did not finish it.
- Row 1128's figures at loads of 58 to 66, and at load 12: not measured again. That the next stop is let through: read in comments only.
- No mutation was run.

VERDICT: CONVERGED
