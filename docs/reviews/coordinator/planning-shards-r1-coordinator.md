# CI shard plan (backlog #1071): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: planning-shards
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: check-plan-code.py
    disposition: fixed
    summary: "the pool digest does not bind the cost table, so two shards with different tables would split differently unseen"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: sweep-costs.py
    disposition: fixed
    summary: "two readers trust SHARD_CEILING without checking that the plan command uses it"
  - id: CX-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: sweep-costs.py
    disposition: fixed
    summary: "the fit docstring still says a pull request uses the same N"
  - id: CL-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: sweep-costs.py
    disposition: fixed
    summary: "the fit docstring still says a pull request uses the same N; same as CX-3"
  - id: CL-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: ci-durations.py
    disposition: fixed
    summary: "a small pull request's longer slowest shard can read as a rise the week after this lands"
```

**CX-1** is not reachable today: every job of a run checks out the one commit the run was started for. It is fixed because the digest's own
text claims the refusal, and binding the cost table costs one more input to the hash.

**CX-2** answers the lines the loosening check flagged: the readers accepted a list from the plan job where they once read a written one. They now
refuse a workflow whose plan command does not take the ceiling they price, or whose matrix does not come from the plan's output.

**CL-2** is one sentence in the docstring. No figure changes.
