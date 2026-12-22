# Round 1 — `reprice-gen-backlog-page` (GitHub issue #788, backlog #961) — coordinator — ⟳ NOT CONVERGED (Claude); all folded or declined

Subject: the sweep cost table, re-priced from nightly run 50864683578 (schedule, `26308e607`), whose shards ran out of
budget inside `gen-backlog-page.py`.

Both halves reviewed head `17bcd8b67`. Codex: CONVERGED, with no finding. Claude: NOT CONVERGED, with 1 MEDIUM and 3 LOW.

```yaml
round: 1
fixes_nontrivial: true
subject: reprice-gen-backlog-page
halves:
  codex: ran
  claude: ran
findings:
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: sweep-costs-table, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: sweep-costs-table, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: records, fix_induced: false, component: backlog-row, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: process, fix_induced: false, component: pr-789-obligation, disposition: declined}
```

- **CL-M1**: four more suites drifted in the same nightly and kept their old prices. **Fixed, and widened:** the fold
  re-read the progress lines of all 96 shard jobs of run 50864683578. Each mutant was assigned to its target by its
  manifest name at `26308e607`, and every target's gap count matched its manifest count except gen-backlog-page (114
  of 132: 17 were not reached). Gaps were halved for the two hash seeds. Every target whose per-seed MEAN mutation was
  over 1.3x its price was re-priced to the schema's quantities, with a dated `hand-timed:` note. There were 26 such
  targets. The four named ones: check-features 1.93x, check-fixture-variation 1.84x, check-fixture-git-isolation 1.76x
  and check-shipping-sets 1.65x. The largest ratio was check-group-claims at 10.8x (0.04 -> 0.44 s). Seven targets
  were over 1.3x on control or re-control only, from single small samples, and were not re-priced. With all 31 rows
  re-priced, `--fit` at 108 shards keeps 6% on the schedule but only 4% on other events. 112 is the first count with
  5% on both. The matrix goes to **120** (10 full waves of 12), which keeps 11% (7399 s) and 9% (3730 s); the
  ci.yml matrix and comments, `scripts/ci-capacity.json` (121), the ci-capacity.py self-test and the one mutation
  case name all moved with it. The branch's `sweep-growth.jsonl` row grows from 5,604 s to 14,953 s.
- **CL-L1**: the gen-backlog-page row now holds the median control (62.369), the median re-control (62.368) and the
  mean mutation (62.01, 114 gaps over shards 79-81). Its note says what was measured and what it replaced.
- **CL-L2**: backlog #961's files cell names 97 -> 121 (2026-12-21). Its status cell adds the second fix on this
  branch and keeps the status word `done`. `gen-backlog-page.py --self-test`: 325/325.
- **CL-L3**: **declined, no change.** The reviewer marks it as a note and correct for master. The obligation on
  PR #789 (re-price against its own suite before it merges) belongs to that PR's thread, and the coordinator carries
  it to that PR directly. A repository change here would not bind #789.

## Next

Round 2: by alternation (rounds 2+ run ONE half), the Codex half reviews the fold.
