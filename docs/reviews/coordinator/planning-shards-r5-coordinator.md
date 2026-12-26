# CI shard plan: round 5 ruling (coordinator)

```yaml
round: 5
fixes_nontrivial: false
subject: planning-shards
halves:
  codex: ran
  claude: REVIEW GAP: claude — alternation, round 5 is Codex's
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: ci-capacity.py
    disposition: declined
    summary: "the heavy-job count accepts a sweep matrix with no shard line"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: sweep-costs.py
    disposition: declined
    summary: "the budget reader accepts the planned matrix expression where it used to need a literal list"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — CI shard 114 went red because one mutation named a renamed case; the fix is that one name, and the shard's own output gives it

**The change held.** Codex ran the mutation: the named case goes red under it, and no other mutation expects a case this branch renamed or removed.

**CX-1 and CX-2 are declined.** Both are true, and both are the redesign of round 3, chosen in
docs/reviews/architecture-review-2026-12-26-sweep-ceiling-readers.md: the readers that judged the text of the matrix are gone because their fixes
kept causing findings. Codex says of CX-2 that keeping the old refusal would mean refusing the new expression. What the old refusals protected is
checked from what ran: `sweep-red-alert.check_records` compares each shard's job total with the planned count. The one link that comparison cannot
see is backlog #1084.

**Thrashing or prose floor?** Neither: the round's one change is a string, and its findings are about an earlier, ruled decision.
