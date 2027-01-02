Reviewed head: 703ee36eedb7455a811d62125a9ba31698ed90a1

## Findings

**CL3-1 — MINOR — `docs/backlog.md`, row 1160 — claim B.** The row says "the sweep's record already holds the time of each mutation". It does not. `shard_record` in `scripts/check-plan-code.py` returns only:

```text
{"schema": RECORD_SCHEMA, "shard": index, "total": total, "complete": ..., "flaky": [...]}
```

`progress_line` prints a position and no duration, and only the control run is timed (`control_seconds`). The times exist only as gaps between the time stamps of GitHub's log lines (docstring of `scripts/sweep-costs.py`). On a nightly run with two seeds one gap holds both seeds' runs, while the 600 s limit is for one suite run. So the named fix cannot be built from what is recorded; it needs a new measurement, which is small. **Smallest fix:** in row 1160 write "**Fix:** time each mutant's suite run where the sweep starts it, and name in the summary each one that took more than, say, 400 s of its 600 s (today the times are only in the time stamps of the CI log)".

**CL3-2 — MINOR — `docs/backlog.md`, row 1153, part (3) — claim B.** The row lists the texts that say KILL_DRAIN where the code reads PASS_DRAIN: the name of case P18, the docstring of `end_pass`, and the three manifest entries that name P18. One more exists and is not listed, the NAME of a mutation, `scripts/mutations/transcript_browser.json:1484`: "`end_pass` does not ask /proc ... on Linux every pass spends KILL_DRAIN". Section 3 of `docs/reviews/coordinator/architecture-review-2027-01-01-transcript-suite-drain.md` found it and says "add it to the row". The same section also says that the better fix for CL8-1 is NOT a comparison of the saved value with KILL_DRAIN, "which compares two names", but a case that times one `end_pass` on a child that cannot be reaped. The row still orders the comparison. **Smallest fix:** add the mutation's name to the texts in the row's Fix, and name the timed case in place of the comparison, or say why not.

## Held

- **A.** Merge base of the two parents: ae44dd2ee. Only `docs/backlog.md` and `decision-log.jsonl` changed on both sides; each other file equals the change of its one side. In those two, the only line that is in neither parent is row 1160, which the merge adds on purpose. Backlog: 1105 rows, no id twice, none lost against either parent or origin/master. `decision-log.jsonl`: 908 lines, all parse, none twice, none lost. `sweep-growth.jsonl`: 520 rows, none twice, master's rows are its prefix, 12 new. `scripts/` of the join differs from the second parent in `transcript_browser.py` only, and that blob is the first parent's. After the join the head adds one line of `decision-log.jsonl`.
- **B, the rest.** Row 1160: 549 s, run 53195952265, two mutations, and 115, 83 and 70 s agree with the coordinator's round 6 record and `sweep-costs.json`. Row 1153: (1), (2) and (3) agree with the code, and three manifest entries do name P18. Row 1150 agrees with the code by reading; its measurements were not repeated.
- **C.** Run on a small folder, with each page dated a day ahead and a run that writes nothing. Not reached, so `before` is None and no fault: a page outside the folder, in `.git`, in `__pycache__`, and behind a linked folder. Reached and refused ("this run did not write the page"): a page inside, and one through a linked file. A page outside with a past time is refused. That is what the docstring says, and it covers both findings of round 2.
- **D.** `git ls-remote` gives 715073fac3997414ca54a31c26b25a4fe8f59385 for master; it is also the merge base with the head, and it stays an ancestor of master after a squash. Trial of the planned target's page: a clone at the head with the whole `scripts/` of 715073fac, and a clone at the head; each wrote a full page with `--out` into its own root (exit 0 both). 1408 lines each; ONE line differs, the line with the build time. It differs in two ways: the time, and the words "uncommitted changes", which only the old side has because its `scripts/` is replaced. **What the later task must expect:** that second difference too. Of the files the generator loads, this branch changes `ask_answerer.py` (3 lines, self-test only) and `check-features.py` (180 lines); neither changes the page. The branch also changes `explainer-serve.py`, which serves `/goals`: see Not checked.
- **E.** `check-sweep-growth.py --base origin/master`: 5,425.3 s against an allowance of 5,487 s, OK (62 s to spare). `sweep-costs.py --fit`: fits for both, 3% and 1% to spare, 11969 mutations, 144 shards. `check-plan-code.py --anchors .`: all resolve, counts equal their pins, 127 manifests; it reports 82 entries as NOT CHECKED whole. `check-selftest-counts.py --only check-explain-waves.py transcript_browser.py`: 2 verified, exit 0. Self-tests: `check-explain-waves.py` 534/534 and `transcript_browser.py` 160/160, both exit 0; `gen-backlog-page.py` 358/358.
- **F.** `--wave 5 --run --require w5-closure`: MET, 25 components, 1 met, 0 not met, 0 not run, exit 0; the closure command: 0 gaps, exit 0. Waves 1 to 4, from the diff only: against the second parent the join changes one script, `transcript_browser.py` (a constant equal to KILL_DRAIN, and self-test lines), which is in `shipping-sets.json` and `components.json` but is not named in `check-explain-waves.py`. By reading, no answer should change.

## Not checked

- **F:** the pinned commands of waves 1 to 4 were not run.
- **D:** `/goals` was not served from either side, so "answers 200" is not shown.
- **B:** the measurements in row 1150 were not repeated; the 549 s was compared with the record, not measured.
- **E:** no mutation was run.
- The state of PR #837 on GitHub.

VERDICT: CONVERGED
