Reviewed head: a0b866015a11ddeef307a822b77724799530ceba

# Round 2 — `build-811-t6` — Claude half (alternation: Claude only)

Subject: `git diff 977c06ee..a0b86601`, the round-1 fold of backlog #811 S1 Task 6 (`scripts/ci-capacity.py`
`_light_lines`, `_queue_lines`, the new `_queue_pair`; the T6 r1 cases; shards 60 -> 62; five new mutations and
six re-anchored). Mandate: refute the fold. Probes ran against a scratch clone at
`$SCRATCH/r2clone` (checked out at a0b86601) with a local git repository under the scratchpad (branches `a`, `b`
conflicting on `f`, `c` clean, `u` an orphan history) and a stub `run` that serves git only. No gh, no network, no
remote. Nothing was committed.

Every round-1 finding is fixed as required. No probe produced a wrong queue-rule line, a changed verdict, or a
silent failure, and no mutant survived. Three LOW findings remain. One of them only partly meets the bet's clause
"every failure is a NOT RUN line carrying the real cause".

## Findings

### R2-CL-L1 (LOW): a merge-tree that RAN and failed prints a guessed cause, and git's own message is dropped

`scripts/ci-capacity.py:2245-2246` (`_queue_pair`): `rc, said = run([...merge-tree...])[:2]` throws away stderr,
and the NOT RUN text is always `git merge-tree answered {rc} without a merged tree (is its head in the local object
store?)`.

- Input: PR #23 on an orphan branch `u` (unrelated history), a green CI run on its current head, start on `a`.
- Observed: `CI capacity: queue rule NOT RUN for PR #23 (u) against a — git merge-tree answered 128 without a
  merged tree (is its head in the local object store?).` Git's real cause on stderr is `fatal: refusing to merge
  unrelated histories`. The object is present, so the line names the wrong cause.
- The same holds for any other non-0/1 exit. For example, a git older than 2.38 has no `--write-tree` and exits
  129 on every pair; each line would then point at the object store.
- Why only LOW: the line still says NOT RUN for that pair. It is not silent, it does not claim a conflict, and the
  verdict is unchanged. The R1-CL-L2 fix (the CannotRun text) is correct for the deadline path it targeted.
- Fix: `rc, said, err = run(argv)[:3]`. Append `shape(err, 'error', limit=200, free=True)` (its first line) to
  `why`. Keep the object-store hint only for `rc == 1` with no tree. Add one case with an unrelated-history PR that
  asserts `unrelated` appears in the line.

### R2-CL-L2 (LOW): a push to master that is partly finished still prints the whole push's job count

`scripts/ci-capacity.py:2186-2203` (`_light_lines`): the group is built from in-flight runs only, but the count is
always the table's per-push `2`.

- Input: CI run 34 of commit `1…1` `completed`, Schema gates run 35 of the same commit `queued`.
- Observed: `… — Schema gates, push, master, run 35: a push to master, 2 jobs in the table.` About one job is
  really in flight.
- When both runs are in flight, the line is one line of 2, which is correct (probe below). The R1-CL-L4 bug, two
  lines of 2 adding up to 4, is fixed.
- Why only LOW: the text attributes the 2 to "the table", which is true, and it is advice about unlimited runs.
- Fix (optional): print `a push to master (2 jobs in the table for the whole push; 1 of its runs in flight)`, or
  file it.

### R2-CL-L3 (LOW, prose): the ci.yml wave arithmetic now multiplies 6 waves into 125 min

`.github/workflows/ci.yml:1335-1337`: `62 shards / 12 slots = 6 waves (ceil 5.17 … each 4) x ~25 min ≈ 125 min`.
6 x 25 is 150, and 125 is the five-wave figure. The fold changed the left side of the sentence but not its product.

- The "sixth wave" claim itself is TRUE of the nightly schedule. `max-parallel` is
  `github.event_name == 'schedule' && 12` (ci.yml:1345), and ceil(62/12) = 6.
- The two-seed estimate on line 1339 (`6 x ~35-50 ≈ 210-300 min`) is consistent.
- Fix: `x ~25 min ≈ 150 min (125 at 5 waves)`.

## Probe table

The queue-rule probes call `_queue_lines([Start(push, a, A)], runs, prs, run)` directly. A row's input lists the
runs as (id, branch, head, conclusion, createdAt).

| # | Probe | Input | Observed | Verdict |
|---|---|---|---|---|
| 1 | Tie, newer red, ids ascending in the listing | 46 b B success 1000, 47 b B failure 1000 | `[]` | OK |
| 2 | Tie, newer red, listed id-descending | 47 failure, 46 success, both at 1000 | `[]` | OK |
| 3 | Tie, newer green, both listing orders | 46 failure, 47 success, both at 1000 | one conflict line, each order | OK |
| 4 | Id order disagrees with creation | 50 failure @900, 49 success @1000 | conflict line (created wins) | OK |
| 5 | Green on an older head, red on the current head | 60 b d…d success @2000, 59 b B failure @1000 | `[]` | OK (R1-CL-M1 fixed) |
| 6 | Red on an older head, green on the current head | 60 d…d failure @2000, 59 B success | conflict line | OK |
| 7 | PR head absent from the listing | only run 60 on d…d | `[]` (not green by the rule) | OK |
| 8 | Current head in flight, older head green | 60 B in_progress, 59 d…d success | `[]` | OK |
| 9 | Head missing from the store | PR head e…e, run on e…e | NOT RUN, `answered 1 … object store?` | OK (true cause) |
| 10 | Unrelated history | PR #23 u | NOT RUN, `answered 128 … object store?` | **R2-CL-L1** |
| 11 | Deadline cut (CannotRun) | merge-tree raises CannotRun | NOT RUN `could not run: the invocation deadline passed` | OK (R1-CL-L2 fixed) |
| 12 | Crash in one pair, listed first | c raises KeyError, b conflicts | `[NOT RUN PR #22 … crashed with KeyError: 'boom', PR #21 conflict line]` | OK (R1-CL-L3 fixed) |
| 13 | `run` returns None | merge-tree returns None | NOT RUN `crashed with TypeError …` | OK |
| 14 | Clean merge | PR #22 c, green | `[]` | OK |
| 15 | One push, CI and Schema gates both in flight | 34 and 35 on sha 1…1 | 1 line, `runs 34, 35`, 2 jobs | OK (R1-CL-L4 fixed) |
| 16 | Two pushes, listed interleaved | 34 (1…1), 36 (2…2), 35 (1…1) | 2 lines: 34+35 and 36, 2 each | OK |
| 17 | One push, CI completed | 34 completed, 35 queued | 1 line, 2 jobs | **R2-CL-L2** |
| 18 | Schema gates pushed to `batch/` | 37 | `not in the table, its jobs not counted` | OK (pre-existing) |
| 19 | Ids as strings, or a run with no `headSha` | (by reading) | `_field` makes either CannotRun at parse (Task 2), before Task 6 runs; T2 row 9 cases cover a string `databaseId` | OK (not a Task 6 path) |

Verdict paths: the fold touches only `_light_lines`, `_queue_lines` and `_queue_pair`, the test fixtures, and the
row-9 constants. `_advice`, `_outcome`, `decide`, `_reserve` and the hook are unchanged in the diff. The advice is
still computed after `with_reservation` has returned the verdict. `T6 r1 pair` asserts ADMIT with a crashing pair.
Nothing that Task 5 owns is touched.

Mutations: a scratch clone at a0b86601 had each changed mutation applied (5 new, 5 re-anchored into `_queue_pair`,
1 renamed for row 9), then `--self-test --part t6` (or `t12` for row 9) was run. **11 of 11 KILLED** by their named
case. All anchors in `scripts/mutations/*.json` occur exactly once: the check listed 0 that do not.

Pins: ci.yml has 62 shards, the table has `heavy_jobs_per_heavy_run` 63 (`verify + 62 shards`), and row 9 reads
63 from the workflow. `sweep-costs.json` prices ci-capacity at 114 s with 315 mutations, and
`expected_mutations.py` has 315. The growth row adds up: 5x114 + 310x7 + 2x7 = 2754. `--fit` at 62: FITS (7638 s
against 7680 s). At 61, run in the scratch clone: DOES NOT FIT (7713 s, -0%) and names 62. That agrees with the
ci.yml note.

## Commands

| Command (in the worktree unless noted) | rc |
|---|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 (681/681, 47 s) |
| `python3 scripts/check-selftest-counts.py --only scripts/ci-capacity.py` | 0 |
| `python3 scripts/check-fixture-variation.py` | 0 |
| `python3 scripts/check-fixture-git-isolation.py` | 0 |
| `python3 scripts/sweep-costs.py --fit` | 0 (FITS, 1% spare on the schedule) |
| scratch clone, 61 shards, `sweep-costs.py --fit` | DOES NOT FIT -0%, names 62 |
| scratch clone, 11 mutations, `--self-test --part t6/t12` each | 1 each, named case red (11 KILLED) |
| anchor uniqueness over `scripts/mutations/*.json` | 0 not-once |
| `probe.py` (19 probes above) | ran |

## NOT RUN

- The full mutation sweep (`check-plan-code.py --mutate`). Only the 11 changed mutations were run, by hand.
- A live `gh`, or a real GitHub listing that shows whether `createdAt` ties actually occur. Ties were built by hand.
- The real hook end to end (stdin JSON through `--hook`) with a crashing pair. That path is covered by the
  self-test case `T6 r1 pair` through `lines_of`, not by a separate probe.
- `test:integration`, `test:e2e`: not relevant to this script.

VERDICT: CONVERGED
