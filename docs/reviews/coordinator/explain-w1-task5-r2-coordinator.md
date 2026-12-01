# Round 2 — `explain-w1-task5` — coordinator — the absent-hook control reads red lines by case name

Subject: plan Task 5 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (the /features regen hook's
cases move to `scripts/check-regen-features-hook.py`, backlog #762), PR #671, branch `explain-w1-s4-hook-cases`.
Reviewed head 21dd0c13.

- Codex: `docs/reviews/codex/explain-w1-task5-r2-codex.md`. 1 Medium (C1). NOT CONVERGED.
- REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w1-task5
halves:
  codex: ran
  claude: gap
findings:
  - {id: C1, severity: Medium, aim: instrument, fix_induced: true, component: check-regen-features-hook, disposition: fixed}
```

**C1 (Medium, fix-induced by the r1 M1 fold): the nested control counted red lines, not distinct failing cases.**
r1 made case 1 require `(red lines, red lines naming the absent path)` = `(4, 4)`. Four copies of one failure satisfy
that. Codex's mutant, exactly: in `_run_hook`'s absent branch (`if not _present(hook):`), before the `CANNOT RUN`
return, insert

```python
        if payload != "not json":
            print(f"[FAIL] fake: {_rel(hook)}")
            return "rc=0"
```

so over an absent hook cases 1–2 fail honestly, cases 3–4 PASS, and two fake path-naming `[FAIL]` lines bring the
count to four.

Fix: case 1 reads the nested run's red lines BY CASE NAME. The four names are defined once, in the module-level
tuple `CASES`; every `check` names its case from it (`CASES[0]` … `CASES[3]`), so the control reads the suite's own
definition, not a second copy. A new `_fail_names(out)` parses each `[FAIL] ` line as `check-plan-code.parse_fail_names`
does (after the prefix, truncated at the LAST `": got "`). The nested element is now
`(len(CASES), sorted(names), lines naming the absent path)` and must equal `(4, sorted(CASES), len(CASES))`: exactly
the four names, each once (a multiset compare), each line naming the path, and `len(CASES)` pinned to the literal 4 so
an emptied tuple cannot pass.

- **Why a local parse, not an import.** `check-plan-code.py` is 8,700 lines and the mutation harness. Importing it
  would make this file, and the hook component that ships it, depend on that harness, and add a shipping-set edge.
  The import also needs `sys.modules` registration before `exec_module`, because its dataclasses fail without it
  (measured). The local parse keeps the consumer's two clauses and is stricter in one: only a line at column 0
  counts, because that is where this suite prints, and r1 already counted only column 0.

Red → green, each run in a `git archive` copy with the hook present and read with the real
`check-plan-code.parse_fail_names`:

| tree | mutant | rc | tally | names that fail |
|---|---|---|---|---|
| 21dd0c13 | none | 0 | 4/4 | none |
| 21dd0c13 | Codex C1 | **0** | **4/4** (survives) | none |
| 21dd0c13 | r1 M1 (absent branch → `"rc=0"`) | 1 | 3/4 | case 1 |
| fold | none | 0 | 4/4 | none |
| fold | Codex C1 | **1** | **3/4** | case 1 only (its `expect`) |
| fold | r1 M1 | 1 | 3/4 | case 1 only |

Control the other way: in a `git archive` copy of the fold with `.claude/hooks/regen-features-page.sh` removed, the
suite exits rc 1 with `0/4` and exactly four column-0 `[FAIL]` lines. Each names one of the four cases and each names
the hook's path, which is what `check-explain-wave1.hook_suite_rule` counts.

The Codex mutant is the fourth entry of `scripts/mutations/check-regen-features-hook.json`, with `expect` set to
case 1. `check-plan-code.py --mutate . --only scripts/check-regen-features-hook.py` reports 4 mutations, 4 killed, 4
attributed. Other changes: the pin goes from 3 to 4 in `expected_mutations.py`; the hand-timed cost row's
`mutations` goes from 3 to 4, and its note gains "1 at its r2 fold"; `sweep-growth.jsonl` gets a new row of 12 s,
one mutation at the base's default per-mutation price. Without that row, the charge of 59.9 + 11.9 s would exceed the
61 s allowance.

**Thrashing.** One fix-induced finding so far: C1, caused by the r1 M1 fold. Round 1's findings were not
fix-induced. That makes one fix-induced round, not two in a row, so Phase 6 is not armed.

Next: round 3, the Claude half by alternation, with `REVIEW GAP: codex — alternation`.
