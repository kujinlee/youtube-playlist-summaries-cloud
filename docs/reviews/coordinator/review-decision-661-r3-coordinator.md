# Round 3 — `review-decision-661` — coordinator — NOT CONVERGED; THRASHING armed (round ownership, second fix-induced High)

REVIEW GAP: codex — alternation (round 2 ran Codex; round 3 runs Claude only).

```yaml
round: 3
fixes_nontrivial: true
subject: review-decision-661
halves:
  codex: gap
  claude: ran
findings:
  - {id: H1, severity: High, aim: deliverable, fix_induced: true, component: rounds_for, disposition: fixed}
  - {id: L1, severity: Low, aim: deliverable, fix_induced: false, component: resolve_subject, disposition: fixed}
  - {id: L2, severity: Low, aim: deliverable, fix_induced: false, component: recorded_subjects, disposition: fixed}
```

Claude reviewed `6dd83b27` (the r2 fold `becb24e9` plus its landing). Review: `docs/reviews/claude/review-decision-661-r3-claude.md`.
**Held:** all 11 gates rc 0; 7187 mutation anchors resolve; two hand-applied new mutations each die via their named case,
and the cases build tempdir fixtures (no ambient pass). HEAD and the r1 fold agree on all 239 subjects; every refusal at
HEAD (107, including hse-slice-c and sweep-cost) refuses the same way on origin/master. The "both forms" note prints on stdout.

- **H1** (High, fix-induced by the r2 fold): `rounds_for` (`scripts/check-review-decision.py:832-835`) skips a file whose
  NAME parses as exactly this subject but whose header declares another subject. The round vanishes for every subject
  (`a-r3` with `subject: a-prev` and an open Blocking: r1 fold → rounds [1,2,3] ROUND_OWED; HEAD → [1,2] STOP). The same
  loss follows from a trailing `# comment` on the subject line, and from a later quoted yaml block in a header-less file.
  0 real instances today.
- **L1** (Low): the `<branch>-<slice>` auto-read still decides ownership from the name alone, which round 2 removed for
  slash branches. 1 of 344 remote branches resolves this way (a real slice). Filed.
- **L2** (Low): `recorded_subjects` reads file names only, so its resolve note can name the wrong subject. It fails closed
  (ROUND_OWED). 0 real instances. Filed.

**Thrashing (review-method, the arming condition):** round 2's XH1/XH2 came from the round-1 fold, and round 3's H1 comes
from the round-2 fold, in the same component (`rounds_for`, round ownership). Two consecutive rounds of fix-induced Highs
in one component arm **Phase 6**. H1 is not fixed by another fold. It goes to the architecture review, which asks whether
one ownership function (name and header reconciled in one place, with disagreement REFUSED rather than skipped) removes the
class. The round cap also applies: no round 4 of patch folds.

**Disposition note (2026-12-03, after round 4):** H1 was handed to Phase 6 and is `fixed` by its redesign (`9c581d80`, `round_owner`; cases `#661 r3 H1 …`). The template has no `phase6` disposition, and the tool refused this document while it said one.
L1 (backlog #804) and L2 (backlog #805) were filed, then fixed on this branch by the same redesign and its landing (`3d0e7b5b`, both rows ticked ✅; cases `#661 r3 L1`/`L2`), so they are recorded `fixed`.
