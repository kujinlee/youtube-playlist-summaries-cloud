# Round 6 — `docker-on-demand` — coordinator — CONVERGED (Codex: no findings); 0 fixed, 0 filed

Half: [`codex/docker-on-demand-r6-codex.md`](../codex/docker-on-demand-r6-codex.md) (CONVERGED, self-test 33/33) at `fe62fd318`.

REVIEW GAP: claude — alternation (round 6 runs ONE half; Codex re-checked the fold of its own round-5 findings)

Codex checked the round-5 fold:
- every held TERM/HUP is passed to `start` once `Popen` returns (cases 29 and 29b);
- an inherited ignore of HUP stays ignored (case 30).

It found nothing. The decision-log row for this unit (route defer, written at round 3) is scored and closed at round 6.

```yaml
round: 6
fixes_nontrivial: false
subject: docker-on-demand
halves:
  codex: ran
  claude: gap
findings: []
```

Checks at the round-6 head, re-run by the coordinator:
- self-test 33/33;
- mutation slice over `scripts/with-db.py`: 34 mutations, 34 killed, 34 attributed to the case each names, 0 survivors
  (a diagnostic slice, not the gate; CI runs the gate);
- ratchet, fixture variation, docs, sweep growth and review rounds OK.

The mutation run did not come from Codex.
