# Redesign round 3 — `plan-471-status-redesign` (backlog #471 plan, design c) — coordinator

```yaml
round: 3
fixes_nontrivial: true
subject: plan-471-status-redesign
halves:
  claude: ran
  codex: gap
findings:
  - {id: R3-CL-F1, severity: High, aim: deliverable, fix_induced: false, component: status-redesign-task-order, disposition: fixed}
  - {id: R3-CL-F2, severity: Medium, aim: deliverable, fix_induced: false, component: status-redesign-binding, disposition: fixed}
  - {id: R3-CL-F3, severity: Medium, aim: deliverable, fix_induced: true, component: status-redesign-binding, disposition: fixed}
  - {id: R3-CL-F4, severity: Low, aim: deliverable, fix_induced: true, component: status-redesign-binding, disposition: fixed}
  - {id: R3-CL-F5, severity: Low, aim: deliverable, fix_induced: true, component: status-redesign-gate, disposition: fixed}
  - {id: R3-CL-F6, severity: Low, aim: deliverable, fix_induced: true, component: status-redesign-tests, disposition: fixed}
  - {id: R3-CL-F7, severity: Low, aim: deliverable, fix_induced: false, component: status-redesign-record, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 3 is one half; Codex reviewed round 2).

The Claude half reviewed the round-2 fold `33170b7b9`: NOT CONVERGED, 1 High, 2 Medium, 4 Low
(`docs/reviews/claude/plan-471-status-redesign-r3-claude.md`). Six of the seven round-2 findings are closed. R2-CX-1 is not.
Every total checks out (93 cases, 77 mutations, pins 8 → 15 → 43 → 7, 61 deleted). The case 5.2 harness ran verbatim and
every mutant went red. A model of `fixture_collisions` was run over the real `scripts/*.py` against all 910 rows: no false
positive, 7.7 s.

**The bet of 23:00 failed only in its letter.** It predicted no BLOCKER and no High caused by the fold. There is no BLOCKER.
The one High (F1) is not caused by the round-2 fold: the probe arrived in `48c1a3e87`, and round 2 named it (R2-CX-1).
Its fold narrowed the obligation without making it satisfiable.

## Thrashing or not — the arming condition, applied

**The condition's wording is met.** Round 2's findings were all caused by the round-1 fold, in binding, gate and others.
Round 3 has fix-induced findings in binding (F3, F4) and gate (F5). That is two consecutive rounds in one component.

The rule is a heuristic with a stated false positive, and its one test is ***can a redesign remove it?***
(`docs/review-method.md` → *The stop condition*). Applied per fix-induced finding:

| Finding | What it is | A different shape removes it? | Kind |
|---|---|---|---|
| F3 | the collision scan's JSON-escaped form needs `ensure_ascii=False` | No. Any byte-level scan needs the right encoding; dropping the scan only moves the question | branch coverage |
| F4 | the scan's scope is stated two ways (`scripts/` vs `scripts/*.py`) | No; one sentence | editorial |
| F5 | the git adapter must tell "no record at ref" from "no such ref" | No; any landing check reads a ref | branch coverage |
| F6 | case 3.30's child copy is missing sibling modules | No; a harness detail | under-specified |

None is a mechanism defect: no rule is unsatisfiable, no credential is stale, and no two requirements contradict. The
character shifted. Round 2 said "precedence can be forged" and "the gate trusts an arbitrary base". Round 3 says "this
encoding default", "this scope sentence" and "this harness copy". That is the **prose floor** shape. **Phase 6 is
NOT convened. Disposition: FIX, plus an exhaustiveness pass on the binding component.**

The one finding that IS a mechanism defect, F1 (suite bodies read the real backlog at import time, so Group A cannot run
under the probe), is not fix-induced. A different shape does remove it: running the probe over a migrated scratch
copy, so that no group split is needed. The fold takes that shape.

**Round 4 is the round cap** (`review-method.md` §0 Q4c): a 4th bug hunt FILES every finding but a BLOCKER. After this
fold, round 4 (Codex) is the last round that can change the plan. Anything it finds below BLOCKER goes to the backlog, and
the plan proceeds.
