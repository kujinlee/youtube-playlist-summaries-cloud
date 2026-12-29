Reviewed head: f3dfbd488b5f00584fbcd9fc61e5ef4fbf8e0956

Round 3 of the join, Claude alone: the round 1 fold, the six pieces together, and the pull request text.

## Findings

**CL3-1 — MINOR — `.github/workflows/ci.yml`, step W3-2, `timeout-minutes: 8`, read by `plan` of `scripts/pre-ci-gates.py`.**
The new cap is also the limit of the local gate run, and there the step takes two to three times as long as in CI.
`pre-ci-gates.py` takes a step's own `timeout-minutes` as its limit. Run at this head, `plan` gives W3-2 a limit of 480 s.
The kept outputs of earlier local runs (`pcg-*.txt`, 17 that hold this step) show 16 passes of 265 to 462 s, median
about 329 s, and one CANNOT RUN after 838 s. The longest pass is 18 s under the new limit. So a busy Mac can now answer
TIMEOUT, exit 2, for a step that is right. It fails safe: no wrong pass. Round 1's "2.86 times slower" holds for CI only.
Fix: keep 8 minutes in CI, where the formula is met. File a backlog row: in `scripts/pre-ci-gates.py`, multiply the limit
taken from `ci.yml` by 2 (`limit = 2 * 60 * int(m["minutes"] or 0)`), and change the case "a step's own `timeout-minutes`
is its limit" from 900 to 1800. One mutation in `scripts/mutations/pre-ci-gates.json` anchors on part of that
line, and the part stays as it is. Until then, run the step alone when it times out here, before calling it red.

**CL3-2 — MINOR — the pull request text (`body-818.md`), "Four findings filed: backlog #1104 to #1107."**
The branch files five. Commit `50c6b6c2b` added row 1109; row 1108 is already on master.
Fix: "Five findings filed: backlog #1104 to #1107, and #1109."

## Held

A. The fold.
- The hook's new advice is right by reading: `import json` prints nothing on a sound python3, and one that prints a line of
  its own fails the test the sentence states. No other text gives the old advice (searched hooks, scripts, docs).
- `NO_ANSWER` in `scripts/check-plan-gate-marker.py` holds the words before the bracket, which did not change. No mutation
  of its manifest replaces the changed words.
- Row 1092 now agrees with the code, and row 1109 with `--record-agenda`, which is still read with `pathlib.Path`.

B. Two places driven.
- **`w3-mutations-grew` on the joined manifests**, where #1088's stricter rule meets the manifests that #1092 and #1041
  changed. With the real `fetch_w3_mutations` and rule, and the suites replaced by "every case passed": MET, and every pin
  agrees. With the mutations of one cut removed from one script, it is NOT MET and names that cut and script, in all 10
  pairs outside the tray pair.
- **`home_path` and its users.** The real commands, from an empty folder, with a HOME of their own and an unexpanded `~`:
  `--out` and `--fragment-only` of the features and the goals page, `--out` of the backlog page and of the goal tree. All
  six files are in that HOME, and no folder named `~` was made. `gen-goals-page.py --out` first exits 1 in a HOME without an
  `explainers` folder; that refusal comes from `brief-compose.py`, names the expanded path and is not from this branch.
- By reading: `_at_home` gives everything back before its last `chdir`; `--anchors` skips the count comparison only when it
  already refuses; the new stalled-work case goes through goal-tree's own facts.

C. The rest of the text agrees with the code and the records: three rounds for each branch (rounds 2 and 3 by one half
each, as the rulings say), 15 to 8 minutes from 168 s, the page, and the six lines on the rows.

## Not checked

- The full run of `w3-mutations-grew` with its suites: started, then stopped by me after about six minutes, because it
  slowed the local gate run on the same machine. That gate run covers it, and had not reached W3-2 when I last looked.
- My runs added load to that gate run from 17:15 to 17:26. A red in a case about time in that window may come from this.
- CI, Linux, and the 168 s itself (no network). The self-tests and the mutation sweep were not repeated.

VERDICT: CONVERGED
