# Round 3 — `explain-w1-task1` — coordinator — NOT CONVERGED (Claude half); folded

Subject: plan Task 1 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (backlog #762), the round-2 fold
of `scripts/check-explain-wave1.py`. The reviewed head is `7004c257` on branch `explain-w1-s1-instruments` (draft
PR #664). The approved spec is `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md`.

Round 3 alternates: it runs ONE half.
- Claude: `docs/reviews/claude/explain-w1-task1-r3-claude.md`. 0 BLOCKER, 1 MAJOR (M1), 1 MINOR (N1), 2 NIT (N2, N3).
  NOT CONVERGED. Its first line named the short sha `7004c257`; it was expanded to the full sha of the same commit so
  `record-review-verdict.py` could read it (no other change), and its verdict is
  `docs/reviews/verdicts/explain-w1-task1-r3-claude.verdict.json`.

REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w1-task1
halves:
  codex: gap
  claude: ran
findings:
  - {id: M1, severity: Major, aim: instrument, fix_induced: true, component: shipping-sets-edge-pin, disposition: fixed}
  - {id: N1, severity: Minor, aim: instrument, fix_induced: false, component: server-suite-target, disposition: fixed}
  - {id: N2, severity: Nit, aim: instrument, fix_induced: true, component: server-suite-target, disposition: fixed}
  - {id: N3, severity: Nit, aim: instrument, fix_induced: true, component: server-suite-target, disposition: fixed}
```

**Counts.** 4 findings: **1 MAJOR (M1)**, 1 MINOR, 2 NIT. 4 fixed, 0 refuted, 0 declined, 0 filed. M1, N2 and N3 were
caused by the round-2 fold (fix_induced, as the review states); N1 by the round-1 fold. Two consecutive rounds whose
findings came from the previous fold are in different components (r2: the suite target's tally; r3: the edge pin of
another script, and the suite target's refusal list), so this is recorded, not read as thrashing in one component.

## Findings

| Id | Sev | Finding | Verified at | Disposition |
|---|---|---|---|---|
| M1 | MAJOR | `_count_drift` loads `check-plan-code.py`, a new exec edge `check-explain-wave1.py -> check-plan-code.py`; the pin in `check-shipping-sets.py` was not updated, so its `--self-test` is 201/202 | Reproduced at `7004c257`: live set 373 / `d67e7aa947b5b0dd` against the pinned 372 / `5cc6cc9b6333c021` | **Fixed — re-pinned.** Dropping the dependency would mean a second copy of `count_drift`, the rule `check-selftest-counts.py` borrows for the same reason. Edge proof: the live 373 edges minus exactly `scripts/check-explain-wave1.py -> scripts/check-plan-code.py` hash to 372 / `5cc6cc9b6333c021`, the old pin — so one edge gained, none lost |
| N1 | MINOR | The `[FAIL]` and `Traceback` refusals have no case that can fail: their inputs carried no tally, so `every` refused them for an ambient reason | On a copy, `SUITE_REFUSED = ("NOT RUN", "SKIP")` still gave 76/76 | **Fixed.** Two cases put each line above a full, correct `self-test: 343/343 passed` against a 343 declaration, beside the same tally alone (MET), so the refusal is the only reason |
| N2 | NIT | The `SKIP` refusal was case-sensitive: `skipped: a case` above a full tally read MET | The rule matched `w in obs["out"]` against upper-case literals | **Fixed.** The refusals are lower-case and matched against `out.lower()`. The real server's passing output (`self-test: 343/343 passed`, one line) contains none of them in any case, so nothing false-refuses today |
| N3 | NIT | `_count_drift` borrowed `count_drift` without the missing-name check `check-selftest-counts.py` makes | A module without the name raised a bare `AttributeError` | **Fixed.** `_borrowed(mod)` raises a named `ImportError` ("no longer defines count_drift … Re-point the borrow") |

## Cases added (self-test 76 → 80)

| Case | Break on a copy that turned it red |
|---|---|
| N1: a `[FAIL]` line above a full, correct tally is NOT MET; the tally alone is MET | `"[fail]"` dropped from `SUITE_REFUSED` → 78/80; the reviewer's `("not run", "skip")` → 77/80 |
| N1: a traceback above a full, correct tally is NOT MET; the tally alone is MET | `"traceback"` dropped → 78/80 |
| N2: `skipped:`, `Not run:`, `[fail]` and `TRACEBACK` above a full tally are each NOT MET | `.lower()` dropped → 75/80 |
| N3: a module without `count_drift` is a named `ImportError`; one with it is borrowed as is | the missing-name check made `if False` → 79/80 |

## Mutations

`scripts/mutations/check-explain-wave1.json` 14 → 18, pinned in `expected_mutations.py`: the `[FAIL]` refusal, the
traceback refusal, case-sensitive matching (the upper-case tuple restored and `.lower()` dropped), the borrow's
missing-name check. The round-2 SKIP entry is re-bound to the lower-case tuple. Each entry's anchors are distinct.
