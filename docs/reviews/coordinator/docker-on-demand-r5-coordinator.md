# Round 5 — `docker-on-demand` — coordinator — NOT CONVERGED (Codex 1 BLOCKER, 1 MAJOR, neither fold-caused); 2 fixed, 0 filed

Half: [`codex/docker-on-demand-r5-codex.md`](../codex/docker-on-demand-r5-codex.md) (NOT CONVERGED) at the r4 fold head.

REVIEW GAP: claude — alternation (round 5 runs ONE half; Codex re-checked the fold of its own round-4 finding)

Round 5 is past the round cap (`review-method.md` §0 Q4c). R5-1 is a BLOCKER and is folded. R5-2 is a MAJOR and would
be FILED under the cap; it is folded instead because the fix is one call (`_trap`, already the wrapper's rule for an
inherited ignore) and the case and mutation cost seconds. Codex marked neither as caused by the round-4 fold: R5-1 is
the part of R4-1 that fold did not reach, and R5-2 predates it (the hold always replaced an inherited ignore; the r4
fold made the consequence visible by passing the HUP on). The thrashing count does not advance.

```yaml
round: 5
fixes_nontrivial: true
subject: docker-on-demand
halves:
  codex: ran
  claude: gap
findings:
  - {id: R5-1, severity: Blocker, aim: deliverable, fix_induced: false, component: with-db-signals, disposition: fixed}
  - {id: R5-2, severity: Major, aim: deliverable, fix_induced: false, component: with-db-signals, disposition: fixed}
```

| Id | Finding | Disposition |
|---|---|---|
| R5-1 (BLOCKER) | A TERM/HUP landing after the hold is installed but before `Popen` returns was deferred while no `start` existed to pass it to, so a stalled start still held the lock | Fixed (`b2c95084e`, `fe62fd318`): after `Popen` returns, every held TERM/HUP (deduplicated) is passed to the start. The coordinator caught that the first version passed only the FIRST held signal (an INT then a TERM left the start stalled) before the round-6 check. Cases 29 and 29b, mutations 32 and 34 |
| R5-2 (MAJOR) | The start hold replaced an inherited `SIG_IGN`, so under `nohup` a HUP killed `supabase start` | Fixed (`b2c95084e`): the hold is installed through `_trap`, which leaves an ignored signal ignored. Case 30, mutation 33 |

Checks at the fold head `fe62fd318`, re-run by the coordinator: self-test 33/33; mutation slice — see the round-6 doc;
sweep growth +23 s row. The Codex check of this fold is round 6
([`docker-on-demand-r6-coordinator.md`](docker-on-demand-r6-coordinator.md)).
