# Round 4 — `fix-933-batch-ci-cleanup` — coordinator — Codex re-check NOT CONVERGED on a reason's claim; folded, gap filed

```yaml
round: 4
fixes_nontrivial: false
subject: fix-933-batch-ci-cleanup
halves:
  claude: gap
  codex: ran
findings: [CX4-M1, CX4-L1]
```

REVIEW GAP: claude — alternation

**Subject:** `72baf77fa` (three `EXEMPT` entries and the pin comment, after round 3). A re-check round (backlog #924), outside
the cap. Review: `docs/reviews/codex/fix-933-batch-ci-cleanup-r4-codex.md`. Codex confirmed the pin comment now matches
the five new entries, and fixture variation, its self-test and the anchors all pass.

**CX4-M1 (Medium), FIXED in the reasons, the gap FILED as backlog #940.** The `renew.n` and `bind.head_branch` reasons claimed
the values are varied across members. They are not: the e2e refreshes ONE member, PR 2 on `pr2` (`scripts/batch-ci.py:3052-3058`),
so a value hard-coded to it would pass. Verified by reading the T7 row 6 case. The exemption itself stands (one call site
is one expression, which no case can vary for a static reading); the reasons now say so and name the run-time gap.
The gap is pre-existing: on master the self-test never reached `_refresh`, so nothing examined these sites at all.
A second refreshed member is a fixture change in the land e2e, not this PR's subject.

**CX4-L1 (Low), FIXED:** `bind.sha`'s "a different commit on every refresh" was too strong. It now says the sha is the
commit `_refresh` builds itself (`:1417`), and that T7 row 6 asserts the bind carries the pushed sha (`--sha refreshed`).

**Loosening answers:** the four `not a loosening` ids as before. 4c467a5f407d, e010913f2cd3 and ab9b9f8b4cb2 are `finding`,
which is CL1-F4, declined in round 1 as intended (backlog #933 (3)). They are verified at the merge.

**Next:** none owed. The fold changes reason strings and a backlog row only, and no code path. Merge check when CI is green.
