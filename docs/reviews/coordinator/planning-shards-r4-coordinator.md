# CI shard plan: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: true
subject: planning-shards
halves:
  codex: ran
  claude: REVIEW GAP: claude — alternation, round 4 is Codex's
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: sweep-costs.py
    disposition: filed
    summary: "nothing compares the plan job's exposed outputs with the count the planner computed"
```

REVIEW GAP: claude — alternation

**CX-1, filed as backlog #1084, ruled MINOR.** True as stated: a person who replaces both outputs of the plan job with constants
(`count: 1`, `shards: '[1]'`) gets one shard, and the records agree with the constant. No selected mutation goes unrun: a shard takes its
part from GitHub's own job total, so one shard takes the whole pool, and a pool too large for its time limit ends red. What is lost is
speed, and `--fit` pricing a count that did not start. It takes a deliberate edit of two lines, not an ordinary one.

It is fix-induced: round 3's redesign deleted the text check of that link, and the architecture review chose that knowingly. The filed fix
is not a text check: each shard computes the plan's pool already, so it can compute the count and refuse a job total that differs.

This is the fourth bug hunt, so a finding below BLOCKER is filed (review-method, section 0, Q4c). Claims A, C and D held; for D Codex found
no route in the committed workflow to a green required check with a selected mutation unrun.

**Thrashing or prose floor?** Neither continues: the findings about reading the ceiling out of `ci.yml` ended with the code that read it.
What is left is one unguarded link, with a fix that measures instead of matching text.
