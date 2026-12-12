# Round 4 — `fix-940-batch-ci-refresh` — coordinator — Codex re-check of the round-3 fold: one Low, declined

```yaml
round: 4
fixes_nontrivial: false
subject: fix-940-batch-ci-refresh
halves:
  claude: gap
  codex: ran
findings:
  - {id: CX4-L1, severity: Low, aim: deliverable, fix_induced: false, component: refresh-e2e-cases, disposition: declined}
```

REVIEW GAP: claude — alternation (rounds 2+ run one half).

**Subject:** `39807633f`, the head after the round-3 fold. Review: `docs/reviews/codex/fix-940-batch-ci-refresh-r4-codex.md`.
This is a RE-CHECK of the round-3 fold, which is off the round cap.

Codex confirmed the fold: 247/247, every anchor resolves exactly once, and the manifest's combined mutant, the bind-only
mutant and the push-only mutant each kill the PR 17 middle-member case. It found the rewritten EXEMPT reasons accurate and
no assertion weakened. Its one loosening line (0dbc3b7f1928) it answered "not a loosening".

- **CX4-L1 (Low) → DECLINED.** The claim: the refreshed last members (PRs 2 and 15) are still on `pr<N>`, so a mutant
  that derives the branch from the PR number ONLY for the last member passes. Why that does not change the code: `_refresh`
  has one call site (`scripts/batch-ci.py:1345`), and it receives one member's `m` and its view `v`. It has no notion of
  the member's position in the batch. The branch it sends to is `v["headRefName"]` for every member, both when it sends
  the commit and in its `bind` call (lines 1421–1422). A last-member-only derivation cannot come from one edit to that
  function; it would need new position state passed in. The one code path every member takes is pinned by the
  middle-member case, on `feat-17`, whose bind-only and send-only variants Codex itself showed are killed.

Nothing is folded after this round; the reviewed tree is the tree that ships.
