# Round 1 — `fix-747-sweep-reprice` (PR #751, issue #747, backlog #961) — coordinator

```yaml
round: 1
fixes_nontrivial: false
subject: fix-747-sweep-reprice
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: ci-capacity-table, disposition: fixed}
  - {id: R1-CL-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: ci-capacity-table, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: reprice-notes, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: reprice-notes, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: ci-yml-comments, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: reprice-notes, disposition: declined}
```

Both halves ran concurrently on `40e7dfe85`. Codex: NOT CONVERGED, 1 BLOCKER. Claude: CONVERGED at `1ad4aa67e`
after finding the same BLOCKER independently and verifying its fix.

**The BLOCKER (both halves, same defect):** 96 shards made `ci-capacity.py --self-test` red (893/899), since
`scripts/ci-capacity.json` pinned `heavy_jobs_per_heavy_run` = verify + 80 = 81. Fixed in `982fabf90`: table 97,
row 9 cases 97/98, the renamed case in `scripts/mutations/ci-capacity.json:77`. Self-test 899/899, anchors resolve.
The Claude half reviewed that fix at `1ad4aa67e`, so it is not unreviewed code.

**The Lows**, folded by the coordinator as wording-only edits (hence `fixes_nontrivial: false`):
- L1: the unfinished counts now include the stopped mutant (10 of 452, 15 of 324).
- L2: the suite-growth causes are now worded "probably, not timed per PR".
- L3: the stale "80 shards = 7 waves" comment in `ci.yml` now says 96 = 8 waves.
- L4 **declined**: the `mutations` field of the three re-priced rows predates this PR, and nothing that was
  checked reads it (`--fit` and `check-sweep-growth.py` count from the manifests). It is out of this fix's scope.

After the fold: `sweep-costs.py --self-test` 66/66, `gen-backlog-page.py --self-test` 265/265, `check-sweep-growth`
OK, `--fit` 7% / 8% to spare, `check-docs.py` OK.
