# Round 3 — `explain-w1-task5` — coordinator — the absent-hook control compares values, not printed output (Phase 6 redesign)

Subject: plan Task 5 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (the /features regen hook's
cases move to `scripts/check-regen-features-hook.py`, backlog #762), PR #671, branch `explain-w1-s4-hook-cases`.
Reviewed head b9916dcc.

- Claude: `docs/reviews/claude/explain-w1-task5-r3-claude.md`. 1 High (H1), 1 Medium (M1), 1 Low (L1). NOT CONVERGED.
- REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w1-task5
halves:
  claude: ran
  codex: gap
findings:
  - {id: H1, severity: High, aim: instrument, fix_induced: true, component: check-regen-features-hook, disposition: fixed}
  - {id: M1, severity: Medium, aim: instrument, fix_induced: true, component: check-regen-features-hook, disposition: fixed}
  - {id: L1, severity: Low, aim: instrument, fix_induced: false, component: check-explain-wave1, disposition: fixed}
```

## Phase 6 was ARMED, and convened

**Thrashing.** Round 2's C1 came from round 1's fold (r1 counted red lines). Round 3's H1 and M1 came from round 2's
fold (r2 read the red lines by name and set defaults equal to the want). That is two consecutive rounds whose findings
came from the previous round's own fix, in one component, so the Phase 6 arming condition (`docs/dev-process.md`) is
met. The architecture review was convened:
`docs/reviews/coordinator/architecture-review-2026-12-01-w1t5-absent-hook-control.md`. Its conclusion: the thrashing
is structural (each round parsed harder a channel the code under test writes to), and one redesign removes it, its
prototype C. This fold applies prototype C as the review describes it.

## The fold: H1, M1 and L1, all through the redesign

**H1 (High, fix-induced by the r2 fold): the name-based control could be forged through stdout.** **M1 (Medium,
fix-induced by the r2 fold): the control's defaults equalled its want, so skipping its branch passed.** Both are
removed by the same change in `scripts/check-regen-features-hook.py`:

- **Added:** `hook_cases(h)`, a closure inside the suite body that returns the three hook-running cases as
  `(name, got, want)` values. The suite loops `check` over `hook_cases(hook)`.
- **Changed:** case 1 asserts over `hook_cases(_absent)` that no case's got equals its want (`[]`), and that the cases
  whose got names the absent path are exactly `CASES[1:]`. The second clause stops an emptied `hook_cases` passing
  "none pass".
- **Deleted:** `_fail_names`, the captured-stdout parse, `_want_nested`, `_nested_named`, and the defaults that equalled
  the want. Nothing in the suite reads printed output any more; `grep _fail_names scripts/` finds nothing.
- **Kept, narrowed:** one drive of `main(["--self-test"], _absent)`, for its exit code alone, output discarded unread,
  default `None` (not the want, so skipping the branch is red — M1). It stays because ADR-0014's guard
  (`check-main-drivable.py`) needs a suite call that reaches `main`.
- **Comments corrected:** the `CASES` comment, and the `check` comment that said `hook_suite_rule` "counts exactly
  those lines".

**L1 (Low): `hook_suite_rule` counted red lines.** Decided by the Phase 6 review: fold now, not file. In
`scripts/check-explain-wave1.py`, `hook_suite_rule` now also requires the last non-blank line to be
`0/4 self-test cases passed`. The tally comes from the suite's counters, not from `_run_hook`, so four red lines above
`2/4` (two of them printed by cases that passed) read NOT MET. Its self-test stays 80 cases: one case's input gains
the tally, another gains a third element.

## Mutations

- `scripts/mutations/check-regen-features-hook.json`, 4 → 5: entries 1–3 unchanged; entry 4 (the r2 fake path-naming
  `[FAIL]` line) deleted, since no reader of printed lines is left; added `hook_cases` returning nothing (dies by case 1
  through the `CASES[1:]` clause) and the drive of `main` skipped, `if False:` (dies by case 1 through the `None`
  default — M1's mutant B).
- `scripts/mutations/check-explain-wave1.json`, 18 → 19: the tally clause removed, expected to die by
  `hook-suite-without-hook: rc 1 with three [FAIL] lines is NOT MET`.
- Pins in `expected_mutations.py`: 5 and 19. `sweep-costs.json`: the hook row's `mutations` 4 → 5 and its note; the
  wave-1 row's `mutations` corrected 10 → 19 (it was stale at 10 against a pin of 18), price NOT re-priced.
- `sweep-growth.jsonl`: one new row, see the fold's commit.

## The floor, named for round 4

What survives the redesign, and why no reshaping removes it (the review's table):

| Survivor | Seen by |
|---|---|
| own 1: the control's filter `if got == want` turned to `if False` (an edit of the assertion itself) | nothing |
| r3 C: the `main` drive replaced by `_nested_rc = 1` (an edit of the observation itself) | nothing |
| own 2 / own 2': the absent branch passes only for the REAL hook path | the CI target, with the tally clause |
| own 6: the suite's rc ignores failures | the CI target's `rc == 1` (backlog #777) |

## Filed

From the review's Conclusion point 3: backlog #777 (a suite whose rc ignores its failures survives its own sweep),
#778 (`main` dropping its world dies by a crash, not a named case), #779 (other suites reading their own nested
`--self-test` output are unsearched).

## Next

**Round 4 is owed, and it is the cap** (review-method §0 Q4c): one half, by alternation the Codex half, with
`REVIEW GAP: claude — alternation`. Its findings are FILED unless a BLOCKER. Its brief must name the floor above as
known, and ask for the checks in the review's Conclusion point 4.
