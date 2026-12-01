Reviewed head: cdc05dbb5a175bbd86f367e7b702c58ac274087d

# sweep-headroom-754 r5 (Claude) — merge resolution of origin/master (PR #671, 4f787f39) into PR #672

Scope: the conflict resolution in merge cdc05dbb for `scripts/sweep-costs.json`, `scripts/sweep-growth.jsonl`
and `docs/reviews/decision-scheme/decision-log.jsonl`. Mandate: refute that the resolution is correct.
Experiments ran on a `git archive cdc05dbb | tar -x` copy; the two git-reading checks
(`check-sweep-growth.py --base`) ran read-only in the worktree (`git status` unchanged after).

## Findings

None at any severity. Every refutation attempt below failed.

### scripts/sweep-costs.json — reproduced from the owning code, not from the diffs

- Took the branch side (`cdc05dbb^1`) table, removed its STALE `check-explain-wave1.py` row and hand note (the
  table a fresh `--run` would build), and called `sweep-costs.py`'s own `keep_rows(table, master_table,
  ["scripts/check-explain-wave1.py", "scripts/check-regen-features-hook.py"], manifests_at_merge)`.
  Result: `targets` equal, `sources` equal **in order**, target key order equal; the file is byte-identical to
  `json.dumps(indent=1, ensure_ascii=True) + "\n"` of itself. The resolution is exactly what the `--keep` path
  produces.
- Naive `keep_rows` on the unstripped branch table yields TWO `check-explain-wave1.py` notes (which `keep_rows`
  would refuse on the next rebuild: "has 2 notes, not one"); the merge has ONE — the master note, verbatim. So
  the resolution did not fall into that trap.
- The two kept rows equal master's rows exactly; every other row equals the branch's row; no master or branch
  target is missing; `defaults` equal the branch's (11.454 / 23.313), consistent with `keep_rows` computing
  defaults before any row is kept.
- Manifest cross-check at the merge: every manifest target has a row and every row has a manifest target
  (gen-dashboard.py: 0 mutations, row correctly absent). Hand rows' `mutations` match the manifests:
  check-explain-wave1.py 19, check-regen-features-hook.py 5.
- `sweep-costs.py --fit` on the merged table: FITS both budgets (schedule 7102 / 7380 s, 4% spare; other
  3581 / 3780 s, 5% spare), rc 0.

### scripts/sweep-growth.jsonl

- 31 lines = 24 common prefix + master's 4 rows (explain-w1-s4-hook-cases) + branch's 3 rows
  (sweep-headroom-754). Nothing dropped, nothing added that neither side had, no duplicate line.
- The base's (origin/master) 28 lines are an exact prefix of the merged file, so the append-only reader sees
  only the branch's 3 rows as added: `check-sweep-growth.py --base origin/master` reports growth 765.5 s
  against an 847 s allowance from 3 rows, OK, rc 0.
- Rows are not in date order (master's 12-01 rows precede the branch's 11-30 row). Checked: no reader orders
  or compares dates across rows (`check-sweep-growth.py` validates each row's date alone, lines 234-240;
  `batch-ci.py` treats the file as `records`). Not a finding.

### docs/reviews/decision-scheme/decision-log.jsonl

- 402 lines = 398 common prefix + master's 2 explain-w1-task5 rows + branch's 2 sweep-headroom-754 rows;
  none missing, none extra, no duplicates. The two sweep-headroom-754 rows (accrete then redesign) are both
  branch-side, unchanged.
- `check-decision-scheme.py`: 402 rows, rc 0; only the standing WARNs (triggers 6, 8, 10, 11, 12), none
  naming either merged subject.

### Observations outside the merge (not findings against it)

- Master's `check-explain-wave1.py` note itself records the row is NOT re-priced (35 s local vs the 22.78 s it
  was timed from). Carried verbatim, as it should be; any re-price belongs to master's own work.

## rc table

| Command | Where | rc | Result |
|---|---|---|---|
| `keep_rows` reproduction (inline Python, sweep-costs.py's function) | archive copy | 0 | equal to merged file, incl. order and bytes |
| `python3 scripts/sweep-costs.py --fit` | archive copy | 0 | FITS both budgets |
| `python3 scripts/sweep-costs.py --self-test` | archive copy | 0 | 65/65 |
| `python3 scripts/check-sweep-growth.py --base origin/master` | worktree (read-only) | 0 | 765.5 s growth vs 847 s allowance |
| `python3 scripts/check-sweep-growth.py --self-test` | archive copy | 0 | 50/50 |
| `python3 scripts/check-decision-scheme.py` | archive copy | 0 | 402 rows, standing WARNs only |
| line-set diff of both ledgers vs `^1`/`^2` (inline Python) | archive copy | 0 | 0 missing, 0 extra, 0 dups |

## NOT RUN

- `check-plan-code.py --self-test` / `--mutate`: no file in scope is a mutation manifest or check-plan-code.
- `check-explain-wave1.py --run --require`, `check-shipping-sets.py --self-test`: ci.yml and the shipping sets
  are not in FILES for this round.
- Re-pricing from the three nightlies' logs (a full `--run` rebuild): needs CI artifacts from GitHub, which
  this review was told not to touch; the reproduction above instead started from the branch's already-pooled
  table.

VERDICT: CONVERGED
