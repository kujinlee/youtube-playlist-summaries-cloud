# Round 3 — `concurrency-spec-811` (backlog #811) — coordinator — Claude half NOT CONVERGED; folded

```yaml
round: 3
fixes_nontrivial: true
subject: concurrency-spec-811
halves:
  codex: skipped
  claude: ran
findings:
  - {id: C3-B1, severity: Blocking, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C3-H1, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C3-H2, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C3-M1, severity: Medium, aim: deliverable, fix_induced: true, component: concurrency-spec, disposition: fixed}
  - {id: C3-M2, severity: Medium, aim: deliverable, fix_induced: true, component: concurrency-spec, disposition: fixed}
  - {id: C3-M3, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C3-L1, severity: Low, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C3-L2, severity: Low, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
```

REVIEW GAP: codex — alternation (rounds 2+ run ONE half; round 2 was the Codex half).

Subject: the spec and walkthrough page at `68c2591d` (round 2 folded at `87d470ba`).

- Claude half: `docs/reviews/claude/concurrency-spec-811-r3-claude.md` (`86b19a26`): 1 Blocking, 2 High (not Blocking),
  3 Medium (C3-M1 and C3-M2 fix-induced, from X2-3 and X2-1), 2 Low. NOT CONVERGED. All eight round-2 fixes hold.

The fold (a fresh agent, `ede59be7`) classifies a sent branch locally with `git merge-tree` against the base (C3-B1),
withdraws "0 of 41" and "coordinator-only today", and decides two mechanical questions in the spec (owner cards: Q1, Q2,
Q3, APPROVE). This was the last fixing round: from round 4, findings are FILED unless Blocking.

## Dispositions

| Finding | Severity | Disposition |
|---|---|---|
| **C3-B1** | Blocking | FIXED. A push is classified locally with `git merge-tree --write-tree origin/<base> <pushed-sha>`. Clean means it is counted, and that includes a push resolving a conflict. Still conflicting means it is never refused. Doubt means it is counted. `mergeable` is never read. Seeded CONFLICTING and UNKNOWN cases, plus the "answer moves with mergeable → fail" case (§5.1, §5.4) |
| **C3-H1** | High | FIXED. "0 of 41" is withdrawn. Merges are not gated, so a merge voids at most one run, or none if the front pull request is merged first. That queue rule replaces backlog #811's interim rule, and the gate prints it beside each admit, with a seeded case (§5.2, §5.4, §8) |
| **C3-H2** | High | FIXED. "Coordinator-only today" is withdrawn. Adding an entry to a separated ledger is allowed. Editing an existing entry needs an `entry:` ticket. An unseparated ledger works as today and is audited only. The ESTIMATE (4 of 29 landings, residual 1 of 29) is carried into §4.3's cost and §9 Q3 |
| **C3-M1** | Medium | FIXED. The refusal of a subagent's revoke is a best-effort Bash hook on the outer command. Every revoke records when, why and by whom. Both are in the FAILS IF (§4.2, §4.3) |
| **C3-M2** | Medium | FIXED. Push first, cancel after: the gate cancels only once `git ls-remote` shows the push landed, so a failed push cancels nothing (seeded). §5.2 names who cancels per slice |
| **C3-M3** | Medium | FIXED. `batch-ci.py land` asks once at its start, and that admission covers its single refresh. Refused at the start, it merges nothing (seeded) |
| **C3-L1** | Low | FIXED. The approval card says "the plan is written next" and names no round |
| **C3-L2** | Low | FIXED. Q3 (the allocator) and Q5 (the order) become D3 and D4. The tickets question is renumbered Q3 |

Next: the owner's walkthrough (Q1-Q3 + APPROVE). Any round 4 files its findings unless Blocking.
