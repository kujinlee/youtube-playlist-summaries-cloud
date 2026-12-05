# Round 2 — `build-811-t4` — coordinator — Codex NOT CONVERGED

REVIEW GAP: claude — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

Subject: PR #702, branch `build-811-s1-t4`, `git diff c8665879 22f4cb19` (the round-1 fold `bf7990e3`, the parallel
self-test `3db28f4e`, early stop + 43 shards `22f4cb19`), reviewed by Codex in
`docs/reviews/codex/build-811-t4-r2-codex.md` (1 BLOCKER, 1 Medium, 1 Low).

```yaml
round: 2
fixes_nontrivial: true
subject: build-811-t4
halves:
  claude: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
  codex: ran
findings:
  - {id: R2-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: hook-path, disposition: fixed}
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: parallel-parts, disposition: fixed}
  - {id: R2-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: ci-workflow, disposition: fixed}
```

**The round-1 bet held for its components:** every round-1 reproduction now ends rc 2 CANNOT RUN (or rc 0 under the
override); the lock removed, shared, or the write moved after release each turn a case red. No BLOCKER in
exception-boundary or lock-cases.

**R2-CX-B1 is fix-induced in hook-path (the R1-CL-L4/L5 fold):** the hook keeps git's pre-lock classification of a
branch update and only re-reads GitHub under the lock when a held `pr-create` reservation names that branch. A
branch with no PR before the lock, a `pr-create` for ANOTHER branch filling the only slot, and a fresh read that
would count the update → ADMIT where the locked decision says REFUSE. Fold direction: under the lock, re-derive
whether every potentially counting update counts from fresh reads; never skip that decision on the pre-lock answer.

**Thrashing check (`docs/review-method.md`, the arming condition):** this is the FIRST round whose finding in
hook-path came from the previous fold. If round 3 finds a hook-path finding caused by THIS fold, Phase 6 arms.

**R2-CX-M1:** a part that crashes leaves its process group (the row-17 lock holder) orphaned; cleanup must
`killpg` every started part's group even when the leader has exited. **R2-CX-L1:** ci.yml's concurrency comment
still reasons from 38 shards.
