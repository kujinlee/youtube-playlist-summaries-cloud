# Round 1 — `sweep-cost-refresh-662` — coordinator — CONVERGED after a wording fold

Subject: PR #665 (issue #662), branch `sweep-cost-refresh-662` at `5f206c95`: `scripts/sweep-costs.json` rebuilt from
the green nightly 46168422652@1dc84be1, two rows kept by hand, and a `scripts/sweep-growth.jsonl` row of 2,778 s.

- Codex: `docs/reviews/codex/sweep-cost-refresh-662-r1-codex.md`. 1 NIT. CONVERGED.
- Claude: `docs/reviews/claude/sweep-cost-refresh-662-r1-claude.md`. 1 MAJOR, 1 NIT. NOT CONVERGED.

```yaml
round: 1
fixes_nontrivial: false
subject: sweep-cost-refresh-662
halves:
  codex: ran
  claude: ran
findings:
  - {id: CM1, severity: Major, aim: deliverable, fix_induced: false, component: diagnosis-prose, disposition: fixed}
  - {id: N1, severity: Nit, aim: deliverable, fix_induced: false, component: cost-table, disposition: refuted}
```

**Both halves held the table itself.** Each regenerated it from the run with `sweep-costs.py`, and it matched exactly
apart from the two hand-kept rows. Both reproduced the 1,415 s per-seed slowest shard and the growth check's rc 0.

**CM1 — the halves disagreed, and the finding-reviewer is trusted.** Codex said the red run supports the
runner-variance claim. Claude refuted it by matching mutations BY NAME across the two nightlies: the mutations red
shard 20 held cost 38.6 s in the green run and 39.8 s in the red (1.03×), and per-mutation costs correlate at
r = 0.81 between runs. Codex compared shard 19 with shard 20 in one run, which mixes two variables: the runner and
the mutations. Claude's comparison holds the mutations fixed, so it decides. The timeout's cause is cost variation
INSIDE one target, priced at the target's mean, and headroom on the new cut is about 1.12×, not 1.23×.
**Fixed** in wording only: the `sweep-growth.jsonl` row's reason and the PR body. The table needs no change, so the
fix is not a code change (`fixes_nontrivial: false`). The follow-up (per-mutation pricing, or a cap on one target's
share of a shard) is filed as a backlog row after PR #664 merges, to keep `docs/backlog.md` edits on one branch.

**N1 — refuted as a defect.** The hand-kept rows' `mutations` counts (127, 40) are the counts of the runs that
measured those rows, as their `sources` say, not the current manifest's. No reader uses the field. Master carries the
same values.
