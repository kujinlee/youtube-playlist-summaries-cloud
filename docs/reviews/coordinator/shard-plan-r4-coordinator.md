# Round 4 — `shard-plan` (backlog #983) — coordinator — CONVERGED (Codex re-check past the round cap); one Low FILED

```yaml
round: 4
fixes_nontrivial: false
subject: shard-plan
halves:
  codex: ran
  claude: gap
findings:
  - {id: R4-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: plan-cli, disposition: filed}
```

REVIEW GAP: claude — alternation. The Claude half ran in round 3.

The Codex half re-checked the round-3 fold (`228df0157`) on `164ee0d65`. The review is `docs/reviews/codex/shard-plan-r4-codex.md`, with VERDICT CONVERGED.

It confirmed:
- the self-test passes 87/87;
- the anchors resolve (118 manifests, 9,365 entries);
- the targeted mutation sweep kills all 105 mutations and attributes each to the case it names;
- the three new mutations are caught by their named cases;
- the pin of 105 accounts for the earlier unpinned mutation plus the three new ones;
- every loosening check came back "not a loosening".

## Round cap (`review-method.md` §0 Q4c): FILED, not a BLOCKER

**R4-CX-L1** is filed as **backlog #988**. `--fit` ignores `--event`, `--changed` and `--sample-key` in silence.

The defect existed before this fold (fix_induced: No). Nothing in CI calls `--fit` with those flags.

## Q5: thrashing

**NO.** The only round-4 finding is not fix-induced, so Phase 6 does not arm.

## The round-4 bet

**WON.** The bet would have lost on a BLOCKER or High finding, or on any finding caused by `228df0157`; round 4 produced neither.

**Next:** the PR-only gates, a row in `scripts/sweep-growth.jsonl`, then the PR once a CI slot is free.
