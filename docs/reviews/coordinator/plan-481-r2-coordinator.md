# Round 2 — `plan-481` — coordinator — a mutant's own exit path: threat model stated, stop routed FULL near the exit; 5 fixed

```yaml
round: 2
fixes_nontrivial: true
subject: plan-481
halves:
  codex: ran
  claude: skipped
findings:
  - {id: X1, severity: Blocking, aim: deliverable, fix_induced: true, component: kill_rule, disposition: fixed}
  - {id: X2, severity: High, aim: deliverable, fix_induced: false, component: stop_probe, disposition: fixed}
  - {id: X3, severity: High, aim: deliverable, fix_induced: true, component: adoption, disposition: fixed}
  - {id: X4, severity: Medium, aim: deliverable, fix_induced: true, component: mutations, disposition: fixed}
  - {id: X5, severity: Medium, aim: deliverable, fix_induced: true, component: adoption, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 2 is the Codex half; round 3 is Claude only).

Codex reviewed `c784d9f5`: `docs/reviews/codex/plan-481-r2-codex.md` (1 BLOCKER, 2 High, 2 Medium), NOT CONVERGED.
Fold `85928fdc` (Fable). The round-1 bet ("r2 finds no BLOCKER in the redefined kill rule") is LOST.

**X1 (BLOCKER):** a mutant can edit the guard's code after `run` returns, so a full failure turns green while the
stopped run still reports KILLED; the clean red probe cannot see it. Exact equivalence against an arbitrary mutant is
not provable. **Fold:** the plan states its threat model (reviewed manifest mutations, not adversarial programs);
`run` arms an `atexit` hook that ends the process with the module's rc, so wrapper code after `run` cannot change the
exit; a new routing check (D7) sends to a FULL run every entry whose anchor lies in the exit path or that spells the
stop machinery; the nightly full sweep stays the backstop. **Departure from the coordinator's direction, accepted:**
`run` does not call `exit` itself, because exiting inside `fixture_git.isolated()` would skip its scratch-directory
cleanup (backlog #512). **Stated as uncovered:** a hook registered later that calls `os._exit(0)`.

**X2:** a stopped run is accepted only on an exit token carrying a per-run nonce, printed only by the module's hook.
**X3 / X5:** an inventory table of every report site and every exit/count check for all six guards, each kept in full
mode with a guard-local case. One part of X5 declined: a permanent manifest mutation per bypassed report site, because a
bypassed site prints no attributable `[FAIL]` line; one bypass run per site is recorded in the PR body instead.
Stated behaviour change: check-main-drivable with a failed case AND a missing declaration exits 1, not 2.
**X4:** case 9 (ii) asserts rc 1 and that the tail was not called.

**Measured in the fold:** the exit-hook mechanism only, in a scratch script (5 wrapper behaviours gave the hook's rc;
a later `os._exit(0)` hook gave 0). **Not verified:** that two guard checkers accept the adopted entry shape (Task 3's
first step), and how many manifest entries D7 routes FULL.

**Thrashing watch:** X1 is fix-induced in `kill_rule`, from round 1's own fold. If round 3 finds another fix-induced
finding in `kill_rule`, Phase 6 arms.
