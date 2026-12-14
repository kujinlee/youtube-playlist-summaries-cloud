# Redesign round 4 — `plan-471-status-redesign` (backlog #471 plan, design c) — coordinator

```yaml
round: 4
fixes_nontrivial: false
subject: plan-471-status-redesign
halves:
  claude: gap
  codex: ran
findings:
  - {id: R4-CX-1, severity: Low, aim: deliverable, fix_induced: true, component: status-redesign-gate, disposition: filed}
  - {id: R4-CX-2, severity: Low, aim: deliverable, fix_induced: true, component: status-redesign-tests, disposition: filed}
```

REVIEW GAP: claude — alternation (round 4 is one half; the Claude half reviewed round 3).

Codex reviewed the round-3 fold `e045e7f54` and returned **CONVERGED**: no BLOCKER, two Lows
(`docs/reviews/codex/plan-471-status-redesign-r4-codex.md`). It judged F1–F7 closed and named the plan line for each.
It extracted and ran both fenced harnesses: every named mutation in 5.2 and 7.1/7.2 went red. It reconciled every total:
96 cases, 82 mutations, pins 8 → 15 → 46 → 48 → 46 → 7, and 2 + 62 deleted.

**The bet of 23:18 held**: round 4 found no BLOCKER.

**Round cap** (`review-method.md` §0 Q4c): this is the 4th bug hunt, so both Lows are FILED as backlog #962, to be applied
when Task 3 and Task 5 are built, and the plan does not change. They are:
- R4-CX-1: `git_show_record` reads a git read failure as an absent record.
- R4-CX-2: case 5.18 does not assert that the copy's row 8 is refused, so a union of pins would pass.

**Thrashing — `check-review-decision.py` says ARCHITECTURE_REVIEW** ("'status-redesign-gate' carried fix-induced
findings in r3 and r4"). The arming condition fired. `review-method.md` → *It is a HEURISTIC* gives the one test that
decides: **can a redesign remove it?** Applied to each round-4 finding:

| Finding | Where it lives | Redesign removes it? | Kind |
|---|---|---|---|
| R4-CX-1 git read error read as an absent record | the error branch of a git adapter. Any design that reads the record from `origin/master` (a, b or c) has this branch | **No**: a confirmed-absent check and one case | branch coverage |
| R4-CX-2 case 5.18 does not assert row 8 refused | one missing negative assertion and its mutation | **No**: the precedence rule is right; its test is short one line | branch coverage (test) |

Round 3's fix-induced findings (F3–F6) were judged the same way in the round-3 coordinator doc; only F1 was a mechanism
defect, and it was not fix-induced. **Verdict: FIX, not REDESIGN.** A second Phase 6 is not convened. Both findings
are filed (backlog #962) with an exhaustiveness note: the Task 3 adapter states every git exit it can see, and Task 5
pairs each precedence claim with a negative case.

⚠ **Bound, stated:** `check-merge-ready.py` will not HOLD on this, because the branch already carries a Phase 6 review
(`architecture-review-2026-12-13-backlog-status-migration.md`), and ANY architecture review in the range clears EVERY
subject (its own stated bound, near `ARCH_REVIEW`). The gate is silent here because of that bound, not because it judged
the case. This table is the judgement.
