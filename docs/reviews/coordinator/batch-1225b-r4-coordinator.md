# Batch of 12-25, the joined tree after CI: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: batch-1225b
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: ci-capacity.json
    disposition: filed
    summary: "the shared-lock mutation names only a case that needs two starts to overlap; backlog #1082"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: ci-capacity.json
    disposition: filed
    summary: "the per-call deadline mutation names only a case that measures a child process; backlog #1082"
  - id: CX-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: concurrency-capacity-gate.md
    disposition: filed
    summary: "the plan's mutation table still names row 3 for the lock call; backlog #1082"
```

REVIEW GAP: claude — alternation

**No code changes. The correction (commit d0d83ae61) holds: claims A, B, C, D and F were each run on a copy.** This is the fourth round, so what is
not a BLOCKER is filed (review-method.md, section 0, Q4c). All three findings are in backlog #1082.

**CX-1 and CX-2 were there before this batch.** They are the same kind of fault as the one CI met, found by asking for the class. Neither lets the gate
miss anything; each can turn a sweep red by luck. The last full sweep (run 51810192237, 12-25) was green with both in it.

**The flagged lines it answers with "finding"** are the intended ones of round 3, and three kinds more, each read line by line by the coordinator:
the overlap and escaped-descendant cases of `explainer-serve.py` now check the time each wait was allowed, not the elapsed time; the light-run label
is tested for the event the nightly now has; directory listings are recorded in addition (backlog #893, agreed by the owner).
