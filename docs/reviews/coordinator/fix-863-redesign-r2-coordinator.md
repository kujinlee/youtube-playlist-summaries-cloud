# Round 2 — `fix-863-redesign` — coordinator — Codex half; NOT CONVERGED (2 HIGH, 1 MEDIUM), folded

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: fix-863-redesign
halves:
  claude: gap
  codex: ran
findings:
  - id: R2-H1
    severity: HIGH
    action: fixed
  - id: R2-H2
    severity: HIGH
    action: fixed
  - id: R2-M1
    severity: MEDIUM
    action: fixed
```

Subject `d39d9561..3b739554` (the round-1 fold). Half: `docs/reviews/codex/fix-863-redesign-r2-codex.md`.
Fold: `b7485eb9`.

| # | Finding | Sev | Action |
|---|---|---|---|
| R2-H1 | An interrupt inside `end_server` let `suite_servers()` delete the shard's claims in its `finally`, so the orchestrator's sweep found nothing and the server lived on. Also, `end_shards` ran outside the sweep's `try`, so if it raised, the sweep was skipped | HIGH | FIXED. `suite_servers()` removes its claims only when every end completed. The orchestrator sweeps in a `finally` around `end_shards`. The leak check fails on anything the sweep found still alive. New case: an interrupted end keeps its claim and the sweep ends the server; a completed end leaves no claim. Mutation row 255, RED |
| R2-H2 | An interrupt during `claim_child`'s fallback `reap_child` (its wait, on a child that ignores SIGTERM) left the child alive and unclaimed. An interrupt between `os.fork()` and `claim_child` reached neither path | HIGH | FIXED. `reap_child` catches any exception during its wait, SIGKILLs the child and waits for it, then re-raises. It can safely signal because the pid is our own unreaped child. The new `fork_claimed` blocks SIGINT on the main thread from before the fork until the claim is written or the child is reaped. Cases use a real child (`sh` running `exec sleep` with TERM ignored) with the interrupt injected into the reap's sleep, and a child process that sends itself SIGINT inside the stamp. Mutation rows 253 and 254, RED |
| R2-M1 | Row 235's mutant was killed by a `RuntimeError` from the malformed claim, not by its named assertion | MEDIUM | FIXED. The case now catches that refusal and reports it as the outcome "a claim was written without a stamp", so the mutant fails on an assertion that names the cause |

**These findings came from the previous round's fix.** Both HIGHs are in code the round-1 fold added:
`claim_child`'s fallback reap and the claims root's cleanup. That is ONE fix-induced round in this component.
⚠ If round 3 also finds a defect caused by this fold, that is THRASHING, which arms Phase 6 (`dev-process.md`).
I will not fold a third time by accretion.

**Bound kept, not changed:** B7, the two calls between observe and `killpg`. Codex notes that B7's premise, a
forked server stays an unreaped child, is not universal: `after_fork` can reap a failed claimed start before the
registry is checked. That start's claim stays on disk, but its pid is now free. `observe` compares the start stamp,
so a reused pid reads "gone" and is never signalled. The residual risk is B6's one-second stamp resolution, not B7.
Accepted as stated. Re-wording B7 to name this case is left to round 3.

**Not mutation-covered (stated, not claimed):** the orchestrator's `try`/`finally` around `end_shards`, and the
leak line built from the sweep. They run only in the parent suite, which no case drives.

Verification on `b7485eb9`:
- self-test 498/498, and the control passes on a copy;
- rows 235, 250, 253, 254 and 255 are RED;
- row 235 now fails on its named assertion (checked by running the mutant alone);
- fixture-variation, ratchet-contract, docs, reference-namespace and sweep-growth are OK (sweep-growth with a second ledger row of 249 s).

Round 3: one half (alternation). Claude. Its subject is `3b739554..b7485eb9`. ⚠ The usage stop refuses new
agents, so it runs inline and is not independent of the author.
