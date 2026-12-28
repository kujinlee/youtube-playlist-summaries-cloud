# Backlog #1094 and backlog #1093: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: false
subject: shard-room-1094
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: check-plan-code
    disposition: fixed
    summary: "plans somewhat below 120 shards grow too, because a selection that cannot reach 600 s a shard aims for its slowest shard at the ceiling; the wrong sentence was in the review brief only, and the backlog row now says what happens"
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: check-plan-code
    disposition: fixed
    summary: "the cost was given as machine time only; the backlog row now also gives the nightly's wall time, marked as a model"
```

FOLD: coordinator — two sentences in one backlog row, each worded from the finding; no script changed.

Both halves converged on 8cab979c3. Both reproduced every figure in the workflow comment and the row, and both saw the renamed
capacity cases fail when the table or the ceiling was broken. Codex's own run of the planner's self-test passed 736 of 739, short of
node_modules in its copy; the Claude half ran it whole, 739 of 739, as the coordinator had.

Not run: any sweep at 132 shards. The pull request's own CI is the first.
