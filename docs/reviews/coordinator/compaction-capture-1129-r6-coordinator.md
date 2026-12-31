# Backlogs #1128, #1129 and #1130: round 6 ruling (coordinator)

```yaml
round: 6
fixes_nontrivial: false
subject: compaction-capture-1129
halves:
  claude: alternation
  codex: ran
findings: []
```

REVIEW GAP: claude — alternation

Codex on 0344b7966: CONVERGED, no finding. The round covers one line of the self-test, which shard 90 of the pull request's CI asked for: a SystemExit inside a guarded call is now a value, so the case that sees it fails by name and the suite runs to its end. With the mutation applied the suite ends at 238 of 240 and the named case is red; without it, 240 of 240. No mutation counted on the early end. The bet is won. No product line changed.

**Is this thrashing?** No finding, so no.

**Loosening.** Three lines are answered as findings; each was read against the code, and none lets something through that should be stopped.
- ec7a3ce54b17, the heartbeats keep their own half second after a slow ledger pass. A stop is allowed then only when a live heartbeat that covers the builder was read. Master refused it because the time was gone, not because nobody watched: that false refusal is backlog #1128. A deadline that passes before all are read is now a refusal with its reason.
- efd402e621ef, the owner's queued messages are taken as prompts: backlog #1130 itself, ruled in rounds 1, 2 and 5.
- 3f8bc8969376, an owner's turn with an empty command wrapper is shown as it was typed, where master printed a warning. It shows more, and no gate reads it.
