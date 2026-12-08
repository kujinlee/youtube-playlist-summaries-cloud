# Round 3 — `fix-862-speed` — coordinator — Codex half; CONVERGED

REVIEW GAP: claude — alternation

```yaml
round: 3
fixes_nontrivial: false
subject: fix-862-speed
halves:
  claude: gap
  codex: ran
findings: []
```

Subject: the master merge `a4c57c99`, which re-pins `check-shipping-sets.py`'s edge set to 395 / `846938e2da86df3b`.
Half: `docs/reviews/codex/fix-862-speed-r3-codex.md`.

**Why a third round.** The merge changed a guarded script after round 2, so `check-review-recorded` asked for one.
Codex measured the live pair set from clean copies of origin/master (394 / `6cb2f35da8ef1c98`), the pre-merge
branch tip `e5573cf0` (393) and HEAD (395). HEAD equals master plus exactly `goal-tree.py -> suite_stop.py`. The
self-test passes 214/214. No findings.

**A measurement trap, noted for the next merge.** Measured before the conflict was staged, the set read 399: `git
ls-files` lists an unmerged file once per stage, so the conflicted `check-shipping-sets.py` contributed its edges
twice. Measure a pin only after `git add` of the resolution.
