# Architecture review 2026-12-26: the readers of the sweep's shard ceiling

Reviewed head: `5cd3cff0e` (branch `planning-shards-1071`, backlog #1071), armed by thrashing in rounds 2 and 3. This file is the only change. **[M]** = I ran it or quote the code. **[I]** = inferred.

## Conclusion

**Take the number out of `ci.yml`. Put `SHARD_CEILING = 120` in `scripts/check-plan-code.py`, the program the plan job
runs, and make `--plan-shards` a flag with no value. Then nothing in the workflow can disagree with the number, and
every check of "does the job use it" is deleted, not repaired. This is option (c), with (a) for the one remaining
shape rule. BLOCKERs: none.**

1. **The findings all come from one link that only exists because the number is in the workflow [M].** The ceiling
   is an env line; the plan command is a shell line; three readers must prove the second uses the first by matching
   text. Round 1 asked for the proof, round 2 found it too loose, round 3 found it too tight.
2. **A literal pin cannot converge [M].** I tried 11 harmless spellings of the committed workflow on both readers
   (`"${SHARD_CEILING}"`, `--plan-shards="$SHARD_CEILING"`, `--plan-out` first, a line continuation, two spaces, an
   inline comment on the ceiling, a quoted `'120'`, `${{steps…}}` without spaces, and round 3's two). **Both readers
   refused all 11.** One edit that doubles the count (`SHARD_CEILING=$((SHARD_CEILING * 2))` in the step) was
   **accepted by both, 120**. Each further round would trade one of these for another.
3. **The link is already measured at run time [M].** Each shard records `strategy.job-total` (`ci.yml` step env
   `SHARD_TOTAL`); `sweep-red-alert.py` requires every record's total to equal `PLANNED`, the plan's own `count`
   (its docstring, and the case "records of three shards beside a plan of 3…"). The plan never answers more than
   its ceiling (`planned_shards`: `most = min(ceiling, len(pool))`). So a matrix that is not the plan's list, a
   second dimension, or a plan job that prints another list is red on the run, wherever the record step runs.
4. **This is the third text reader of `ci.yml` to thrash on a link [M].** `sweep-red-alert.py`'s docstring records
   `ci_flaky_contract` (backlog #617, #629, three rounds, replaced by records); the 2026-12-01 review settled
   `ci_sweep_shape` (backlog #754) with a deletion and a stated bound. Same cure each time: stop proving the link.
5. **The number's reason to be in the workflow is gone [I].** Master's matrix is a written list; this branch computes it.

## The options

| | What it does to the stream | Verdict |
|---|---|---|
| (a) one reader, `ci-capacity.py` asks it | Removes round 2's drift between copies. `PLAN_ARG` stays, in one copy, with point 2's trade still open | Half. Used below for the matrix rule only |
| (b) exact whole-line pin, refusal names the line | Honest, and stops the argument by decree. Keeps 3 readers and 5 mutations; 11 of 11 harmless edits stay refused | Fallback if (c) is declined |
| (c) number where the job must use it | Deletes the link. Rounds 1, 2 (suffix) and 3 (order) have nothing left to be about | **Recommended** |
| (d) leave the code, state the bound | Round 3's two false refusals stand in `ci-capacity.py`, where master accepted the edit | No |

On (a)'s named costs [M]: loading `check-plan-code.py` by path takes 0.11 s and `sweep-costs.py` 0.11 s. The hook
never pays it: `table_drift`, the only caller of `ci_heavy_jobs`, is called only from `ci-capacity.py`'s self-test.

## The edits

**`.github/workflows/ci.yml`, job `mutation-sweep-plan`, step `plan`.** Delete the `SHARD_CEILING: 120` env line and
its two comment lines. The command ends `--plan-shards --plan-out "$GITHUB_OUTPUT"`. Fix the two comments that name
the line (above the step, and the one in `mutation-sweep-complete` near "`SHARD_CEILING`, in `mutation-sweep-plan`").

**`scripts/check-plan-code.py`.**
- Add `SHARD_CEILING = 120` beside `SHARD_TARGET_S` and `MATRIX_MOST`, carrying the "written here and nowhere else" note.
- Delete `SHARD_CEILING_LINE` and `sweep_ceiling`; the self-test's `_rn` is `SHARD_CEILING`.
- `--plan-shards`: `action="store_true"`. `plan_refusal`: `a.plan_shards != (a.plan_out is not None)` for "go
  together"; delete the `1..256` regex clause. `plan_main`: `ceiling = SHARD_CEILING`. `main`: `if a.plan_shards:`.
- Self-test: the fixture runs drop the number and set the module's `SHARD_CEILING` (4, and 3 for the push run)
  around the loop, as they already swap `EXPECTED_MUTATIONS`. Delete the runs `ceiling0`, `ceiling257`,
  `ceilingempty` and the case "the ceiling is written ONCE in ci.yml". Add one case: `1 <= SHARD_CEILING <= MATRIX_MOST`.

**`scripts/sweep-costs.py`.** Delete `shard_ceiling`, `_CEILING`, `PLAN_ARG`, `PLAN_LIST`, the plan-job clause of
`ci_sweep_shape`, and the cases for them (the odd ceilings, "answer alike", "does not size its list"). `fit` takes N
from `cpc.SHARD_CEILING`, refused unless a positive int, exactly as it already takes `SUITE_TIMEOUT_CEILING`.
`ci_sweep_shape` keeps `_SHARDS` and "the matrix holds `shard:` and nothing else": the one copy of the shape rule.

**`scripts/ci-capacity.py`.** Delete `sweep_ceiling`, `SWEEP_MATRIX`, `PLAN_ARG`, `PLAN_LIST` and their three cases.
`ci_heavy_jobs(ci_text, ceiling)` returns `halves + ceiling`; the self-test loads `check-plan-code.py` by path once
(as it loads `check-run-hook.py`) and passes `SHARD_CEILING`. Its docstring states the bound: the matrix shape is
`sweep-costs.ci_sweep_shape`'s rule, run in CI by `--fit`, and the run's records. The drift case that edits
`SHARD_CEILING: 120` to 121 in the workflow text passes 121 instead.

**Prototype [M]** (in memory, the seven `check-plan-code.py` edits above applied to the source text and executed; no
file changed): the full-sweep plan prints the same three output lines as today's `--plan-shards 120`, byte for byte
(`count=120`); with the module's `SHARD_CEILING` set to 7 it plans 7; `--plan-shards 200` is rc 2; either flag
without the other is rc 2. The plan takes 0.8 s over 10,898 mutations.

## What each finding becomes

| Finding | Under (c) |
|---|---|
| r1 Codex CX-2: the readers trust a number the job may not use | The job has no number to pass. The script that sizes the list owns it |
| r2 CX-1: a suffix after the quoted ceiling passed | No argument exists. `PLAN_ARG` is deleted |
| r2 CX-2: `ci-capacity.py` accepted a second matrix dimension | One copy of the rule (`ci_sweep_shape`, a backlog #754 rule, in CI). Also red at run time: job-total differs from `PLANNED` |
| r3 CX-1: an inline comment on `matrix:` refused by `ci-capacity.py` | `ci-capacity.py` reads no matrix: accepted. `sweep-costs.py` still refuses it, as `origin/master` does [M], under the 2026-12-01 contract |
| r3 CX-2: an option between the ceiling and `--plan-out` refused | No pin on the command. Accepted |

## Cost

- **Mutations: the count goes DOWN by 5** [M, counted in the manifests]. `ci-capacity.json` loses all three #1071
  entries (about 345 s of sweep at 115 s each). `sweep-costs.json` loses "#1071 r1: a plan job that does not size
  its list". `check-plan-code.json` loses "a second SHARD_CEILING line in ci.yml is ignored"; "the plan's ceiling
  has no upper bound" re-binds to the new static case or is deleted (then 6). None is added, so `sweep-growth.jsonl`
  needs no new line. Whether its earlier 150 s line may be reduced was not checked.
- **Cases:** `ci-capacity.py` 3 fewer (of 1129), `sweep-costs.py` about 3 fewer, `check-plan-code.py` 1 fewer and 1 added. Pinned suite counts move.
- **Files to register:** the three manifests and `scripts/mutations/expected_mutations.py`;
  `scripts/check-fixture-variation.py` (delete the `check-plan-code.py:sweep_ceiling.ci_text` entry; `ci_heavy_jobs`
  gains a parameter); `scripts/check-shipping-sets.py`, whose pinned reach gains the edge `ci-capacity.py` →
  `check-plan-code.py`. If that edge is unwanted, read the one line `SHARD_CEILING = N` from the script's text
  instead: no edge, one regex, no link to prove.
- **The loosening check will fire**, since refusals are deleted. The answer is point 3: the refusals guarded a link
  that no longer exists, and the run's records measure what they asserted.

## Bounds to state in the code

- A `batch/**` push skips the record step (`ci.yml`, the two `!startsWith(github.ref, 'refs/heads/batch/')`
  conditions), so there the matrix shape rests on `ci_sweep_shape` alone.

## What would show this wrong

1. A caller that needs the ceiling and cannot read a Python constant (an Actions expression, `max-parallel`). I
   found none: `grep SHARD_CEILING` over `scripts/`, `.github/` and `.claude/hooks` names only the files above [M].
2. A round after the change that carries a finding in `ci_sweep_shape`'s matrix rule caused by this change. Then
   the remaining reader goes too, and the records are the only check.
3. A run whose started shards differ from `PLANNED` and that ends green. That would falsify point 3, which the
   whole deletion rests on. I read the rule and its cases; I started no workflow.

## Not checked

- No self-test was run against the edited tree: the prototype covers `check-plan-code.py`'s plan path only. The
  `sweep-costs.py` and `ci-capacity.py` edits are outlines.
- `check-shipping-sets.py`'s reaction to the new edge, and whether an excluded governance script may reach a
  `ci-layer` component.
- GitHub's behaviour was not exercised. `CONTEXT.md` was not read; a `grep` of `docs/adr/` found no ADR on this component.
