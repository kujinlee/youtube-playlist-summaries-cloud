# Round 4 — `explain-w2-t11` — coordinator — the round cap: findings FILED (Codex half)

Subject: explain-plugin wave 2, Task 11 (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`).

The Codex half (`docs/reviews/codex/explain-w2-t11-r4-codex.md`) reviewed head `b1adb708e`, which is the round-3 fold.
A first attempt stopped after about 90 seconds with every probe marked NOT RUN and no findings. That attempt was set
aside unfiled, since filing it would record a round that did not run. The second attempt ran every probe: end to end in
a throwaway clone with a temporary HOME, the boundary probes, the fallback probes, and the four manifest mutations and
three hook reversions, each separately. It reported NOT CONVERGED: two MEDIUMs and one LOW.

REVIEW GAP: claude — alternation (round 1 ran both halves; rounds 2+ alternate)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w2-t11
halves:
  codex: ran
  claude: gap
findings:
  - id: CX4-M1
    severity: MEDIUM
    aim: deliverable
    summary: the fallback marker keeps short-circuiting after the folder appears, so a missing page is not rebuilt until a named source is edited (filed as backlog #1015 item (1))
    fix_induced: true
    component: .claude/hooks/regen-backlog-page.sh
    disposition: filed
  - id: CX4-M2
    severity: MEDIUM
    aim: deliverable
    summary: the fallback keys on the printed relative root, so a call from a subfolder with its own docs/explainers matches and skips (filed as backlog #1015 item (2))
    fix_induced: true
    component: .claude/hooks/regen-backlog-page.sh
    disposition: filed
  - id: CX4-L1
    severity: LOW
    aim: deliverable
    summary: the page-side failure markers are not git-ignored (filed as backlog #1015 item (3))
    fix_induced: true
    component: .gitignore
    disposition: filed
```

## Rulings

**The round cap governs.** From the 4th bug hunt, findings are FILED unless they are a BLOCKER (`docs/review-method.md`
§0 Q4c). Neither MEDIUM is a blocker. Each needs a narrow sequence: CX4-M1 needs an absolute root, an offline publish
before the folder exists, and then recovery; CX4-M2 needs an unwritable page-side marker and then a call from a
subfolder with its own `docs/explainers`. The worst outcome is a stale or missing backlog page until the next edit to a
named source. Nothing produces wrong data, and no gate passes falsely. Both are in the fallback that round 3 added
(fix_induced true).

**Thrashing or prose floor?** Neither. Thrashing needs two consecutive rounds whose findings came from the previous
round's fix. Round 3's findings came from the Task 11 build (CL3-M1, CL3-L1: fix_induced false) and round 1's coordinator
doc (CL3-L2). Round 4's are the first fix-induced ones. The findings are in code behaviour, not wording, so this is not
a prose floor either. Phase 6 does not arm.

**What Codex confirmed fixed.** CL3-M1 is fixed end to end, for both relative and absolute roots:

| Step | Result |
|---|---|
| Good build | page written; the next unrelated call short-circuits |
| Failing build | fails once, rc 2, both markers written |
| Next unrelated call | rc 0, no rebuild |
| Later success | both markers cleared |

The boundary probes made no folder for a typo, a root outside the project, a non-backlog generator, or a cwd that is not
the project root. `make_own_root` asks `served_root` and does not copy its rule. Each of the seven mutations was killed
by its named case. Counts, pins and sweep growth are all rc 0.

**Loosening answers.** All 76 flagged ids are answered "not a loosening".
