# Round 3 — `explain-w2-t6` — coordinator — NOT CONVERGED (claude); THRASHING armed → REDESIGN (wave2-data-guards)

Claude reviewed `c59eaf14a` (the round-2 fold) in `docs/reviews/claude/explain-w2-t6-r3-claude.md`: NOT CONVERGED,
1 MEDIUM and 4 LOW. There `--self-test` passed 226/226 and `--wave 2 --run` gave 5 MET, 8 NOT MET, 0 NOT RUN. With
`READERS_STAGE = "data"` swapped in, it was 219/226.

REVIEW GAP: codex — alternation (round 3 runs ONE half; round 2 ran Codex).

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w2-t6
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL3-M1, severity: Medium, aim: instrument, fix_induced: true, component: wave2-data-guards, disposition: fixed}
  - {id: CL3-L1, severity: Low, aim: instrument, fix_induced: false, component: wave2-data-guards, disposition: fixed}
  - {id: CL3-L2, severity: Low, aim: instrument, fix_induced: false, component: wave2-goals-refusal, disposition: fixed}
  - {id: CL3-L3, severity: Low, aim: instrument, fix_induced: false, component: wave2-goals-refusal, disposition: fixed}
  - {id: CL3-L4, severity: Low, aim: instrument, fix_induced: false, component: wave2-data-guards, disposition: fixed}
```

## Thrashing has armed

Round 2's fold caused CL3-M1. Its R7 made `plant_sites` fall back to the module constant `READERS_STAGE`. Round 1's
plant-location cases called the guards with no stage, so they took that default without saying so. Round 1's fold
caused round 2's CX2-H1 in the same component. That is **two consecutive fold-caused rounds in
`wave2-data-guards`**, which is the arming condition in `docs/review-method.md` → *The stop condition*.

The method's one test is **"Can a redesign remove it?"** It is applied to each finding below, as the method says:
"Quote the test, not the list."

| Finding | Can a redesign remove it? | Evidence |
|---|---|---|
| CX2-H1 (r2) | **Yes.** It was a mechanism defect. Plant-both cannot tell stage literals from stage data, because after Task 8 both locations exist in both stages. | Round 2's `READERS_STAGE` redesign removed it. The stage-data cases (a literal reader reaches the decoy, NOT MET) still pass at this head. |
| CL3-M1 (r3) | **Yes.** The class is "a case inherits the module's stage default". A shape in which no function has a stage default removes the whole class, not only the seven cases the reviewer measured. | The stage is now a REQUIRED argument of `plant_sites` (keyword-only, no default), `g3_sites`, `goals_sites` and `group_sites`. ONLY `main` reads `READERS_STAGE`, as `Ctx(root, scratch, READERS_STAGE)`; the fetches read `ctx.readers_stage`. A `Ctx` built without a stage makes these guards NOT RUN, never a plant by an inherited stage. Every self-test case passes the stage it means. **Measured:** `READERS_STAGE = "data"` swapped in, in memory, then `--self-test`: **230/231, exactly one FAIL**, the pin case `r2 R7: READERS_STAGE is "literals" until plan Task 9 sets it to "data", and a stage that is neither is NotRun, never a plant` (got `('data', 'NotRun')`). |
| CL3-L1 | Not by the redesign itself. It is a missing check, added as R10. | — |
| CL3-L2, CL3-L3 | No. These are a word rule's coverage, which the stage design does not govern. Fixed as one rule (R11). | — |
| CL3-L4 | No. It is a fixture choice (the decoy's root). Fixed (R12). | — |

**Disposition: REDESIGN, scoped to `wave2-data-guards`.** **The next round (r4) is a DESIGN review, not a bug
hunt.** It asks whether the stage's plumbing is the right shape: a required input, a single reader, and cases that
each name their stage. **From r4 on, findings are FILED unless BLOCKER** (the round cap, `review-method.md` §0 Q4c).

**Exhaustiveness pass (R9).** I parsed `_plant_location_cases`, `_stage_cases` and every function they call, and
listed each module-level name they read:
- `READERS_STAGE` is read in ONE place, the pin case in `_stage_cases`.
- Every other name is a fixed path (`GENERATOR`, `DATA_FILE`), a fixture (`STAND_*`, `PLANT_STATES`, `STATE_STAGE`,
  `W2_*`), a message (`NOTHING_TO_PLANT`, `STILL_READS_LITERAL`, `FORGOTTEN_FLIP`), a regex, or `READERS_STAGES`.
- No later plan task edits any of them, and none is read from the environment.

## Rulings

| Ruling | Finding | What was done, and what was MEASURED |
|---|---|---|
| R9 | CL3-M1 | **REDESIGNED** (above; recorded `disposition: fixed`, since the parser accepts only declined, filed, fixed or refuted). In the round-1 R1 cases, each world state is planted at the stage it means (`STATE_STAGE`): "literals only" and "both" (Task 8) at `"literals"`, "file only" (Task 10) at `"data"`. `zero()` passes `"literals"`. The R7 cases already passed theirs. A new case pins that `stage` has no default on all four functions. **Measured:** flipping the constant gives 230/231, and the one FAIL is the pin case. Plan Task 9's Files names that pin case as the one case Task 9 updates together with the constant: its expected value becomes `("data", "NotRun")` (dated). Mutations: *plant_sites defaults its stage to READERS_STAGE again* is killed by the R9 signature case (230/231). *g3_sites plants by READERS_STAGE, not the stage it is given* is killed by the R7 g3 case (228/231). |
| R10 | CL3-L1 | **FIXED.** At stage `"literals"`, with the generator's literals gone and the data file present (Task 10's state), `plant_sites` plants nothing. Each of the three reader guards is NOT MET `READERS_STAGE is still 'literals' but the generator's literals are gone — plan Task 9 sets it to 'data'` (`FORGOTTEN_FLIP`). With neither location present, the guards still report `NOTHING_TO_PLANT`. **Measured:** three new cases, one per guard. Each runs the guard's own rule over the stand-in "file only" tree at stage literals and gets `(False, False, FORGOTTEN_FLIP)`. Mutation *at stage literals with the literals gone the plant goes into the data file* is killed by the R10 g3 case (228/231: all three R10 cases fail). Plan Task 10 has a dated note: this is what catches a Task 9 that skipped the flip, and W-5 requires all three guards. Mutation 141 (*a plant writes the literal even when it is gone*) is re-bound to the `zero()` case. That is the state in which it is still observable, because file-only now returns before it (230/231). |
| R11 | CL3-L2, CL3-L3 | **FIXED, one rule.** `goals_refuses_rule` is MET iff three things hold. (1) rc ≠ 0. (2) No traceback or uncaught-exception line. (3) ONE non-crash line names `roots`/`depends` (any case), names the data file (`backlog-page.json` or "data file"), and carries a negation (`missing`, `lacks`, `no `, `absent`, `not found`, `neither`). A `CANNOT RUN` line counts when it meets that line test. **Measured** with one case of eight outputs, all as expected. Reviewer's L2 strings: `reading roots from docs/backlog-page.json` then `error: git exited 128` (rc 1) → NOT MET. `gen-goals-page: 3 roots, no stray keys` (rc 1) → NOT MET. `REFUSED: key 'roots' not found in the data file` → MET. `REFUSED: docs/backlog-page.json has neither ROOTS nor DEPENDS` → MET. Codex's `CANNOT RUN — cannot load ROOTS parser: missing dependency` → NOT MET. Round 2's two: `warning: ROOTS holds 3 slugs` then a git error → NOT MET, and `REFUSED: docs/backlog-page.json lacks roots` → MET. Also `CANNOT RUN — docs/backlog-page.json lacks roots` → MET. Two older strings were updated: the first case's `REFUSED: no ROOTS in the data` became `… in docs/backlog-page.json`, since "the data" names no file. The R5 traceback's source line gained a `# no fallback: missing roots` comment, so the R5 mutation (drop `not crash`) still has a named line to pass on. The R8 case was replaced by the R11 case, so the count is net 0. Plan Task 9's round-2 note now states the final rule (dated) and says that behaviours 2/5/8 may share one `CANNOT RUN` loader. Mutations: the two R8 entries were repurposed as *a line without the data file* and *a line without a negation*, each killed by the R11 case (230/231). Two entries were re-bound to the new text: *accepts any non-zero rc* (229/231) and the R5 entry (230/231). |
| R12 | CL3-L4 | **FIXED (a decoy change, cheap).** The goals decoy goes into the literals as before: a row `W2_DECOY_ROW` onto the planted slug, whose chip shows a DEPENDS read from the literal. Its root is now `W2_DECOY_GOAL = "w2-decoy-goal-root"`, which is no goal node, so it shows a ROOTS read from the literal in gen-goals-page's `⚠ ROOTS keys outside the goal nodes …` line. `Sites.decoy` may be a tuple. `goals_reads_rule` looks for every decoy text in the planted fragment AND the planted run's output, since that warning goes to stderr, which `run_child` merges. **The reviewer's scenario was run on the stand-in**: a reader taking DEPENDS from the file and ROOTS from the literal, at stage data, both locations. It prints the stray warning over the literal's roots, and the guard is NOT MET `reader still reads the generator's literal`, naming `w2-decoy-goal-root`. It was not run against a real gen-goals-page, because none reads the data file before Task 9. Mutations: *the decoy reuses the planted root* and *the decoy is looked for in the fragment only* are each killed by the R12 case (230/231). Not filed: no backlog row was needed. |

## Counts

- **Self-test:** 226 → 231. The additions are 3 R10 cases, the R12 case and the R9 signature case. The R11 case replaced the R8 case.
  - The docstring says 231, and `check-selftest-counts --only` passes.
- **Mutations:** 151 → 156, and `expected_mutations.py` matches.
  - 5 new: R9 ×2, R10, R12 ×2.
  - 2 repurposed: 149 and 150, as R11.
  - 3 re-bound: 138 and 146 to the new rule text, and 141's expect moved to `zero()`.
  - Every new, repurposed or re-bound entry was checked, plus the unchanged 140, 142 and 148 whose cases moved. Each was applied in memory and the whole self-test run. All 13 went red, with the named case among the failures.
  - The harness sweep was not run locally, because the 10-minute local refusal applies.

## Route and bet

**REDESIGN** (accrete was tried in r1 and r2 and failed). This subject's round-4 bet row is appended to
`docs/reviews/decision-scheme/decision-log.jsonl` with `skipped: [accrete]`, `why_skipped` stated.
