Reviewed head: 034374f115b17ecd3bc98c69f0853bade67b84d1

# land-1210d, round 1, Claude half

Subject: the joined tree `git diff land-1210c...HEAD` (five merges: ade380893 fix-836, dfb399e60 fix-816/902,
2d5f9e8cf fix-929, fdad90811 fix-917/918, c094b5ee5 fix-924, then 034374f11 the backlog closures), and the merge
gate's 149 flagged lines against `origin/master` (c0407f502). This is a re-check: each branch was already reviewed to
convergence, so the question is what the JOINING broke. No High and no Medium finding, no BLOCKER. One Low finding,
and two Lows carried from land-1210c that the gate makes me answer again. None was caused by the joining.

The Codex half of this round filed `docs/reviews/codex/land-1210d-r1-codex.md`, which answered **no** flagged ids.
This file answers all 149; I did not edit the Codex file.

## Findings

### CL1-L1 (Low, not a BLOCKER, not caused by joining): `plan` no longer refuses when a local batch branch exists

- **Where:** `scripts/batch-ci.py` `plan` (master 977-980, the flagged ids 328fbcdfe207 and d0908b3439d1; also the
  removed clean-up at master 1038-1051).
- **Input (run):** `plan-probe/probe.py` in the scratch directory loads master's and HEAD's `batch-ci.py`, stubs `run`
  so `gh` returns one READY PR and `git rev-parse --verify refs/heads/batch/<name>` answers rc 0 (a local branch of
  the batch's name already exists), and stops the run at the first `git worktree` call.
- **Observed:**
  - master: `CANNOT RUN: the branch batch/20261211-0500 already exists here; wait a minute or delete it`.
  - HEAD: not refused; it reaches `git worktree add -q --detach` and never asks about `refs/heads/batch/*`.
- **Is it safe:** yes, by construction. HEAD never makes, moves or deletes a local `batch/` branch: the batch is built
  on a detached temporary worktree by `commit-tree` + `update-ref --no-deref HEAD`, and `--push` sends the tip with
  `--force-with-lease=refs/heads/<branch>:`, so a branch of that name already on GitHub is a CANNOT RUN (rc 2,
  reservation released). HEAD's self-test plants another session's local branch of the batch name and asserts it is
  untouched (X2-H2), that nine plans in one minute each end for their own reason, and that a second `plan --push` in
  the same minute is CANNOT RUN (CL-L2).
- **Requested by:** backlog #837 (✅), "plan no longer makes a local batch/ branch … so a failed send has no branch to
  leave behind". Backlog #836 asked for the `land` reservation renewal, not this.
- **Fix:** none needed; it is the intended loosening. The answers for both ids say `finding` because the refusal is
  really gone, even though a row asked for it.

### Carried from land-1210c (not new, not caused by joining)

- explainer-serve ids a178456bcaec and 2084ccd15b0d: the backlog #914 retry accepts our own server's identity answer
  after the old wall-clock deadline. This was answered `finding` in every land-1210c round. I answer the same way.
  The neighbouring lines 8b9a69e52a30 (`began`), 7b95b8aa2d37 (`answer = …`) and 2aa15d04fbc1 (`silent = …`) are the
  mechanics of that same retry, and the loosening is fully named by the two deadline lines, so they are `not a
  loosening`. The land-1210c reviewers split on these three.
- mkt_isolate id b84f461b0ce6: land-1210c CL1-L3 (an installed `*.dist-info` in the world root passes the measured
  boundary although master refused it). The file is unchanged since land-1210c; answered `finding`, Low, as there.

### Nits (no id)

- Backlog #929 is closed ✅ and its FAILS IF ("priced above 36 s") is met: `sweep-costs.json` prices
  check-explain-wave1 at 30 s. But its text still says "Fix (not tried)".
- `docs/backlog.md` row order still breaks at the end ("… 939, 9, 10, 11 …"). This is pre-existing and not made by
  034374f11, which only reorders #933-#939.

## The joins — what I checked and what held

- **Each code file at HEAD equals its single owner's tip.** batch-ci.py and goal-tree.py, plus their mutation
  manifests, equal fix-836 and fix-816. check-explain-wave1.py equals fix-929; its manifest equals land-1210c.
  check-selftest-counts.py and brief-compose.py equal fix-917. check-review-decision.py, check-decision-scheme.py and
  review-method.md equal fix-924.
- **check-merge-ready.py is the only code file two sides touched.** It is fix-924's version plus land-1210c's own
  change after e9fdbea1f (`ACCOUNTED_MENTIONS` 5 -> 6, and six PR-only steps in the self-test). The two hunks share no
  names, and the self-test passes 474.
- **decision-log.jsonl:**
  - 494 lines, all parse, no duplicate.
  - The union of every source is 496 lines. The 2 that are missing are land-1210c's stale rows with rounds_so_far 3
    and 4, carried by branches cut from intermediate land-1210c commits.
  - land-1210c's own tip keeps one row (rounds_so_far 5), so deleting those two is right. Kept, they would sit on one
    unit as repeated accrete rows, which the ladder (`route_next`, "ALREADY TRIED, so this is a RETRY") reads as a
    retried route.
  - Every branch's subject keeps its rows. `check-decision-scheme.py` rc 0, with warnings only.
- **sweep-growth.jsonl:** 201 lines, equal to the union, with nothing lost or duplicated.
- **sweep-costs.json:**
  - Every target equals the three-way merge of the five branches over land-1210c.
  - batch-ci 7.056/6.354/6.02 -> 10.767/9.696/9.186 (fix-836).
  - check-explain-wave1 62 -> 30 (fix-929; master 36).
  - check-review-decision 0.073 -> 2.573, and check-merge-ready 24.952 -> 27.652 (fix-924).
  - check-page-types 19.0, as land-1210c has it.
  - The `sources` set equals the expected 18, in a different order.
- **backlog.md:**
  - 889 rows, no duplicate id, and no row lost against any source.
  - Before 034374f11, every row equalled its three-way expectation. 034374f11 changes only #917, #918, #924 and #929
    to ✅, and moves #933-#939 into place.
- **The four closures are true:**
  - #917: `kill_group` returns whether the group was seen gone. PermissionError is handled, and the new
    `LeftRunning` reports "may still be running" as CANNOT RUN.
  - #918: `seed_source` names the bad newest page, and the bare-repo case runs outside the source-repo `if`.
  - #929: met at 30 s.
  - #924, item by item:
    - (1)/(2): `check-review-decision` derives a round's kind from `fixes_nontrivial`, `fixed` and moved files, and
      the cap counts bug hunts only.
    - (4): a BLOCKER in a re-check follows the BLOCKER rule (`round_blockers`).
    - (5): one rising series.
    - (6): `hidden_rounds` + `last_two_docs(left_out)` in check-merge-ready.
    - (7): `in_bug_hunts` and `_recheck_rounds` in check-decision-scheme, the median included.
    - (8): review-method §0 Q4b/Q4c. (3) The 60-line bound is stated there as a bound.
- **Cross-branch code interaction:**
  - None found. fix-924's round kind reads only review records.
  - fix-836 and fix-816 touch separate scripts. fix-917's `check-selftest-counts` change is local to its runner.
  - fix-929 changed only the cost of check-explain-wave1's self-test and its stand-in server's imports.
- **`check-review-decision.py --subject` per joined subject (informational):**
  - land-1210c: TREE (5 hunts). fix-924: TREE, cap reached, r4 0 findings. fix-917-918: TREE.
  - fix-836-batch-ci-lows-redesign: ROUND_OWED, because "r3 left a defect open (disposition 'filed')". Its r3 CL3-L1
    to L4 are Lows filed as backlog #933, which is in the tree. That matches the cap rule, so it is not a finding here.

## Flagged lines — how the NEW ones were decided

- **check-merge-ready 1938-2024 (50 ids):**
  - `thrash_gate`'s per-round checks moved verbatim into `strict_round`. A whitespace-stripped diff of master's loop
    body against `strict_round`'s body differs only in `try:`, and in `return {**r, "round": n}` or the unreadable
    dict in place of the assignment and `rounds.append`. No check was dropped.
  - The one new behaviour is `last_two_docs(..., left_out)`, which drops a round only if `hidden_rounds` names it:
    not a bug hunt, readable by `strict_round`, and with NO fix-induced finding.
  - Thrashing needs fix-induced findings in both rounds of the pair, so leaving out such a round can only turn a pair
    like (armed, clean) into an earlier one. That adds HOLDs and never removes one. An unreadable round is never left
    out. Not a loosening.
- **check-review-decision 79-80:** the loader now also drops a half-loaded `_crr` on failure. That is stricter.
  **1877:** the per-round print gains the round's kind. Neither is a loosening.
- **check-selftest-counts 56, 513-514, 519-520:** a timeout is still CANNOT RUN. Where master's `kill_group` could
  crash on PermissionError, it now raises `LeftRunning`, also CANNOT RUN, with a "may still be running" note. Stricter.
- **check-explain-wave1 483:** `fetch_stop_under_bad(ctx, wait=5.0)`. The gate's Target still uses the 5 s default;
  only a self-test case for a refusing `--stop` passes 0.2. **1118/1122:** the stand-in's start poll changes from
  100 x 0.05 s to 500 x 0.01 s, the same 5 s bound. **1960:** a self-test server string. None is a loosening.
- **brief-compose 4779-4782:** the same NOT RUN by name, through `fixture_git.is_source_repository`.
  **check-decision-scheme 2968:** a self-test corpus lambda gains `rechecks`. Neither is a loosening.
- **batch-ci:**
  - 1038-1051: master's local-branch clean-up and release. HEAD has no local branch to clean, and releases in
    `_release_at_exit` on any exception.
  - 1276/1351: `_refresh` now renews the reservation before the push. That is stricter, per #836.
  - 1365/1373: `_ask`'s refusals are now parametrised, with the same refusals.
  - 2224-2377: self-test harness.
  - Only 979-980 is a loosening (CL1-L1).
- **The 56 land-1210c ids** are in files unchanged since land-1210c. Their land-1210c answers stand, except the three
  `finding` answers above.

## Commands run

| Command | Result |
|---|---|
| `check-selftest-counts.py --only` the 8 changed scripts | rc 0, all 8 match: batch-ci 233, brief-compose 317, check-decision-scheme 282, check-explain-wave1 176, check-merge-ready 474, check-review-decision 274, check-selftest-counts 103, goal-tree 782 |
| anchor resolve, `expected_mutations` pins vs manifest lengths | resolve; pins equal |
| `sweep-costs.py --fit`; `check-sweep-growth.py` | FITS; OK |
| `check-decision-scheme.py` | rc 0, warnings only |
| per-ledger three-way comparisons (decision-log, sweep-growth, sweep-costs, backlog) against land-1210c and each branch tip | as above, no loss or duplicate |
| `check-merge-ready.py --flagged-block` | 149 ids, all answered below |
| `check-review-decision.py --subject` land-1210c / fix-924 / fix-917-918 / fix-836 | TREE / TREE / TREE / ROUND_OWED (Lows filed as #933) |
| `probe.py batch_master.py batch_head.py` (stubbed `plan`, local batch branch present) | master CANNOT RUN; HEAD proceeds to `worktree add --detach` |
| whitespace-stripped diff of master's `thrash_gate` loop body vs HEAD `strict_round` | only the try/return wrapping differs |

Not run, as the brief said: the mutation sweep and `check-guard-coverage.py`.

## Loosening answers
LOOSENING-CHECK 328fbcdfe207: finding: plan no longer refuses when a local branch of the batch's name exists (master: CANNOT RUN); intended by backlog #837, CL1-L1
LOOSENING-CHECK d0908b3439d1: finding: plan no longer refuses when a local branch of the batch's name exists (master: CANNOT RUN); intended by backlog #837, CL1-L1
LOOSENING-CHECK 9155d4ec6b6e: not a loosening
LOOSENING-CHECK b7ea075aea34: not a loosening
LOOSENING-CHECK 0ecf35f59ef1: not a loosening
LOOSENING-CHECK c41cbc175ad6: not a loosening
LOOSENING-CHECK 56a542430130: not a loosening
LOOSENING-CHECK 56c695ee186d: not a loosening
LOOSENING-CHECK 8b621981b7fa: not a loosening
LOOSENING-CHECK fb9296ae66c0: not a loosening
LOOSENING-CHECK 936169d7aac2: not a loosening
LOOSENING-CHECK 9d18f2b397a7: not a loosening
LOOSENING-CHECK d69642d2c12d: not a loosening
LOOSENING-CHECK d6d23b4dd873: not a loosening
LOOSENING-CHECK 22d947f6da22: not a loosening
LOOSENING-CHECK 8ee005f28c22: not a loosening
LOOSENING-CHECK 0d8806ba0e02: not a loosening
LOOSENING-CHECK a3d1e5e238db: not a loosening
LOOSENING-CHECK 92150e7dadfc: not a loosening
LOOSENING-CHECK a64bfd2e4b38: not a loosening
LOOSENING-CHECK 71fbcf613ca8: not a loosening
LOOSENING-CHECK 31c024d03e1f: not a loosening
LOOSENING-CHECK a90b4693f2cb: not a loosening
LOOSENING-CHECK 46902801b486: not a loosening
LOOSENING-CHECK 3d88b8ee4f84: not a loosening
LOOSENING-CHECK 0948cebf4c08: not a loosening
LOOSENING-CHECK 69b1456f8b74: not a loosening
LOOSENING-CHECK 2d3b5fd83e12: not a loosening
LOOSENING-CHECK 69f548ea3797: not a loosening
LOOSENING-CHECK 70c62b6bd5ed: not a loosening
LOOSENING-CHECK 08af6dd5797d: not a loosening
LOOSENING-CHECK 2c6140bd11ed: not a loosening
LOOSENING-CHECK 710153e6d071: not a loosening
LOOSENING-CHECK d2f3d794ba83: not a loosening
LOOSENING-CHECK 4edff20cde59: not a loosening
LOOSENING-CHECK 8b9a269aec8f: not a loosening
LOOSENING-CHECK c05abe7c5fd1: not a loosening
LOOSENING-CHECK 4530c4de920a: not a loosening
LOOSENING-CHECK aab544d46eff: not a loosening
LOOSENING-CHECK b25ac3356b45: not a loosening
LOOSENING-CHECK 6aceefee1ffc: not a loosening
LOOSENING-CHECK e3a500d3caf8: not a loosening
LOOSENING-CHECK 42a54197537c: not a loosening
LOOSENING-CHECK 30e7ce5e23bf: not a loosening
LOOSENING-CHECK e08221a77eb7: not a loosening
LOOSENING-CHECK e83c2f21b281: not a loosening
LOOSENING-CHECK 6414d2c20a3b: not a loosening
LOOSENING-CHECK 130a6b31c135: not a loosening
LOOSENING-CHECK d4d9a231729a: not a loosening
LOOSENING-CHECK 8bc09b85bc1a: not a loosening
LOOSENING-CHECK 7ba89b7ce3d6: not a loosening
LOOSENING-CHECK ad0302c5ca59: not a loosening
LOOSENING-CHECK 5f28e9872c29: not a loosening
LOOSENING-CHECK 5313ab6cb322: not a loosening
LOOSENING-CHECK 1c0ee5d57ee7: not a loosening
LOOSENING-CHECK 294a7851e4f3: not a loosening
LOOSENING-CHECK b0ebfc09d31c: not a loosening
LOOSENING-CHECK 7a6d41728f5d: not a loosening
LOOSENING-CHECK fa6b4fa144e3: not a loosening
LOOSENING-CHECK 9b2be04ebf84: not a loosening
LOOSENING-CHECK 86d7ea84f9e9: not a loosening
LOOSENING-CHECK 539e6db50b8e: not a loosening
LOOSENING-CHECK 7bf941a64cff: not a loosening
LOOSENING-CHECK 8b6e929c5062: not a loosening
LOOSENING-CHECK 848965d6c9e5: not a loosening
LOOSENING-CHECK dc98cd6b7043: not a loosening
LOOSENING-CHECK a60941c43ba6: not a loosening
LOOSENING-CHECK 618d8441dbef: not a loosening
LOOSENING-CHECK 779f87a6357f: not a loosening
LOOSENING-CHECK 275d8a1ee51e: not a loosening
LOOSENING-CHECK f68171d88564: not a loosening
LOOSENING-CHECK dbc568e10ff0: not a loosening
LOOSENING-CHECK 3e7878c75ec8: not a loosening
LOOSENING-CHECK 40b39c08f32b: not a loosening
LOOSENING-CHECK 7a2cb6c2e2a1: not a loosening
LOOSENING-CHECK 352b1d3be1f0: not a loosening
LOOSENING-CHECK 5f9c959e461e: not a loosening
LOOSENING-CHECK 21b4f82ab1e9: not a loosening
LOOSENING-CHECK b39335b4e409: not a loosening
LOOSENING-CHECK e6b130dcea74: not a loosening
LOOSENING-CHECK b81298907872: not a loosening
LOOSENING-CHECK 90ff1c609638: not a loosening
LOOSENING-CHECK ff0cfbffe0fd: not a loosening
LOOSENING-CHECK 2549f59673bc: not a loosening
LOOSENING-CHECK 713f8ba2c39f: not a loosening
LOOSENING-CHECK 6aa13ba62037: not a loosening
LOOSENING-CHECK ab64355fb90d: not a loosening
LOOSENING-CHECK ddc3bab84a21: not a loosening
LOOSENING-CHECK f9677055b604: not a loosening
LOOSENING-CHECK db61ff42082e: not a loosening
LOOSENING-CHECK 7abc7d366acc: not a loosening
LOOSENING-CHECK 59686ee3b1a9: not a loosening
LOOSENING-CHECK 67bfbc524cf0: not a loosening
LOOSENING-CHECK 338e83cca2ed: not a loosening
LOOSENING-CHECK 6b172572ea49: not a loosening
LOOSENING-CHECK 6b1779174b3e: not a loosening
LOOSENING-CHECK fcb4a6237095: not a loosening
LOOSENING-CHECK 6622a7e963b7: not a loosening
LOOSENING-CHECK 67d8eefa80c1: not a loosening
LOOSENING-CHECK c5042e378922: not a loosening
LOOSENING-CHECK 935d7b887b81: not a loosening
LOOSENING-CHECK bcee5ee0e3bb: not a loosening
LOOSENING-CHECK 30368e27af1a: not a loosening
LOOSENING-CHECK 59a65ed97834: not a loosening
LOOSENING-CHECK b221af20679c: not a loosening
LOOSENING-CHECK b4150cf4ea2d: not a loosening
LOOSENING-CHECK 2cc4712ec19a: not a loosening
LOOSENING-CHECK 3f4645ce7df5: not a loosening
LOOSENING-CHECK 6414dce13074: not a loosening
LOOSENING-CHECK c3facdd688b1: not a loosening
LOOSENING-CHECK 30f34806ee7f: not a loosening
LOOSENING-CHECK 5a3131553b32: not a loosening
LOOSENING-CHECK 6c547e42750f: not a loosening
LOOSENING-CHECK 168e2ea0850e: not a loosening
LOOSENING-CHECK 8b9a69e52a30: not a loosening
LOOSENING-CHECK a178456bcaec: finding: after a silent identity try outlasts the old wall-clock deadline, a later answer from our own server is accepted where master gave up; intended by backlog #914
LOOSENING-CHECK 7b95b8aa2d37: not a loosening
LOOSENING-CHECK 2aa15d04fbc1: not a loosening
LOOSENING-CHECK 2084ccd15b0d: finding: after a silent identity try outlasts the old wall-clock deadline, a later answer from our own server is accepted where master gave up; intended by backlog #914
LOOSENING-CHECK e91306cc57c5: not a loosening
LOOSENING-CHECK cc5153891081: not a loosening
LOOSENING-CHECK 720aff601057: not a loosening
LOOSENING-CHECK f5ec88cd3b25: not a loosening
LOOSENING-CHECK ca35bba72531: not a loosening
LOOSENING-CHECK 681cce7bebdd: not a loosening
LOOSENING-CHECK 05901d760727: not a loosening
LOOSENING-CHECK aeaf002f9311: not a loosening
LOOSENING-CHECK b656c159019c: not a loosening
LOOSENING-CHECK b6e291fe7751: not a loosening
LOOSENING-CHECK 34ac488aa891: not a loosening
LOOSENING-CHECK b7a5e5f3e167: not a loosening
LOOSENING-CHECK cd5fc684658e: not a loosening
LOOSENING-CHECK bff4bb2e719a: not a loosening
LOOSENING-CHECK 2e105314c1ac: not a loosening
LOOSENING-CHECK b84f461b0ce6: finding: an installed distribution in the world root passes the measured boundary although master refused it (land-1210c CL1-L3, carried unchanged)
LOOSENING-CHECK 9eed7ee6ee3d: not a loosening
LOOSENING-CHECK 674a7ce78708: not a loosening
LOOSENING-CHECK edc3c79675c3: not a loosening
LOOSENING-CHECK f8e6bf87b21a: not a loosening
LOOSENING-CHECK c30c45a5cd2a: not a loosening
LOOSENING-CHECK 75cb24487c5b: not a loosening
LOOSENING-CHECK b828a7d37a57: not a loosening
LOOSENING-CHECK 886f4e5efc85: not a loosening
LOOSENING-CHECK ac58c1c933d1: not a loosening
LOOSENING-CHECK d79a9d257dbd: not a loosening
LOOSENING-CHECK ed4b27352e99: not a loosening
LOOSENING-CHECK 1799fddf7180: not a loosening
LOOSENING-CHECK 40fbd120dfd2: not a loosening
LOOSENING-CHECK 3b063e4fa910: not a loosening
VERDICT: CONVERGED
