Reviewed head: f317bdfb39151dedc443630188fe142da5932a5d

# backlog #811 S1 Task 6 ("What is printed beside an admit"), round 1, Claude half

Subject: `git diff 9ab27319..2ad737f5` (`scripts/ci-capacity.py` `_light_kind`, `_light_lines`, `_queue_lines`,
`_advice`, the `advice` hook in `_outcome`/`_reserve`, `_task6_cases`; the manifest, pins, shard count and price), at
head f317bdfb. Spec: plan `## Task 6` rows 1-9.

Every probe ran in a scratch clone outside the repository
(`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/t6cl/clone`, checked out at f317bdfb), driving
`reserve_command` and `hook` in-process over a real local repository with real branches (`a` and `b` both edit
`x.txt`, `c` adds `c.txt`, `u` is an unrelated history), with `gh` replaced by an injected runner serving JSON rows.
No real `gh`, no network, no remote but a local bare repository. Probe scripts: `.../t6cl/probe.py`,
`.../t6cl/probe2.py`, `.../t6cl/mut.py`; outputs `.../t6cl/probe-out.txt`, `.../t6cl/probe2-out.txt`.

## Findings

### M1 (MEDIUM, in the deliverable): the queue rule calls a PR "green" on a run of a head it no longer has

`scripts/ci-capacity.py` `_queue_lines`: `mine = [r for r in runs if r.workflow == HEAVY_WORKFLOW and r.event ==
"pull_request" and r.branch == p.branch]` matches runs by branch NAME only; `latest.sha` is never compared to
`p.sha`, while `git merge-tree` is then run on `p.sha`, the CURRENT head.

- Input (probe L7): open PR #21, branch `b`, `headRefOid` = b's real head; its only CI pull_request run is
  `success` with `headSha` `dddd…` (an older head: b was pushed again and the new run has not been created yet, or a
  closed PR once used the branch name `b`).
- Observed: `ADMIT` + `CI capacity: queue rule — PR #21 (b) is green and conflicts with a: merge it first, or this
  run is voided when it merges.`
- Why it matters: the line asserts a fact ("is green") about a head no run has tested, and advises "merge it first"
  for a PR that cannot be merged green yet. The spec's row 3 says "its latest `CI` pull-request run concluded
  `success`"; the implementation is literal to it, so this is a spec gap the build inherits, not a deviation.
  Labelled MEDIUM, not BLOCKER, because the window is normally seconds (GitHub creates the new run on push) and a
  reused branch name is rare; the coordinator may rate it higher under "prints a wrong queue-rule line".
- Fix: restrict `mine` to `r.sha == p.sha` (the PR's latest run OF ITS HEAD), so a head without a run yet gets no
  line (it is not green). Case: L7's world, want no line; a mutant dropping the sha clause is killed by it.

### L1 (LOW): "latest" is decided by list order when two runs share a creation second

`latest = max(mine, key=lambda r: r.created)`: `createdAt` has one-second resolution and `max` keeps the FIRST
maximal row, so a tie is decided by the order `gh` (then `_union`) listed the rows.

- Input L1: runs 46 `success` and 47 `failure` of `b`, same `createdAt`, 46 listed first → a queue-rule line.
- Input L2: the same two rows, 47 listed first → no line.
- Fix: `key=lambda r: (r.created, r.id)` (`databaseId` grows with creation), and a case with the tie in both orders.

### L2 (LOW): a merge-tree that hit the deadline prints "answered None … (is its head in the local object store?)"

`_queue_lines` turns `CannotRun` from the runner into `rc, said = None, ""`, dropping the exception's text.

- Input Q2: the runner raises `CannotRun("deadline passed")` on `merge-tree`.
- Observed: `CI capacity: queue rule NOT RUN for PR #21 (b) against a — git merge-tree answered None without a merged
  tree (is its head in the local object store?).` The NOT RUN line is owed and present (row 6 holds); the cause it
  suggests is wrong, and the real one (the 40 s invocation deadline, shared with the decision) is lost.
- Fix: keep the `CannotRun` text and print it in place of "answered None …".

### L3 (LOW): one non-CannotRun crash in one pair discards the lines already computed for the other pairs

`_advice` wraps all of `_queue_lines` in one `except Exception`.

- Input Q3: two green PRs (#21 `b`, #22 `c`); the runner raises `RuntimeError("boom")` on merge-tree.
- Observed: the single line `CI capacity: queue rule NOT RUN — crashed with RuntimeError: boom.` naming no pair.
  The verdict is unchanged (`ADMIT`), so advice-only.
- Fix (optional): catch per pair inside `_queue_lines`, naming the pair, as the `CannotRun` branch already does.

### L4 (LOW): a push to master's table count (2, the push's total across both workflows) is printed on each run

`_light_lines` prints `a push to master, 2 jobs in the table` for EACH in-flight run of a master push.

- Input H1: CI run 34 and Schema gates run 32, both `push` on `master`, in flight.
- Observed: two lines, each ending `a push to master, 2 jobs in the table.` The table row is "a push to master",
  `jobs: 2`, source "the two workflow files" — one push, both workflows; a reader adding the lines gets 4.
- Spec row 1 asks for "the table's job count for it", so the text is literal to the spec. Fix: word it as the
  push's count ("a push to master: 2 jobs across its workflows in the table"), or print the count once per push.

## What was tried and did NOT refute the build

| # | Probe (input) | Observed | Holds? |
|---|---|---|---|
| Q0 | `gh pr create` on `a`; PR #21 `b` green, conflicts | ADMIT + one queue-rule line naming PR #21 (b) and a | yes (row 3) |
| — | PR #22 `c` green, merges cleanly (suite rows 3-4) | no line | yes (row 4) |
| Q1 | PR head on an unrelated history (`merge-tree` rc 128, `refusing to merge unrelated histories`) | ADMIT + `queue rule NOT RUN … answered 128` | yes (NOT RUN, not silence) |
| Q4 | runner: merge-tree rc 2 with a tree-shaped stdout | ADMIT + NOT RUN line (rc 2) | yes (exit >1 is not a conflict) |
| Q5 | runner: merge-tree rc 0, empty stdout | ADMIT + NOT RUN line (rc 0) | yes |
| Q6 | PR head `eeee…` not in the store (real git: rc 1, empty stdout, stderr `not something we can merge`) | ADMIT + NOT RUN line (rc 1) | yes (row 6; the tree test is what separates it) |
| — | real git 2.49 by hand: a⨯b rc 1 + tree; a⨯c rc 0 + tree; a⨯u rc 128; a⨯missing and missing⨯b rc 1, no tree | the code's reading of each matches | yes |
| Q7 | `gh pr create -H zz` (no local branch: start sha None) | ADMIT, no queue line, no merge-tree call | yes (no pair to test) |
| Q8 | argv of the queue merge-tree | `git merge-tree --write-tree <a's tip> <b's headRefOid>` — a = the start's commit, b = the PR head | yes |
| Q9 | `gh pr ready 21` (the start IS PR #21) | no self line | yes |
| Q10 | `gh pr ready b` with green conflicting PR #20 `a` | one line naming PR #20 (a) against b | yes |
| hook-1..3 | `hook` with cwd = home top, a subdirectory of it, a linked worktree of home | `run_of` handed that same in-home path; merge-tree ran there only | yes (home) |
| hook-4,5 | `hook` with cwd = a foreign repository, a non-repository directory | `run_of` handed home's top; no queue merge-tree call at all (the start is unread) | yes (never foreign) |
| L3 | older success, newer in_progress | no line | yes (row 5) |
| L4 | older pull_request success, newer FAILED `push` run on b | line (only pull_request runs count) | yes (by design) |
| L5 | older CI success, newer failed Schema gates run on b | line (only `CI` counts) | yes |
| L6 | newer success listed BEFORE an older failure | line | yes (row 8, the other order) |
| L8 | PR b with base `release` | line | not a finding: ci.yml runs PR CI only for base `master`, so such a PR has no CI pull_request run to be green |
| L9 | latest `cancelled` | no line | yes |
| L10 | no CI run of b at all | no line | yes |
| H1 | 8 light runs in flight (CI schedule; CI and Schema gates master push; strace-measure PR and dispatch; Schema gates PR, schedule, batch push) | 8 lines; table kinds get 12 / 2 / 6; the rest `not in the table, its jobs not counted` | yes (see L4) |
| H2 | heavy runs in flight (CI pull_request, CI push to `batch/q`), limit 9 | no light-run line for either | yes (heavy never listed as light) |
| H3-H6 | light read: rc 1 / not JSON / CannotRun / a row missing a field | ADMIT unchanged; one `light runs NOT RUN — <reason>` line; the queue-rule line still printed | yes (row 7) |
| H7 | light read raises RuntimeError beside a REFUSE | REFUSE unchanged; refusal line + `light runs NOT RUN — x.` | yes |
| H8 | 100 completed light rows (limit filled) | `light runs: the list may be incomplete` | yes |
| H9 | a REFUSE world with a green conflicting PR | no queue-rule line beside the refusal | yes (queue rule is ADMIT-only) |
| H10 | `gh pr view 3` (nothing counts) with light runs in flight | ADMIT, no lines | yes |
| exempt | re-added the two deleted `check-fixture-variation` exemptions in the clone | rc 1: `the exemption ci-capacity.py:reserve_command.home is DEAD …` and the same for `.start` | yes, both dead |

No probe turned an ADMIT into a deny, a deny into an admit, or a CANNOT RUN into a pass, and none raised a traceback:
`_advice` runs after `with_reservation` returned and catches each half; the only path left is a BaseException, which
no code here raises.

### Mutations (applied by hand in the clone, each edit matched exactly once, one at a time, `--self-test --part`)

| Mutation | Part | Named case | Result |
|---|---|---|---|
| the 61 check reads the table's own value on both sides | t12 | row 9: … drift on the 61 | FAIL (killed), rc 1 |
| t6-light-lines-not-appended | t6 | T6 row 1 | FAIL (killed), 6/8 |
| t6-queue-rule-any-conclusion | t6 | T6 row 5 | FAIL (killed), 6/8 |
| t6-merge-tree-exit-0-is-conflict | t6 | T6 rows 3-4 | FAIL (killed), 7/8 |
| t6-missing-object-prints-nothing | t6 | T6 row 6 | FAIL (killed), 7/8 |
| t6-latest-takes-first-row | t6 | T6 row 8 | FAIL (killed), 7/8 |
| t6-queue-line-refuses | t6 | T6 row 7 | FAIL (killed), 7/8 |
| t6-exit-1-without-tree-is-conflict | t6 | T6 row 6 | FAIL (killed), 7/8 |
| control (no edit) | t6 | — | 8/8, rc 0 |

Pins: 310 manifest entries name `scripts/ci-capacity.py` = `expected_mutations.py` 310; ci.yml shard list has 60
entries; table `heavy_jobs_per_heavy_run` 61 = verify + 60; the row-9 cases pin 61/62; `sweep-costs.json`
targets `scripts/ci-capacity.py` = control/recontrol/mutation 107, mutations 310; docstring `# 676 cases`.

## Commands and rc

| Command (worktree unless noted) | rc | Output |
|---|---|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | `676/676 self-test cases passed` (49.7 s) |
| `python3 scripts/check-fixture-variation.py` | 0 | `fixture variation OK — 2939 parameter(s) …` |
| `python3 scripts/sweep-costs.py --fit` | 0 | `FITS — schedule: … 7621 s against a 7680 s budget, 1% to spare`; other 6% |
| clone: `check-fixture-variation.py` with the two exemptions restored | 1 | both reported DEAD |
| clone: `mut.py` (8 mutations + control) | each mutant rc 1, control rc 0 | table above |
| clone: `probe.py`, `probe2.py` | 0 | tables above |

## NOT RUN

- `python3 scripts/check-merge-ready.py --flagged-block` (not in this brief; it may read GitHub), so there is no
  `## Loosening answers` section.
- The full mutation sweep (`check-plan-code.py --mutate`) — each Task 6 mutation was run by hand instead.
- `test:integration` / `test:e2e` — not touched by this subject.
- The real `deadline_run` against a slow repository (the deadline path was driven by an injected `CannotRun`).

VERDICT: NOT CONVERGED
