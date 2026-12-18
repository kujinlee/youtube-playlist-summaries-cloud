# Round 4 — `docker-on-demand` — coordinator — NOT CONVERGED (Codex 1 BLOCKER, not fold-caused); 1 fixed, 0 filed

Half: [`codex/docker-on-demand-r4-codex.md`](../codex/docker-on-demand-r4-codex.md) (NOT CONVERGED, 1 BLOCKER) at `f9215af77`.

REVIEW GAP: claude — alternation (round 4 runs ONE half)

Round 4 is past the round cap (`review-method.md` §0 Q4c): only a BLOCKER is folded. R4-1 was reported as a BLOCKER and
is folded; it was NOT caused by the round-3 fold (the held-signal start dates from the r2 fold), so the thrashing count
does not advance.

```yaml
round: 4
fixes_nontrivial: true
subject: docker-on-demand
halves:
  codex: ran
  claude: gap
findings:
  - {id: R4-1, severity: Blocker, aim: deliverable, fix_induced: false, component: with-db-signals, disposition: fixed}
```

| Id | Finding | Disposition |
|---|---|---|
| R4-1 (BLOCKER) | INT/TERM/HUP were only HELD while `supabase start` ran, with no bound on the start, so a stalled start kept the wrapper — and the lock every other user queues on — alive against any kill but SIGKILL | Fixed (`6d313288c`): a held TERM/HUP is also passed to the `start` process, so it ends; the instance it started is still read and marked, then the held signal is re-raised and the wrapper exits 143 through its release. INT is not passed (a terminal Ctrl-C already reaches `start` in the same process group; a second INT reads as a forced abort). BOUND: an INT sent by `kill` to the wrapper alone, not from a terminal, still waits for `start`. Case 28 (red with the passing disabled: 29/30), mutation 31 |

Checks at the fold, re-run by the coordinator at the r4 fold head (the fold plus the re-bound deferral mutation): self-test 30/30;
mutation slice 31/31 killed and attributed; ratchet, fixture variation, docs, sweep growth (+12 s row) and review rounds
OK. The Codex check of this fold is filed as round 5 ([`docker-on-demand-r5-coordinator.md`](docker-on-demand-r5-coordinator.md)).
