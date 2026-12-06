Reviewed head: e2dd5a2dfc49bb42302ad57e1f267c75fbfc6f50

# backlog #811 S1 Task 7 (`batch-ci.py` asks for itself), round 1, Claude half

Subject: `git diff 4b827f93..e2dd5a2d` (scripts/batch-ci.py, `parse_args` in scripts/ci-capacity.py, the
batch-ci manifest, the pins, the sweep price, check-shipping-sets' edge pin). Spec: the plan's `## Task 7`, rows 1-13
and its manifest table. Every probe ran against e2dd5a2d, outside the repository (scratchpad), with injected `run`
fakes, the REAL gate under a PATH shim `gh`, or scratch clones. No real `gh`, no remote, no commit.

The core contract holds under probe: the ask precedes the batch push and the first merge; a refusal (rc 1) or
CANNOT RUN (rc 2, or any other rc) pushes and merges nothing; every `land` exit with no refresh push releases
the printed id exactly once (STOP, CannotRun, an unexpected KeyError, a FAILED refresh push), and a successful
refresh push binds the right branch and the pushed sha and never also releases. No BLOCKER. Two MEDIUM: one is a
reachable 10-minute self-block, the other a fail-silent parse.

## Findings

### M1 (MEDIUM): a batch push that fails after the gate admitted it holds its reservation to the TTL, and at limit 1 it refuses every heavy start, the retry included, for up to 600 s

- **Where:** scripts/batch-ci.py `plan`, `admitted, _ = _ask(...)` then `_git(run, root, "push", ...)`. The id is
  thrown away (`_`), so no path can release it.
- **Evidence (real gate, probe `real.py` cases 5-6):** an admitted `--ask batch --branch batch/x --sha aaaa…`
  wrote reservation `36111cb309918a74` (held by `batch-ci`, kind `batch`, branch `batch/x`). It ends only when a
  run for `batch/x`@`aaaa…` appears, which never happens if the push failed. The NEXT ask, on an EMPTY CI, was
  refused: `STOP — CI capacity: CI capacity: REFUSED — 1 of 1 heavy runs in flight: reservation 36111cb309918a74
  held by batch-ci (batch), 0s old: release it with python3 scripts/ci-capacity.py --release 36111cb309918a74 …`.
  `scripts/ci-capacity.json` has `heavy_runs_in_flight.limit` = 1 and `RESERVATION_TTL_S` = 600.
- **Plan or defect?** The plan does not specify this case: Task 7 "Produces: two call sites and one release" (the
  release is `land`'s). So the builder's "it expires" is within the plan's wording. It still contradicts the
  gate's own policy for a single start that failed. The hook releases a failed start's reservation through
  `--fail-hook` (P15, ci-capacity.py docstring). Only a COMPOUND command, or a call that fires no Post event, is
  left to the TTL. A failed `git push` here is a single start that failed, and batch-ci sees the failure.
  Reachable whenever the push fails: auth, network, or a hook-refused push.
- **Fix:** keep the id (`admitted, rid = _ask(...)`). Wrap the push: on `CannotRun`, `_settle(... "--release",
  rid)` when `rid` is set, then re-raise. Add a case ("a batch push that fails after an admit releases the id the ask
  printed, once") and a mutation that removes that release.

### M2 (MEDIUM): the id parse fails silently, and no case puts the REAL gate's id output through `land`'s release or bind

- **Where:** scripts/batch-ci.py `_ask`: `ids = [x for x in said if GATE_ID.fullmatch(x)]` … `return True,
  (ids[-1] if ids else None)`. `land` then skips both release and bind when `rid` is None.
- **Evidence (probe `probe.py`):** rc 0 with output `CI capacity: light runs: none` and no id line returns
  `rc=1 gates=[['--ask','land',…]]`. The landing proceeds; no release, no bind, no warning. The same happens with
  `CI capacity: admitted, id abcdef0123456789` (the id inside a line). Silence is right only when the override
  admitted a CANNOT RUN and wrote nothing, and that case prints its own line (`ci-capacity: admitted because
  ALLOW_CI_OVER_CAPACITY=1 was used; no reservation was written`). An admit with no parseable id is treated the
  same way.
- **Composition gap, measured:** in a scratch clone I changed the gate's id print (`out(i)` →
  `out(f"reservation id: {i}")`, ci-capacity.py:2456). `batch-ci.py --self-test` stayed **201/201, rc 0**. Row 12
  composes the real gate only for `plan`, which discards the id. Every release and bind case runs on the fake's
  ids. ci-capacity's own suite does red (679/681), so the producer side is pinned. The consumer's dependence on
  the format is not.
- **Fix:** in `_ask`, when rc is 0, no id parsed, and the override's "no reservation was written" line is absent,
  print a `⚠` line naming the leak, or raise CannotRun before anything is merged. Add a row-12-style case that
  runs `land --land` through the REAL gate and asserts the reservation file is empty after the release.

### L1 (LOW): a usage error from the gate (rc 1) is reported as a capacity refusal

`_ask` reads every rc 1 as a refusal. Probe: a gate answering `usage: ci-capacity.py --ask <kind> ...` with rc 1
printed `STOP — CI capacity: usage: ci-capacity.py --ask <kind> .... Nothing pushed, nothing merged.` Row 10
(parse_args over every argv built) makes this unlikely, but a drift would read as "CI is busy". Fix: a rc 1 whose
text starts with `usage:` → CannotRun naming a caller bug.

### L2 (LOW): the STOP line doubles its prefix and its full stop

Real gate, probe case 2: `STOP — CI capacity: CI capacity: REFUSED — … to start it anyway.. Nothing pushed,
nothing merged.` Fix: strip a leading `CI capacity:` and a trailing `.` from the gate's text before wrapping it.

### L3 (LOW, bound, plan-decided): the land admission can expire mid-landing, so the refresh push goes out unguarded

The plan says `_refresh` is covered by the ask at the start of `land`, and that ask is not repeated. But a
reservation lives `RESERVATION_TTL_S` = 600 s. `land` runs check-merge-ready once per member with
`READY_TIMEOUT` = 600 s, plus the merge and the mergeability polls. A landing of several members can outlive its
admission. The refresh push then goes out with no live reservation, and `--bind` fails with only the `⚠` line
(probe "release fails rc1" shows that path). Fix, or file it: re-ask before the refresh when more than the TTL has
passed since the admission, or state the bound in the plan's *Bounds* section.

### L4 (LOW, unreachable today): two ids in one admit release only the last

Probe "two ids": `--release bbbbbbbbbbbbbbbb` only. One `--ask` is one start, so one id, today. If that changes,
the other reservation is left to the TTL. Fix: require exactly one id, or release all of them.

### L5 (LOW, cosmetic): scripts/check-shipping-sets.py:3020 lost a space

`tracked_py =[f for f in tracked(REPO) if f.endswith(".py")]`. No anchor names it (grep of scripts/mutations/: 0).

## Probe table

| # | Probe (input) | Observed | Verdict |
|---|---|---|---|
| 1 | `land` admitted; steps return a STOP (rc 1) | `--ask land --holder batch-ci-land:<b>`, then `--release abcdef0123456789`, once | holds |
| 2 | `land` admitted; steps raise CannotRun / KeyError | release once each, then the exception propagates | holds |
| 3 | `land` admitted; the refresh pushes (real `_refresh`, push OK) | `--bind <id> --branch pr2 --sha <pushed c>`; no release; rc 1 REFRESHED | holds |
| 4 | `land` admitted; the refresh push FAILS (`_git push` raises) | bind not called; `--release <id>` once; CannotRun propagates | holds |
| 5 | bind, then a crash | bind only, no release (no double settle) | holds |
| 6 | ask rc 1 | `STOP — CI capacity: …`; no further gate call; rc 1 | holds (L1, L2 on its text) |
| 7 | ask rc 2 / rc 3 | CannotRun `the CI capacity gate could not decide (rc N)` | holds |
| 8 | override-admitted CANNOT RUN (no id) | rc proceeds, no release; lines echoed | holds |
| 9 | rc 0, no id line / id inside a line | proceeds, no release, no warning | **M2** |
| 10 | two id lines | releases the last only | L4 |
| 11 | release answers rc 1 | `⚠ CI capacity: --release <id> failed (rc 1) …`, not fatal | holds |
| 12 | REAL gate, empty CI: `_ask land` + `_settle --release` | id `f8ef4df4a1e5fcf4` parsed; reservation file `[]` after | holds |
| 13 | REAL gate, one heavy run in flight | STOP (rc 1 path) | holds |
| 14 | REAL gate, gh shim exits 1 | CannotRun, rc 2 text | holds |
| 15 | same + `ALLOW_CI_OVER_CAPACITY=1` in the parent's ENV only (P1) | the child admits: `admitted because ALLOW_CI_OVER_CAPACITY=1 was used; no reservation was written` | holds |
| 16 | REAL gate busy + override in ENV | admitted over the limit, id `36111cb309918a74` written | holds |
| 17 | after 16 (a batch push that then failed), the next ask on an EMPTY CI | REFUSED by the ghost reservation | **M1** |
| 18 | `_gate(root)` with the process cwd elsewhere | `<root>/scripts/ci-capacity.py` | holds |
| 19 | old inline grammar vs `parse_args`, 84,000 random argvs over the 3 modes | 0 differ; `parse_args([])`, `parse_args(['--repair'])` both None | pure move |
| 20 | the gate prints `reservation id: <hex>` (scratch clone) | batch-ci 201/201 green; ci-capacity 679/681 | **M2** (consumer unpinned) |
| 21 | import-edge set at 4b827f93 vs e2dd5a2d (`exec_edges` over each tree's tracked .py) | 387 / 41d0a631eeccfabb → 388 / 291db4d3effb3c8a; the diff is exactly `scripts/batch-ci.py -> scripts/ci-capacity.py` | holds |
| 22 | price arithmetic | 5.354·1.162=6.221, 4.821·1.162=5.602, 4.568·1.162=5.308; 14·5.308 + 106·0.740 + 11.823 − 10.175 = 154.40 → 155; 57.78/49.73 = 1.1619 | holds |
| 23 | 14 new batch-ci mutations (#106-#119), each applied alone in a scratch clone at e2dd5a2d | every one rc 1, and its named `expect` case is among the `[FAIL]` lines | all killed by their named case |
| 24 | the moved `--run-id` mutation (ci-capacity.json #217, `str.isdigit`) | rc 1, `[FAIL] T4 fold B1: a --run-id of a non-ASCII digit is a usage error…`, 680/681 | killed by its named case |
| 25 | every `edits` anchor in scripts/mutations/*.json | 7825 checked, 0 not exactly once | holds |

Plan ordering (row 1), dry runs (rows 3 and 9), the branch cleanup after a refusal, and the flag-complete run
(row 11) were not re-probed outside the suite. The suite's own cases cover them, and mutations #106-#108 and #116
proved those cases can fail. The refused/undecided `plan` path was read: `git branch -D` runs before the re-raise,
and the push comes after the `if not admitted` return.

## Commands and rc

| Command | rc | Output |
|---|---|---|
| `python3 scripts/batch-ci.py --self-test` | 0 | 201/201 |
| `python3 scripts/ci-capacity.py --self-test` | 0 | 681/681 |
| `python3 scripts/check-selftest-counts.py --only scripts/batch-ci.py` | 0 | 1 of 102 pinned verified (batch-ci.py) |
| `python3 scripts/check-fixture-variation.py` | 0 | OK, 2939 params / 119 files |
| `python3 scripts/sweep-costs.py --fit` | 0 | 62 shards; FITS schedule 7660/7680 s (0% spare), other 3860/4080 s |
| probe.py (fakes, `land` exit paths, id parse) | 0 | table rows 1-11 |
| real.py (REAL gate, PATH-shim gh, temp git repo) | 0 | rows 12-18 |
| diffparse.py | 0 | row 19 |
| edge-set diff | 1 (diff found exactly one line) | row 21 |
| mut.py × 15 (5 clones in parallel, then the ci-capacity one alone) | each mutant rc 1 | rows 23-24 |
| anchors | 0 | row 25 |

## NOT RUN

- The full `check-plan-code.py --mutate . --only scripts/batch-ci.py` sweep (120 mutations × ~60 s). Only the 14 new
  mutations and the moved one were applied, by hand.
- `check-shipping-sets.py --self-test` as a whole. Its edge pin was re-derived independently (row 21) instead.
- Any real `gh`, real remote, or GitHub run. By the brief.
- The hook path end to end (Task 3 row 30, "a batch-ci.py invocation is no start"). I relied on ci-capacity's
  passing row-30 cases (`row 30: batch-ci.py plan --push has no trigger`, `…land feat has no trigger`) and did not
  re-probe it.

VERDICT: NOT CONVERGED
