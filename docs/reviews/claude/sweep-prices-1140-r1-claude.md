Reviewed head: 2fc0df4dac0a998cf02c97d992569ee80a0359d4

Subject: `git diff da9ab5c42..f3daf006e`. Round 1, Claude half, 2027-01-02, started 02:51 PST. Seconds are for one hash seed, read from the time stamps of the shard logs. No Blocker, no Major, five Minors.

## Findings

**CL1-1, MINOR: no text tells a reader that one run is the table's whole basis, against the tool's own advice.**
Place: `scripts/sweep-costs.json`, `sources`; the docstring of `scripts/sweep-costs.py`.
The docstring says "Pool the last two or three green nightlies (one --run each); a single run's prices swing up to ~40%". The new table has one run in `sources` (`53113234811@71b7b327`). Backlog #1140 and the growth row name that run, but not that it departs from the advice. The swing shows in the next large sweep, of PR #837 (run 53231537451, one seed): measured over new price is 1.44 for `check-page-types.py`, 1.38 `check-sweep-growth.py`, 1.31 `check-plan-gate-marker.py`, 1.29 `check-explain-waves.py`, 1.25 `check-page-links.py` and `prune-merged-worktrees.py`. No shard runs out from it (B below).
Smallest fix: one sentence in backlog #1140: the table rests on one green run; pool it with the next nightlies.

**CL1-2, MINOR: backlog #1140 says the opposite of what it means about its own "Fails if".**
Place: `docs/backlog.md`, row #1140: "`goal-tree.py` is 1.45 times its 14 s, just over the 1.44, so that part of “Fails if” was not met."
"Fails if" names the case of a suite above its price by more than 1.44. 20.299 / 14 = 1.45 is that case, so the condition WAS met and the row fails on it. As written, a reader can take it that the check passed. The status (open) and LEFT are right.
Smallest fix: "so the row still fails on that point".

**CL1-3, MINOR: the same row sets two times of `goal-tree.py` side by side that were not taken the same way.**
Place: `docs/backlog.md`, row #1140: 9.9 s a mutation in the sweep of PR #834, then 20.3 s in the nightly.
`scripts/check-plan-code.py:4467` is `early = not seeds and opts_in(clean)[0]`: a pull request's sweep stops such a suite at its first red case, and a nightly, which has seeds, does not. PR #837 shows it again: 10.64 s (1,248 mutations). So the new price is right for the nightly and about twice too high for a pull request, which is the safe side. The row does not say so, and 9.9 to 20.3 reads as a suite that got slower.
Smallest fix: one clause with that reason.

**CL1-4, MINOR: an open backlog row quotes prices that this change replaced.**
Place: `docs/backlog.md:1119`, row #1160: "The review computes the next nearest from `scripts/sweep-costs.json`, not measured: `ci-capacity.py` (115 s for a normal run), `explainer-serve.py` (83 s ...) and `check-run-hook.py` (70 s)". The table now says 16.85, 36.08 and 61.31 s, so the first two are no longer the next nearest. Whoever takes the row starts at the wrong suites.
Smallest fix: "(prices of the table before 2027-01-02)".

**CL1-5, MINOR: one suite's slowest shard ran over its new price by more than the 1.44 that `--fit` allows.**
Place: `scripts/sweep-costs.json`, `transcript_browser.py`, 48.503 s.
In shard 142 of the run itself, its 23 mutations took 82 s on average, 1.69 times the price; one took 517 s. A mean cannot show that. `--fit` also adds two suite ceilings for slow mutants, and the cut holds (B). In PR #837 the newer code, with 25 more mutations, took 49.4 s on average, so the price is right as a mean.
Smallest fix: none needed here. Recorded because claim B asks for it.

## Held

- **A.** I rebuilt the table from the 144 logs of the run and the tree at 71b7b327 with `sweep-costs.py --run ... --keep scripts/session-skill-report.py`: byte-identical to the committed file. My own reading of the logs gives the same seconds a mutation: `goal-tree.py` 20.299 (1,245), `session-state.py` 9.482 (204), `ci-capacity.py` 16.851 (535), `transcript_browser.py` 48.503 (158), `regen-pages.py` 27.241 (99), `check-merge-ready.py` 35.840 (215). 127 manifest targets, 127 rows, none lost, none for a file that is gone. The kept row, `session-skill-report.py` (1 s, 9 mutations), is for a target the run does not hold.
- **A, prices that fell a lot where code or mutations changed after 71b7b327** (old; new; measured on newer code in PR #837): `ci-capacity.py` 115; 16.85; 0.73 of the new price. `check-features.py` 5.05; 0.79; 0.70. `check-plan-gate-marker.py` 32; 6.92; 1.31. `explainer-serve.py` 83; 36.08; 0.88. `transcript_browser.py` 72; 48.50; 1.02. `compaction-state.py` 15; 10.17; 0.98. `batch-ci.py` 26.7; 20.42; 0.93. `gen-backlog-page.py` 62.01; 48.18; 1.00. Only `check-plan-gate-marker.py` is over its new price, and under 1.44. Bound: where a suite opts in to the early stop, PR #837's figure can be below a nightly's.
- **B.** `sweep-costs.py --fit`: worst shard 1384 s; nightly 6447 s of 8280 (22% to spare), other events 3254 s of 4080 (20%). The old table's worst shard is 1932 s by the same function. I cut today's manifest by the new table and gave each mutation its real time: the slowest shard is 1771 s in the nightly's times (number 141, `transcript_browser.py`), and 1928 s with the higher of the nightly's and PR #837's (number 17, `check-explain-waves.py`). Both are far under 70 minutes a seed. Nearest by slowest shard over price: `transcript_browser.py` 1.69, `explainer-serve.py` 1.28, `batch-ci.py` 1.27, `check-page-types.py` 1.25, `check-plan-gate-marker.py` 1.21, `gen-backlog-page.py` 1.20. A pull request's selection aims at shards of 600 s, so it has more room.
- **C.** `check-plan-code.py`, `sweep-costs.py` and `check-sweep-growth.py` read the prices and agree with the table. The figures in `ci-capacity.py`, `check-merge-ready.py` and `ci.yml` are dated history or point to the table. `pre-ci-gates.py` does not name it. Only row #1160 is stale (CL1-4).
- **D.** `check-sweep-growth.py --base origin/master`: base 254,125.8 s, branch 188,713.0 s, growth 22,295.5 s, allowance 22,296 s from one row, OK. Added work is 2 x 10 + 72 = 92 s. Without the row the allowance is 0 and any growth over it is refused (read in the code, not run).
- **E.** The words are printed in one place, only when `ledger_take` has returned an entry. An unknown id gives no warning; a failed write is exit 2 without those words. No hook, test, script or document reads the old wording. `session-state.py --self-test`: 251/251. My own mutants go red by the new cases and by no other: the words said twice; a third flag that may be repeated; a third flag named in the docstring.
- **F.** `saved[4]` is the program's `PASS_DRAIN`, taken before the suite sets it to 2. The case replaces `killpg`, `_proc_stats` and `time`, so Linux and macOS take the same path, and a `finally` restores all it replaced. The clock is counted, so load is not in it. My mutants `PASS_DRAIN = 5.2` and `PASS_DRAIN = 0` both turn P31 red. (Ten page cases were red beside it in that clone, all under node; they pass in the worktree's own run.) The texts that now name PASS_DRAIN match the code. `transcript_browser.py --self-test`: 161/161 on macOS.
- **G.** `mutrun.py`: 12 selected, 12 measured, 0 not ok: the three new mutations, the re-bound one of backlog #1151, and the eight of `end_pass` and its helpers ("kills the group ONCE" and the r5 H1 ones). `check-plan-code.py --anchors .` passes (127 manifests, 11,972 entries); the sizes 235 and 183 equal the pins. Row #1153 is true. Row #1140 rightly stays open: no nightly cut by the new table has run.

## Not checked

- **A.** The logs of the sweep of PR #835 (run 53131753858): GitHub answered 502. PR #837's were read whole instead. 20 of 11,679 log lines could not be placed by my own reader.
- **B.** No sweep has run with the new cut; the shard times are computed from measured ones.
- **D.** The refusal without the growth row was read, not run. `check-sweep-growth.py --self-test` and `sweep-costs.py --self-test` were not run.
- **F.** The suite was not run on Linux.
- **G.** `check-selftest-counts.py` was started and stopped by me (it runs every suite, too heavy for this Mac now), so it has no result. The counts of the two changed suites are from their own runs.

VERDICT: CONVERGED
