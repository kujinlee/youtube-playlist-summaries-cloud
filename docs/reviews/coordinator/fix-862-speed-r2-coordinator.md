# Round 2 — `fix-862-speed` — coordinator — the Claude half; CONVERGED

REVIEW GAP: codex — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 2
fixes_nontrivial: false
subject: fix-862-speed
halves:
  claude: ran
  codex: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - id: L1
    severity: LOW
    action: accepted
```

Subject `05f581aa..80ee715a` (PR #718's mutation-shard speed fix plus the round-1 fold). Half:
`docs/reviews/claude/fix-862-speed-r2-claude.md`. ⚠ It was run INLINE by the coordinator: the weekly usage stop
refuses new agents, so this half is not independent of the coordinator.

| # | Finding | Sev | Action |
|---|---|---|---|
| L1 | Case 721's 0.4 s deadline leaves 0.12–0.25 s of margin before the delayed listing; slowing four git calls by 0.3 s each turns it RED (`got (0, 0, True), want (1, 0, True)`), and 0.1 s each still passes | LOW | ACCEPTED, not folded: it fails LOUD (round 1's `listed` assertion), never vacuously, so a slow runner shows as a red case to re-run, not a hole |

Held: the early stop counts a mutant as stopped only after its exact named case records a failure; case 720's bound
is unchanged in margin; case 719's fast-import fixture produces the same ask bytes and branch shape for every property
its assertions read; the edge pin 393 holds (`check-shipping-sets.py --self-test` 214/214 with `node_modules`
present).
