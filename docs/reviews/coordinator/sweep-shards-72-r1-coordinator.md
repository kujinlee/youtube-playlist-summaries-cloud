# Round 1 — `sweep-shards-72` — coordinator — CONVERGED (five LOWs: two filed or accepted, three no change)

The first Codex attempt was a silent no-op on every model (rc 1); the Claude half ran as the adversarial fallback per
`docs/plugins.md`. The re-attempt ran (gpt-5.6-luna, rc 0, `docs/reviews/codex/sweep-shards-72-r1-codex.md`) and is
folded below.

```yaml
round: 1
fixes_nontrivial: false
subject: sweep-shards-72
halves:
  claude: ran
  codex: ran
findings:
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: ci-durations, disposition: filed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: shard-count, disposition: no_change}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: mutation-label, disposition: no_change}
  - {id: CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: ci-comment, disposition: no_change}
  - {id: X-L1, severity: Low, aim: deliverable, fix_induced: false, component: shard-count, disposition: no_change}
```

The Claude review of head `1e93b480` found no BLOCKER, HIGH or MEDIUM, and no loosening (no mutation dropped, no
limit weakened). It measured `--fit` at 7,241 s of 7,980 s (9% headroom; 69 shards = 7,958 s); the ci-capacity
self-test at 899/899; the changed expect string still dying by its named case; all 113 manifests' anchors resolving;
no stale 69/70 copy; the nightly run gaining one wave, about 3–5 min on ~6.5 h.

- **CL-L1** `ci-durations.py:617` reads one 100-job page; a run now has 82 jobs, so past ~98 shards the capture would
  stop with CANNOT RUN (loud). FILED as a ceiling before the next raise.
- **CL-L2** the 7th nightly wave fills 8 of 12 slots; 81–84 would cost the same — a note on the choice, no change.
- **CL-L3** a pre-existing mutation label still says "64" — a label only, no change.
- **CL-L4** the ci.yml comment's 7,994 s figure is from another branch and worded as reported — no change.
- **X-L1** (Codex) PR and batch sweeps launch all 80 matrix jobs over the account's 20 runners: 81 jobs = 5 waves, one
  more than 69 shards' 4. Accepted, no change: a diff-scoped PR leaves most shards empty, so the extra wave is runner
  setup time (minutes), not mutation time; queued time is not charged to `timeout-minutes`; and the raise is what makes
  the nightly full sweep fit its 7,980 s budget at all (69 shards: 7,958 s, 0% headroom before the queued mutations).
  Codex wrote NOT CONVERGED over this one LOW; a LOW with an accepted cost does not hold the round (review-method §0).
