# Round 3 — `sweep-headroom-754` — coordinator — THRASHING armed Phase 6; prototype A deletes the runtime fit check

Subject: backlog #754 (stated headroom in the mutation sweep's shard cut), PR #672, branch `sweep-headroom-754`.
Reviewed head dacdc1af.

- Claude: `docs/reviews/claude/sweep-headroom-754-r3-claude.md`. 1 High, 1 Medium, 1 Low. NOT CONVERGED.
- REVIEW GAP: codex — alternation (round 3 runs one half; Claude this round).
- Phase 6: `docs/reviews/coordinator/architecture-review-2026-12-01-754-ci-sweep-shape.md` (prototype A, decided).

```yaml
round: 3
fixes_nontrivial: true
subject: sweep-headroom-754
halves:
  codex: alternation
  claude: ran
findings:
  - {id: F1, severity: High, aim: deliverable, fix_induced: true, component: ci-sweep-shape, disposition: declined}
  - {id: F2, severity: Medium, aim: deliverable, fix_induced: true, component: ci-sweep-shape, disposition: fixed}
  - {id: F3, severity: Low, aim: deliverable, fix_induced: true, component: ci-sweep-shape, disposition: fixed}
```

**THRASHING → Phase 6.** Round 2's C1 and this round's F1–F3 are all fix-induced in `ci-sweep-shape`: two consecutive
rounds whose findings came from the previous round's fix. That arms Phase 6 (`docs/dev-process.md`). The architecture
review found the round-2 runtime check defends only against a ci.yml edit *written to get past* `--fit` (shell
indirection, an env variable rewritten in the step), which is outside backlog #754's threat model (honest drift:
runner slowdown, suite growth) and cannot be closed from inside the step that the edit controls. Decided: prototype A —
delete the runtime check, keep one static reader, state the bound.

**F1 (High): the runtime fit trusts `SWEEP_TIMEOUT_MINUTES`, which the same shell can rewrite.** **declined** — real,
and not fixed, because the code it attacks is deleted: `check-plan-code.py` loses `FIT_SCRIPT`, `sweep_fit_refusal`,
`_fit_wiring` and the `main()` block (with their 3 cases and 5 mutations); `sweep-costs.py` loses `fit_refusal` (2 cases,
3 mutations). r2 C1 (shell indirection) is reopened as the same STATED BOUND. The bound is written in `fit`'s and
`ci_sweep_shape`'s docstrings and the ci.yml sweep comment: `--fit` asserts only what the committed text says, in the
shapes it recognises (the fixed 60 s setup margin included); it is for honest edits, not a boundary against an edit
written to get past it. At run time `ci_deadline`'s budget stop owns any overrun.

**F2 (Medium): the step-timeout reader was a second copy of an existing rule, and a quoted key passed it.** **fixed** —
`_ANY_TIMEOUT` and the `tighter` refusal are deleted; `fit()` now refuses (rc 2) on check-plan-code's
`sweep_limit_pin(text)`, the ONE reader of "one `timeout-minutes` in the sweep job", which already accepts quoted keys.
A check-plan-code without that function is CANNOT RUN (rc 2), never a pass.

**F3 (Low): the runtime fit priced setup at the modelled 60 s while holding the measured elapsed time.** **fixed** —
removed with the runtime check. The static `--fit` keeps the fixed 60 s margin, now named in its BOUND.

**Red → green.** sweep-costs 66 → 65: −1 r2 step-timeout case, −2 `fit_refusal` cases, +1 (`--fit` over the COMMITTED
ci.yml with a step-level `timeout-minutes: 1`, `"timeout-minutes": 1` and `'timeout-minutes': 1` → rc 2 each via the
real `sweep_limit_pin`; the unedited file → rc 0), +1 (no `sweep_limit_pin` → rc 2). The 2 `--fit` end-to-end cases
the prototype left red are repaired (the stub check-plan-code now supplies `sweep_limit_pin`). check-plan-code 509 → 506.
**Mutations:** sweep-costs 80 → 78 (−3 `fit_refusal`, the step-timeout mutation re-bound to `if pinned:`, +1 missing pin
is a pass); check-plan-code 375 → 370. Both pins LOWERED DELIBERATELY in `expected_mutations.py`, with the reason.
`--only scripts/sweep-costs.py`: 78 killed, 78 attributed, 0 survivors. All 7128 manifest anchors match exactly once.

Next: round 4 — under the round cap (`docs/review-method.md` §0 Q4c) findings are FILED unless a BLOCKER.
