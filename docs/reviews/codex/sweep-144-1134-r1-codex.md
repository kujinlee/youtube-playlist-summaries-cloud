<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MINOR — [scripts/sweep-costs.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/sweep-costs.json:725):** The repriced row retains `"mutations": 273`, although the new price is based on 155 completed mutation timings. That field counts mutation samples in a generated table, so it now describes the old sample population alongside the new price.

Evidence:

```text
$ rg -n '"samples": len|scripts/compaction-state.py@PR #830|"mutations": 273' scripts/sweep-costs.py scripts/sweep-costs.json
scripts/sweep-costs.py:278: ... "samples": len(b["control"]), "mutations": len(b["mutation"])}
scripts/sweep-costs.json:... control 25 s, 155 mutations in 3796 s ...
scripts/sweep-costs.json:... "mutations": 273
```

Smallest fix: change the row’s `mutations` value to `155`.

## Held

**A.** The log’s control took 25.3 seconds. Progress lines 31 through 186 span 155 completed mutation intervals: 3,796.18 seconds, or 24.49 seconds each. Using the repository’s partition functions with the new prices:

| Pool | Shard | Compaction mutations | Compaction time, including control and re-control | All-target modeled time |
|---|---:|---:|---:|---:|
| Full sweep | 94 | 16 | 450 s | 1,823.28 s |
| Full sweep | 95 | 71 | 1,825 s | 1,825 s |
| Full sweep | 96 | 71 | 1,825 s | 1,825 s |
| Full sweep | 97 | 35 | 925 s | 1,838.30 s |
| Logged PR selection | 87 | 50 | 1,300 s | 1,542.14 s |
| Logged PR selection | 88 | 60 | 1,550 s | 1,550 s |
| Logged PR selection | 89 | 60 | 1,550 s | 1,550 s |
| Logged PR selection | 90 | 23 | 625 s | 1,538 s |

The logged PR’s 101 selected targets produce a 144-shard plan with the current manifest. These are modeled times, not a guarantee against later runner variation.

**B.** The ceiling readers use `SHARD_CEILING`; the matrix uses the planned list. The relevant remaining references to 132 describe historical changes or runs. I found no remaining reference that starts too few parts or refuses 144.

**C.** Both drift cases turn red under the named mutation: the stale-table case expects `table 145, workflow 146`, and the raised-ceiling case expects `table 146, workflow 147`; the mutant returns `[]` for both. Thus the renamed `expect` names a case that kills it, but the claim that **exactly** that case kills it does not hold: the stale-table case also kills it.

**D.** The four requested commands completed successfully. `--fit` reported 7,754 of 8,280 seconds and 3,907 of 4,080 seconds, with 6% and 4% to spare. The growth calculation is 3,600.459 seconds, rounded up to 3,601. The capacity self-test passed 1,126/1,126 cases.

**E.** Apart from CX-1’s sample count, the timing note, added workflow comments, and backlog row are consistent with the evidence inspected.

**F.** **Not a loosening** in the eight-file diff: raising `SHARD_CEILING` increases the number of shards available to the planner; it does not remove a check. The separately flagged, earlier goal-tree change does loosen its served-page refusal, as answered below.

## Not checked

**A.** No actual mutation sweep was run; the shard times above are calculations from the logged selection and current pricing.

**B–F.** No further outstanding checks. The named mutation was evaluated in memory against the two relevant drift inputs; the prohibited mutation command was not run.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: finding: a direct write to the home served page is allowed when neither the current tree nor its main checkout registers a page runner
LOOSENING-CHECK 2ee3a62ea535: finding: a direct write to the home served page is allowed when neither the current tree nor its main checkout registers a page runner
LOOSENING-CHECK ba6e3033008f: finding: a direct write to the home served page is allowed when neither the current tree nor its main checkout registers a page runner
LOOSENING-CHECK e625d61f4336: finding: a direct write to the home served page is allowed when neither the current tree nor its main checkout registers a page runner
LOOSENING-CHECK 10f1d57f7a89: finding: a direct write to the home served page is allowed when neither the current tree nor its main checkout registers a page runner
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: CONVERGED
