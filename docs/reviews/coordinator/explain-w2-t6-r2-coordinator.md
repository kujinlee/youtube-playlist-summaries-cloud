# Round 2 — `explain-w2-t6` — coordinator — NOT CONVERGED (codex); folded

Codex reviewed `22cac364e` (the round-1 fold) in `docs/reviews/codex/explain-w2-t6-r2-codex.md`: NOT CONVERGED,
1 HIGH, 1 MEDIUM. `--self-test` passed 221/221 there; `--wave 2 --run` gave 5 MET, 8 NOT MET, 0 NOT RUN.

REVIEW GAP: claude — alternation (round 2 runs ONE half; round 1 ran both).

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w2-t6
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX2-H1, severity: High, aim: instrument, fix_induced: true, component: wave2-data-guards, disposition: fixed}
  - {id: CX2-M1, severity: Medium, aim: instrument, fix_induced: false, component: wave2-goals-refusal, disposition: fixed}
```

**CX2-H1 is fix-induced: round 1's R1 caused it.** R1 made the plant go into every location present. After Task 8
both locations exist, so a Task 9 reader that went back to the literals still saw the plant. That is the spec's own
mutation ("point G3 / `parse_roots` / `load_groups` at the old location"). This is the first fold-caused round in
`wave2-data-guards`. Thrashing needs two in a row, so Phase 6 is not armed. CX2-M1 is older than the round-1 fold:
the any-line-naming-ROOTS acceptance predates R5, and R5 only removed the traceback route.

## Rulings

| Ruling | Finding | What was done, and what was MEASURED |
|---|---|---|
| R7 | CX2-H1 | **FIXED.** `READERS_STAGE = "literals"` is a module constant in `scripts/check-explain-waves.py`, with a comment naming plan Task 9 as the one edit that sets it to `"data"`. `plant_sites` returns `Sites(edits, where, decoy, why)`. **Stage `"literals"`** is round 1's behaviour, unchanged. **Stage `"data"`** plants into `docs/backlog-page.json`'s key only. With no file it is NOT MET `stage data but no data file: …`; with a file lacking the key it is NOT MET `stage data but … lacks …`. While the literal exists, a distinct decoy goes into it: `w2-decoy-root`, the group `W2 decoy group`, or the same root with row `W2_DECOY_ROW`, whose chip is `backlog #987655 · survives`. `planted_refused_rule` and `goals_reads_rule` return NOT MET `reader still reads the generator's literal: …` when the planted output shows the decoy. An unknown stage is `NotRun`. **Measured:** one case per guard plants into a stand-in tree and simulates both readers: a literal reader reads the generator's namespace and a file reader `json.load`s the file. Each reader's output is fed to the guard's own rule, giving these verdicts. Stage data, both locations, literal reader: `(False, decoy, "reader still reads the generator's literal")`. Stage data, both locations, file reader: MET. Stage data, file only: MET, no decoy. Stage data, literals only: NOT MET `stage data but no data file`. Stage literals, literal reader, in both world states: MET. A fifth case pins `READERS_STAGE == "literals"` and an unknown stage → `NotRun`. Mutation *in stage data the plant goes into the literal too (plant both)*: killed by the g3 stage case (223/226). **Foreign content is unchanged, on purpose.** `w2-no-foreign-content` asserts that NO planted content reaches a page, so a plant in more places can only make it stricter. There is no reader location for it to mask. Plan: a dated amendment at the end of Task 6 (what failed, why, what changed; rejected: (a) plant both, (b) file only once it exists, (c) inferring the stage from the readers' text). Task 9: `READERS_STAGE = "data"` was added to its Files, the "only if" clause stays, and row 11 says to run the three guards with stage `"data"`, each to be MET. |
| R8 | CX2-M1 | **FIXED.** For `goals_refuses_rule` to be MET it now needs: rc ≠ 0; no traceback; no line containing `CANNOT RUN`; and a non-crash line that names `roots`/`depends` (any case) together with `backlog-page.json` or `missing`/`lacks`/`no `/`absent`. **Measured:** Codex's `CANNOT RUN — cannot load ROOTS parser: missing dependency` under rc 2 gives `(False, "rc 2, a CANNOT RUN line, not a refusal of the input — …")`. `warning: ROOTS holds 3 slugs` followed by `error: git exited 128` under rc 1 → NOT MET. `REFUSED: docs/backlog-page.json lacks roots` under rc 2 → MET. Round 1's `REFUSED: docs/backlog-page.json has no key roots` (rc 2) and `REFUSED: no ROOTS in the data` (rc 1) stay MET. **Plan Task 9's wording:** behaviour 5 says only "a printed refusal, rc 2", which names no words. Behaviours 2 and 8, for the other readers, say "rc 2 `CANNOT RUN` naming the key". A builder copying that form into gen-goals-page would turn this target NOT MET forever. So a dated amendment was added to Task 9. It adds words and changes none: behaviour 5's refusal names the key with the data file or a missing-word (for example `REFUSED: docs/backlog-page.json lacks roots`, which is MET) and is not a `CANNOT RUN` line. Mutations: *a CANNOT RUN line read as a refusal* (225/226) and *any line naming ROOTS without the data file or a missing-word* (224/226), each killed by the R8 case. The R5 case's traceback source line now names `docs/backlog-page.json` and `roots`. Without that, the R5 mutation (drop `not crash`) survived the tightened `named` (226/226 before; 225/226 after). |

## Counts

Self-test 221 → 226 (+5: three R7 per-guard stage cases, the stage-constant case, R8). The docstring now says 226, and
`check-selftest-counts --only` passes. Mutations 148 → 151 (+3), and `expected_mutations.py` matches. Five anchors were
re-bound: *accepts any non-zero rc*, *a plant skips the data file*, *a plant writes an absent literal*, *a guard
judged with nothing planted*, and R5. Each of the eight new or re-bound mutations was applied in memory, and the whole
self-test was run against it. All eight went red, with the named case among the failures. The harness sweep was not
run locally, because the 10-minute local refusal applies.

## Route and bet

**ACCRETE.** This subject's round-3 bet row is appended to `docs/reviews/decision-scheme/decision-log.jsonl`.
