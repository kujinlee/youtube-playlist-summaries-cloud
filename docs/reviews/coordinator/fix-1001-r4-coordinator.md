# Round 4 — `fix-1001` — coordinator — CONVERGED (Codex half)

```yaml
round: 4
fixes_nontrivial: false
subject: fix-1001
halves:
  claude: "GAP: alternation — round 4 is the Codex half"
  codex: ran
findings: []
```

REVIEW GAP: claude — alternation, per `review-method.md` -> Round topology: rounds 2+ run ONE half; round 4 is the
Codex half. Not a failure to run.

Reviewed head `e4955ee2e`. Half: `docs/reviews/codex/fix-1001-r4-codex.md` (CONVERGED: no findings, no BLOCKER),
verdict `docs/reviews/verdicts/fix-1001-r4-codex.verdict.json`. Codex re-ran `check-inventory.py --self-test`
(rc 0, 370/370), the live `check-inventory.py` (rc 0, 47 rows, 0 errors, the recorded H4 answer) and
`check-plan-code.py --anchors .` (rc 0, 120 manifests).

**The round-3 bet WON.** Its failure observation was a BLOCKER in r4 or an r4 finding caused by the r3 fold; r4 has
neither. The review loop closes here: no fold, nothing filed.

## The LOOSENING-CHECK lines

`aa963dc80c1d`, `79f3d07ccb34`, `5ba8700dd942`: not a loosening. `a79b4ad3948e`, `f32729b3f2b6`: "an answered firing
now exits 0 where master exited 3" — the INTENDED change of backlog #1001, ruled as such in the round-2 and round-3
coordinator docs: the owner answered Human step H4 on 2026-11-23 ("my next project"), and an unanswered firing still
exits 3.
