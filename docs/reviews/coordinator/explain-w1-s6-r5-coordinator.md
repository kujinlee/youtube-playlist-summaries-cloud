# Round 5 — `explain-w1-s6` — coordinator — the fixture-variation fix, and the merge gate's flagged lines

Subject: plan Task 10 of the explain-plugin wave-1 plan (target 16 `page-root-per-project`, backlog #762), PR #674,
branch `explain-w1-s6-fresh-repo`. Reviewed head 8c71053ffadb927f4a8874dd87657c1a63c2ba02.

- Codex: `docs/reviews/codex/explain-w1-s6-r5-codex.md`. 1 Medium, filed; 1 flagged line answered as a finding, accepted. NOT CONVERGED.
- REVIEW GAP: claude — alternation

```yaml
round: 5
fixes_nontrivial: false
subject: explain-w1-s6
halves:
  codex: ran
  claude: gap
findings:
  - {id: R5-M1, severity: Medium, aim: test, fix_induced: true, component: brief-compose-seed, disposition: filed}
  - {id: R5-L73108bb82138, severity: Low, aim: deliverable, fix_induced: false, component: brief-compose-root, disposition: accepted}
```

Why this round exists: CI's `check-fixture-variation.py` (a pull-request-only gate) failed on 8a773981 because
`seed_now(repo=)` and `seed_is_current(repo=)` were only ever called with `REPO`. Commit 8c71053f adds a case that
calls both with a bare repository. The round also answers the merge gate's ten flagged lines.

**R5-M1 (Medium), filed as backlog #787.** The bare repository has no tray-bearing page, so `seed_now` returns None and
`seed_is_current` is False whatever its shipped-seed lookup reads. Codex replaced that lookup with `REPO` and the
suite stayed 280/280. The `seed_now` mutation is caught (279/280, rc 1). Round 5 is past the round cap
(`docs/review-method.md` §0 Q4c) and this is not a BLOCKER, so it is filed with its fix and its falsifier.

**R5-L73108bb82138, accepted.** With `EXPLAINER_SERVE_ROOT` set, a valid configured root now succeeds where master
refused because `~/explainers` was absent. That is target 16 itself, the change plan Task 10 exists to make: a
project's pages live in its own root. Both refusals (no directory, no tray) still fire for the selected root.

The other merge-gate reasons, verified by the round against origin/master: the `--require` list is a strict superset
(16 kept, 2 added); `explainer-serve.py` 417 -> 416 is two real archive-record cases moved under their original names
to `regen-pages.py`, whose self-test CI still runs, plus one new fixture case; the composer's and the wave-1 runner's
failure paths still refuse what master refused.
