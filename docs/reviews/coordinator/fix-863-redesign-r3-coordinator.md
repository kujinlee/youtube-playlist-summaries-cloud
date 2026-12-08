# Round 3 — `fix-863-redesign` — coordinator — Claude half (inline); NOT CONVERGED (1 MEDIUM), folded; THRASHING armed

REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: true
subject: fix-863-redesign
halves:
  claude: ran
  codex: gap
findings:
  - id: R3-M1
    severity: MEDIUM
    action: fixed
```

Subject `3b739554..b7485eb9` (the round-2 fold). Half: `docs/reviews/claude/fix-863-redesign-r3-claude.md`. It
ran inline because the usage stop refuses new agents, so it is not independent of the author. Fold: `d433d83a`.

| # | Finding | Sev | Action |
|---|---|---|---|
| R3-M1 | The round-2 `except BaseException` in `reap_child` sent SIGKILL to the pid without checking it was still unreaped. An interrupt landing after `waitpid` reaped the child, but before `return`, signalled a freed pid | MEDIUM | FIXED. The `except` asks `waitpid(pid, WNOHANG)` first. Only a 0 answer (still our unreaped child) is signalled; the pid itself or ECHILD (already reaped) is left alone. The case uses a recording `os` whose `waitpid` reaps and then raises, so no real signal is sent; a plain exited child is the control. Row 256 RED; row 253 re-anchored, RED |

**⛔ THRASHING: Phase 6 is ARMED for this component.** Round 2's two HIGHs came from the round-1 fold
(`claim_child`'s fallback reap, the claims root's cleanup). R3-M1 came from the round-2 fold (`reap_child`'s
interrupt path). Two consecutive rounds whose findings were caused by the previous round's own fix, in one
component: the explainer-serve self-test's process teardown (`claim_child`, `reap_child`, `fork_claimed`,
`suite_servers`, `sweep_claims`). That is the arming condition in `dev-process.md`.
- **What the pattern says.** Each fold adds an interrupt path, and each interrupt path has its own
  interleavings. Accretion of `try`/`except` around signal-delivery windows does not converge.
- **The redesign question for Phase 6.** Can the interrupt windows be removed rather than guarded? One candidate:
  run every self-test server under a supervisor process that owns the teardown, so no shard ever signals a pid
  itself.
- **It cannot be convened now.** The usage stop refuses new agents until the weekly reset, Fri 12-11 02:00.
  It is filed as owed work, and this branch does NOT fold again by accretion.

**What ships, and why.** Each fold so far closed a reproduced leak path and opened none that was reproduced live.
R3-M1 was constructed, not observed. Round 4 is the cap round (§0 Q4c): one Codex half, whose findings are
FILED unless a BLOCKER. If it finds no BLOCKER, the branch goes to a PR and merges on READY. Phase 6 then
redesigns from the merged state.

Verification on `d433d83a`:
- self-test 499/499, and the control passes on a copy;
- rows 253 and 256 are RED;
- fixture-variation, ratchet-contract, docs, reference-namespace and sweep-growth are OK (a third ledger row, 83 s).

Round 4: Codex, the cap round. Its subject is `b7485eb9..d433d83a`.
