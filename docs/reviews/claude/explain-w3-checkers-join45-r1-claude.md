Reviewed head: cfa4bd6e2b550de63140a1491d696824f5ea6e8e

Claude half, round 1, of the merge commit `cfa4bd6e2` (parents `8bcd55352`, Task 4, and `9084f8b93`, Task 5; their merge base `c0e302e7e`). Only the join was
reviewed. The six-target run of claim D was made in the worktree; every other run was made in a scratch copy of the commit, with `HOME` in scratch.

## Findings

None.

## Held

**A. Nothing is lost or doubled.**
- Every path of the three trees was compared by blob. Each file that one parent changed is that parent's blob in the join. The one
  exception is `docs/backlog.md`, whose only extra line is row #1101.
- Six files were changed by both parents: `ci.yml`, the spend log, the decision log, `check-explain-waves.py`, `expected_mutations.py` and
  `sweep-growth.jsonl`. Counted line by line against base + both sides, the spend log, decision log, pins and growth file match exactly,
  with no line lost or doubled. The other two differ only in the shared lists, the counting case, the comment over
  `W3_NOT_YET_REQUIRED`, and the W3-2 line.
- `W3_SUITE_LISTS` equals the union of the parents' entries: 40, 156 and 132 cases written. All 126 pins equal their lists' lengths.
- Rows new since the merge base: 9 in the decision log, 3 in the growth file, none doubled.
- `check-plan-code.py --anchors .` resolves all 11063 entries. The docstring counts of the three suites pass `check-selftest-counts.py --only`,
  and the instrument prints 404 of 404 with 404 in its docstring. `check-fixture-variation.py` passes on the four scripts.

**B. The required list.**
- `W3_NOT_YET_REQUIRED` is empty. `WAVE3_REQUIRED` holds 27 different ids, the same set as the targets. The one W3-2 command in `ci.yml` holds the
  same ids in the same order.
- Three faults, each in its own copy with the whole self-test run: a target added and not required; one dropped from the required list and from
  `ci.yml` alike; one named in both lists. Each gave rc 1 and 403 of 404, and the red case was the one that reads `W3_NOT_YET_REQUIRED`, naming the id.
- The ratchet: `--only w3-closure` without `--require` is rc 1 ("add it to --require"); with it, rc 0.
- The case's new words are true: 27 targets, every one required, the set empty.

**C. Cut N.** `WAVE3_CUTS["N"]` names the three scripts. `fetch_w3_mutations` was run with the three suites run for real (the other suites stood in for),
and the rule was MET. With one script's cut N additions taken away it was NOT MET each time, naming that script: "cut N, check-anchors.py: no new
mutation", and the same for `check-features.py` and `gen-features-page.py`. This held with the count and pin left as they were, and with both lowered to match.

**D. The six suite targets.** 6 met, 0 not met, 0 not run, in 4 min 4 s. In a new project: 39 ran and 1 NOT RUN, 150 and 6, 128 and 4. Here: 40, 156 and 132 cases.

**E. The two tasks do not work against each other.** All three suites ask the one function `fixture_git.is_source_repository`, over the root of the script's own
file, so they cannot disagree about one tree. Task 4 changed only suite code in `check-features.py`, so `parse_features`, which the generator reads, is unchanged.

| Tree | `check-anchors.py` | `check-features.py` | `gen-features-page.py` |
|---|---|---|---|
| a copy without `.git` | rc 0, 40/40 | rc 0, 156/156 | rc 0, 132/132 |
| a project with its own small tree | rc 4, 1 NOT RUN | rc 4, 6 NOT RUN | rc 4, 4 NOT RUN |
| the marker's path is a folder | rc 4, 1 NOT RUN | rc 4, 6 NOT RUN | rc 4, 4 NOT RUN |
| this repository, `docs/features.md` gone | rc 0 (its case does not read that file) | rc 1, 5 failed | rc 1, 4 failed |

**F. Backlog row #1101 is true.** With `branch = []` taken out, its tree gives `d` the parent `a` and no problem; with the line, no parent and no problem. The suite
without the line is green, 156 of 156, rc 0. That it was green at the base commit too is taken from the round 4 review, which records 155 of 155. The number is
used in no other local or fetched branch.

**Other gates run on the copy**, against `ef31966e6`: `check-sweep-growth`, `backlog_status` (`--check`, `--verify`), `check-reference-namespace`, `check-doc-citations`,
`check-page-types` and `check-ask-store`, all rc 0. Also rc 0: `check-docs`, `gen-backlog-page --self-test`, `check-features --goal-tree`, `check-anchors`.

## Not checked

- The other 21 targets of wave 3 in one run with these six, except `w3-closure`, and `w3-mutations-grew` as described in C.
- Whether W3-2 fits its 15 minutes on CI with all 27 targets. The plan reads that time from the merged tree's CI run; no run exists yet.
- The mutation sweep: anchors were resolved, no mutation was run.
- `check-selftest-counts.py` over all suites: it passed my time limit and I stopped it. `check-review-decision.py` and `check-ratchet-contract.py`
  were queued behind it and did not run. `check-test-counts.py` could not run (rc 1): the copy has no test results file.
- Linux, and any Python but this machine's.

VERDICT: CONVERGED
