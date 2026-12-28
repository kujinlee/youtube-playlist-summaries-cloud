# Explain wave 3 checkers, the two answers to red sweep shards: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w3-checkers-join45
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: scripts/sweep-costs.json
    disposition: filed
    summary: "The check-plan-code.py price of 35 s is stale too, since its shards took 52 and 61 s; the fit is green only because of it."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: scripts/sweep-costs.json
    disposition: filed
    summary: "The note names shards 7 to 10 and not shard 11, which also ran out of time."
```

REVIEW GAP: codex — alternation

Claude alone read `fc265cafb..3da6dcbf8`: `fc4935557` (a case name lost to a printed value) and `3da6dcbf8` (the price of
check-explain-waves.py, 61 s in place of 30): CONVERGED, two Minor.

**CL-1, right, filed as backlog #1108.** Pricing it now would ask for 4150 s or more of a 4080 s budget, so it needs room
first. The room comes from the slice that runs check-explain-waves.py's self-test in parts, which lands before or with the next
pull request that adds mutations. The reviewer's estimate for this head is about 3310 s a shard and 3900 s at worst, so no shard
should run out; this pull request's own CI is the test of that.

**CL-2, right, in the same row.** The 61 s holds with shard 11 counted: its mean is 1.18 times the price, under the 1.44 factor.

Nothing is folded, so the loop closes here. This is the fourth bug hunt: findings are filed unless a Blocker.

**NOT RUN:** CI at this head.
