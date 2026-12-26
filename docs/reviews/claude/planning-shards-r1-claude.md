Reviewed head: d25858693daa4d5edcf4f40084f761f4c1ae6d02

# Planning job for the sweep's shard list (backlog #1071), round 1, Claude half

Two findings, both MINOR. No BLOCKER, no MAJOR. The Codex half was in the tree and was not read.

## Findings

### CL-1 · MINOR (G) · `scripts/sweep-costs.py`, `fit` docstring

**Claim in the code:** "A pull request cuts its selection into the same N, which is at most as heavy in total but is not
proven at most as heavy per shard."

**What is true:** since this change a pull request does not cut into the same N. `planned_shards` gives it at most N, and
the docstring of `ci_sweep_shape` in the same file says so. It matters because this is the stated bound of `--fit`: with
fewer shards the "not proven per shard" part now rests on `planned_shards`' limit, not on N being equal. On the committed
manifest and table, 94 of the 126 single-target selections plan 1 shard, not 120.

**Fix:** say that a pull request runs at most N shards, sized by `planned_shards` so that the predicted slowest is within
`SHARD_TARGET_S` or that selection's own slowest at N, and that `--fit` does not price it.

### CL-2 · MINOR (D) · `scripts/ci-durations.py`, group row `mutation-sweep [slowest shard]` (file not in the diff)

**Claim in the code:** the docstring calls the group row "the comparable one" between pull requests, and `is_rise` counts a
week's median 25% or more above the week before as a RISE, exit 1.

**What is true:** the plan lengthens a small pull request's slowest shard on purpose, up to about 600 s. On the committed
table a sampled selection of 3 targets goes from about 194 s predicted at 120 shards to 577 s at 8. So the week after this
lands can report a RISE that is the design and not a slowdown. This is by reasoning from the predicted times: the script
was not run on real rows (that needs the network). It is run by hand and blocks nothing.

**Fix:** one sentence in that docstring naming backlog #1071 and its merge date: the group row before and after it is not
comparable.

## Held

**A. No green or skipped aggregate with a selected mutation unrun.**
- ci.yml was parsed with js-yaml. `mutation-sweep-complete` needs both jobs and runs under `always()` on every event except
  a push to master. It requires the matrix result to be `success` and `PLANNED` to be a plain positive number.
- Plan job failed, cancelled or skipped: the matrix is skipped, so the aggregate is red. One shard skipped or cancelled:
  the matrix result is not `success`.
- `sweep-red-alert.check_records`, called directly for N = 1, 17, 60 and 120: complete records give no problem; the last
  record missing, a plan of N+1, and an empty plan each give a problem.
- An empty `pool` is refused by the shard (`plan_refusal`), another pool by the digest check, both rc 2 before measuring.
- An empty selection plans one shard, which writes its record and says "nothing to do" (by reading, and a suite case).
- Re-run of failed jobs only (by reading): the plan's outputs stay, records are uploaded with `overwrite: true` under a
  name per index, `github.sha` is the same merge commit, so its merge base with a base branch that moved on is unchanged.

**B. One selection, one pool.**
- Plan and shard both call `select_pool`; the changed-files step is one YAML node (js-yaml returns the same object).
- 6,000 random pools and tables (unpriced targets, zero costs, ceilings 1 to 14): the N parts together are exactly the pool,
  and none is empty. The same holds for each of the 126 real single-target pools.
- Bound, not a finding: the digest covers the pool's entries, not the cost table or the partition code. A difference there
  would not be refused. Both jobs check out one commit, so no path to such a difference was found.

**C. ci.yml.** It parses, the alias resolves, the matrix reads `fromJSON` of the plan's list, and the two sweep jobs have the
same `if:`. The plan job adds no concurrency group. The dispatch keeps `max-parallel` 12 and 140 minutes; other events 256
and 70. The plan's search took 3.1 s at most, against a 10 minute limit.

**D. Readers of the count.**
- `sweep-costs.py` takes a run's total from its logs and refuses a pull request's run, so old 120-shard and new full runs
  both read (by reading). `ci-capacity.py` counts the ceiling (122 jobs), so it can only over-count a small pull request.
- `check-merge-ready.py`'s changes are counts of `ci.yml` expressions; its suite passes on them. `batch-ci.py` puts the plan
  job in the sweep family, so a red plan is "no verdict, run again", as ci.yml says (by reading).
- The sweep rows of `docs/dev-process.md` and `docs/process-checklists.md` state no shard count. `tests/` has no reader.

**E. `planned_shards`.** The 6,000 random cases were compared with an exhaustive search: always the smallest N within the
limit, 1 <= N <= min(ceiling, pool). 2,974 of them were below the ceiling and 1,513 had a slowest shard over 600 s at the
ceiling. No division by zero: the target is at least 600,000 ms. Real table: a full sweep gives 120, all files selected as
a pull request gives 119, single targets 1 to 99. A missing table or one under the coverage floor gives the ceiling.

**F. Mutations and cases.** All 21 mutations named "backlog #1071" were applied by hand, each to one script in a temporary
folder (13 in check-plan-code, 4 in sweep-red-alert, 2 in ci-capacity, 1 in gates-for-pr, and the sweep-costs one, where the
re-bound ceiling mutation was run too). Every one went red and its named case was among the red ones. The seven exemptions
in `check-fixture-variation.py` match the call sites.

**G. Prose.** Apart from CL-1, the text read describes the 600 s rule. No trace of the earlier rule was found.

Self-tests run on the unchanged tree, all rc 0: check-plan-code 728/728, sweep-red-alert 61/61, gates-for-pr 108/108,
sweep-costs 69/69, check-merge-ready 474/474, check-fixture-variation 87/87. `sweep-costs.py --fit` fits both events.

## Not checked

- **Only a real run can show:** that GitHub accepts the anchor and alias, builds the matrix from the output, fails the sweep
  on an empty or malformed list, keeps the plan's outputs on a partial re-run, and lays out a single downloaded artifact as
  expected (`read_records` searches at any depth, so either layout reads).
- **The other re-bound older mutations** (manifest entries whose anchor or `expect` moved) were read, not run.
- **`ci-capacity.py --self-test` on the unchanged tree** was not run; its two mutants were.
- **`batch-ci.py --self-test`** did not finish within 80 s and was not re-run.
- **Whether a smaller N is faster in wall time** is left to the first real run, as the brief says.

The verdict rests on there being no BLOCKER or MAJOR; both MINORs are text fixes.

VERDICT: CONVERGED
