Reviewed head: 4df7bb0d38e6a9041b57d65cdc044527fd0738d2

# Round 2 — `fix-795-rr-fallback` — Claude half (Codex: REVIEW GAP: codex — alternation)

Subject: the round 1 fold, `git diff fd9f02d4..4df7bb0d` (base of the branch 2734ac8d). Mandate: try to REFUTE the fold.
Scratch: `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r795cl2`.

## 1. Is the retired mutant truly equivalent? Not refuted.

The mutant replaced `sweep_plan(root, muts, select, shard[1])[0]` with `load_sweep_costs(root)[0]` at `scripts/check-plan-code.py:2631`.
I read the chain line by line:

- `sweep_plan` (:1934) returns `sweep_costs_for(root, sweep_pool(muts, select), total)`.
- `sweep_costs_for` (:1909) calls `load_sweep_costs(root)`. When `costs is None` it returns `(None, why)`, and `[0]` is `None` in both versions.
  Otherwise it returns `(costs, cost_coverage(...))`, and `[0]` is the same `costs` object that `load_sweep_costs` returned. Each version reads the file once.
- **The exception path.** The original code also runs `sweep_pool` and `cost_coverage`, and the mutant runs neither. Those functions read only `m["file"]`, `len(muts)` and
  `costs["targets"]`. `costs["targets"]` is always present in a parsed table (`parse_sweep_costs`). Every `m` that reaches :2631 came through `load_manifests`, which
  admits an entry only when `e.get("file") == target`, a string (:1691). Any drift returns at :2618, before this line. So no input raises in one version and not in the other. `total` is not read (:1919).
- **Empirical check.** I applied the retired mutant to a scratch copy (`c-retired`). `check-plan-code.py --self-test` gave **607/607, rc 0**, so it survives the whole suite, which fits an equivalent mutant.

**Recording.** The fold records the retirement the way backlog #649's precedent (dc0d1e8a, PR #684) does. The `EXPECTED_MUTATIONS` pin moves 418 → 417 with a comment that names the mutation, why it is equivalent and the probe evidence. The commit says so too.
There is no separate registry of retired mutations in the repository. `grep` finds only comments in `expected_mutations.py`, so nothing else was owed. The manifest has 417 entries, which matches the pin.

## 2. Expects name existing cases. Not refuted.

`python3 -I scratchpad/f795/expects.py <repo> scripts/mutations/check-plan-code.json scripts/mutations/sweep-costs.json` reported
**546 expect names checked, 0 name no case** (rc 0).

**Is the check vacuous?** No. As a control I ran it against the PRE-fold manifest (`fd9f02d4:scripts/mutations/check-plan-code.json`) with the head code. It reports
**468 checked, 4 name no case**, and those four are exactly the retired entry plus the three expects the fold re-pointed. So the checker sees a stale expect.

## 3. Wording claims only what the code computes. Not refuted (one LOW).

- **The PARTITION line (:2126-2130).** The line says that a table under the floor is still cut by the table and not sent to round-robin. That is true: `sweep_costs_for` returns `(costs, why)`, and both `mutate_delivered` (:2631) and `main` (:10071)
  cut by `costs`. The false claim "round-robin no longer fits the budget at this size" is gone. The #649 case now asserts the WHOLE line with `==`, so if that claim came back the case would go red.
- **The `cost_coverage` docstring (:1883-1888).** It says the floor "governs only the loud warning (`partition_line`, `main`) and `sweep-costs.py --fit`". I grepped every caller of
  `cost_coverage`, `sweep_costs_for` and `sweep_plan` outside the self-test: `mutate_delivered` (reads `[0]` only), `main` (:10071, the line plus the warning and annotation),
  `sweep-costs.py:299` (`shard_holding`, reads `[0]` only) and `sweep-costs.py:621` (`--fit`, refuses on `why`). `check-sweep-growth.py` uses
  `load_sweep_costs` and `shard_estimate`, never the floor, so dropping it from the list is correct. The claim holds.
- **The `sweep-costs.py` module docstring (:10-14).** It matches the code at :621-624.
- **The L3 case (:7743-7780).** It computes the drop: it removes the largest targets by entry count, largest first, until `cost_coverage` refuses. It reads N from the single `shard: [...]` line in ci.yml
  (:1582, max 66) and asserts that the line occurs exactly once. If ci.yml changes shape the case fails loudly instead of silently using N=1.
  **Can it fail?** Yes. I made two scratch breaks:
  `l3drop` inverts the stop condition, so nothing is dropped and the table is not under the floor. The case goes red: 606/607, and the one red case is the named L3 case.
  `m795a` is the manifest's own mutation. The case goes red with `got (1, True, True, False, False, False)`.

## 4. Hand-applied mutations. Each one turns its named case red.

Each was applied with `git archive HEAD` into its own copy, `node_modules` linked in, the anchor asserted to occur exactly once, and then the full `--self-test` run:

| Mutation | Result | Named case red? |
|---|---|---|
| backlog #649: the refusal text says 'manifest entries' again | 602/607 rc 1 | yes (#649 coverage-refusal case) |
| backlog #795: a table under the floor sends the run to round-robin again | 601/607 rc 1 | yes (#795 COMMITTED-manifest case) |
| backlog #795: the PARTITION line says nothing of the floor | 605/607 rc 1 | yes (#649 coverage-refusal case) |
| my choice: the L3 drop loop's stop condition inverted (`l3drop`) | 606/607 rc 1 | yes (#795 COMMITTED-manifest case) |
| control: the RETIRED mutant | 607/607 rc 0 | n/a, survives as an equivalent mutant should |

## 5. Gates (all run in the worktree at 4df7bb0d)

| Gate | Result |
|---|---|
| `check-plan-code.py --self-test` | 607/607 passed, rc 0 |
| `sweep-costs.py --self-test` | 66/66 passed, rc 0 |
| `check-sweep-growth.py --base 2734ac8d` | OK, growth 30.8 s within the 47 s allowance, rc 0 |
| `check-reference-namespace.py --base 2734ac8d` | OK, rc 0 |
| `check-docs.py` | Documentation integrity OK, rc 0 |
| `check-ratchet-contract.py` | ratchet contract OK, rc 0 |
| `gen-backlog-page.py --self-test` | 253/253, rc 0 |
| every edit anchor in `check-plan-code.json` + `sweep-costs.json` | 497 anchors, each occurs exactly once |

## Findings

- **R2-CL-L1 (LOW), caused by round 1's fold.** `scripts/check-plan-code.py:7746` (the L3 case's comment) says "`goal-tree.py` 701 of 8,050". At this head `load_manifests` returns **8,049**
  entries (`goal-tree.py` 701, the largest). The 8,050 figure was taken before the same fold retired one mutation, and the comment names no SHA for it. The nearby
  "8,046 entries … at 2734ac8d" is pinned and fine. Repro: load the manifests at 4df7bb0d and count the entries. Fix: say "701 of 8,049 at 4df7bb0d", or
  drop the total. The 5% argument does not depend on it.

No BLOCKER, HIGH or MEDIUM. Each of the four round 1 findings is fixed, and I could not refute any of the fold's claims.

VERDICT: CONVERGED
