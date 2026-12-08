# Round 1 — `fix-863-redesign` — coordinator — both halves; Codex NOT CONVERGED (3 HIGH), folded

```yaml
round: 1
fixes_nontrivial: true
subject: fix-863-redesign
halves:
  claude: ran
  codex: ran
findings:
  - id: H1
    severity: HIGH
    action: fixed
  - id: H2
    severity: HIGH
    action: bounded
  - id: H3
    severity: HIGH
    action: fixed
  - id: L1
    severity: LOW
    action: accepted
```

Subject `ed3b7c84..d39d9561`: the backlog #863 Phase 6 redesign of explainer-serve's self-test server teardown
(one immutable claim per start, ended in a finally on every exit). Halves:
`docs/reviews/claude/fix-863-redesign-r1-claude.md` (⚠ run INLINE by the coordinator, because the weekly usage stop
refuses new agents, so it is not independent of the author) and `docs/reviews/codex/fix-863-redesign-r1-codex.md`.
The Claude half said CONVERGED; Codex found three HIGHs. As the review method says, the half that reports a finding
is trusted until the code is traced. All three traced as real. Fold: `3b739554`.

| # | Finding | Sev | Action |
|---|---|---|---|
| H1 | A shard killed after the grace period leaves its servers running. Its claims die with it, and the parent cannot find them | HIGH | FIXED. Every shard claims under one root (`EXPLAINER_SERVE_CLAIMS_ROOT`). After `end_shards`, `sweep_claims` ends whatever claims were left, and a non-empty sweep fails the leak check. Cases: sweep over a live, a malformed and a dead claim; claims land under the root only when it is set. 2 mutation rows, both RED |
| H2 | The "alive" observation and `os.killpg` are two calls, so the pid could be reused in between | HIGH | BOUNDED as B7, not closed. macOS has no pidfd, so it has no atomic check-and-signal. A server this process forked stays an unreaped child, so its pid is held and cannot be reused. Only a CLI child's server (reaped by launchd) has the window, and it lasts microseconds. Codex showed the interleaving with a mock, not a real reuse |
| H3 | A `KeyboardInterrupt` in `process_stamp` right after the fork skips both the reap and the claim | HIGH | FIXED. `claim_child` stamps and writes in a `try` whose `finally` reaps on any exit that wrote no claim. The case uses real children: one claimed child is kept, a refused one is reaped, an interrupted one is reaped. 1 mutation row, RED |
| L1 | The stamp has one-second resolution (Claude half) | LOW | ACCEPTED. Already stated as BOUND B6 |

Also found while folding (no reviewer named it): rows 228, 233 and 244 repeated the edit anchors of rows 196, 231
and 239. The manifest loader refuses repeats, so `check-sweep-growth.py` went CANNOT RUN on `d39d9561`. I gave each
row distinct anchors, and all three still go red on their named cases.

Verification on `3b739554`:
- self-test 496/496, and the control passes on a copy;
- rows 228, 233, 235, 243, 244 and 250–252 are RED;
- fixture-variation, ratchet-contract, docs, reference-namespace and sweep-growth are OK (sweep-growth with a 498 s ledger row);
- selftest-counts (`--only`) verified.

Round 2: one half (alternation). Codex, because it is the half that found the defects. Its subject is
`d39d9561..3b739554`.
