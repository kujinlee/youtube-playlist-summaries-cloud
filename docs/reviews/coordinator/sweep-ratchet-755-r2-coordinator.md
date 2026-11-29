# Round 2 — `sweep-ratchet-755` (backlog #755) — coordinator — Codex NOT CONVERGED; one finding, answered

The Codex half reviewed the round-1 fold `31c27861`. Self-test 46/46. It confirmed that a pure re-price gives 0, that
the defaults cap errs toward refusing (an expensive prune is under-credited), and that in CI the synthetic merge commit
has the base tip as an ancestor, so the merge base measures against that tip.

**X5, as Codex built it.** Base: 100 mutations on target `a` at 10 s; a cost row for target `b` at ~0 s. The branch
retires `a`'s 100 mutations, adds 100 on `b`, and adds 50 on unpriced `c`. Growth −499.9 s, exit 0, no ledger row.

**The coordinator's answer: not a defect in what the ratchet measures.** The owner's rule is on PREDICTED cost. A
mutation names a file and text anchored inside it, so mutations cannot be "moved" between targets: the branch wrote
100 new mutations against `b`, which run `b`'s suite. If master's table, which the nightly measures, prices `b` near
zero, those mutations ARE predicted near zero, and retiring `a`'s 100 is a real 1,020 s retirement at the lower
price. The branch cannot lower `b`'s price: additions are charged at the higher of the two tables. What remains is a
STALE row on master, and a stale row misprices every shard cut too; keeping rows fresh is `sweep-costs.py`'s nightly
refresh, not this ratchet. Flooring additions at the defaults would close the scenario but charge every honest
addition to a cheap target as if it were average, inflating every ledger row.

| id | half | severity | finding | disposition |
|---|---|---|---|---|
| X5 | codex | MAJOR | retiring an average target and adding mutations on a target master prices near zero yields negative growth | answered: that is the predicted cost by master's own measurement; the branch cannot edit the price down; stale rows belong to the nightly refresh. Round 3 (Claude) accepts or rejects |

No fix was made this round.

REVIEW GAP: claude — alternation (round 2 is the Codex half's turn).

```yaml
round: 2
fixes_nontrivial: false
subject: sweep-ratchet-755
halves:
  codex: ran
  claude: gap
findings:
  - {id: X5, severity: MAJOR, aim: deliverable, fix_induced: false, component: sweep-growth, disposition: answered}
```

Review: `docs/reviews/codex/sweep-ratchet-755-r2-codex.md`.
