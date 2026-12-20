# Round 1 — `explain-w2-t6` — coordinator — NOT CONVERGED (both halves); folded

Subject: explain-plugin wave 2, Task 6 (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`, with its two
amendments of 2026-12-19). These are the thirteen wave-2 targets: the red-before ones are red where the spec says red,
and W-5 requires the five guards. Both halves reviewed head `e9c9012b6`. Codex
(`docs/reviews/codex/explain-w2-t6-r1-codex.md`) reported NOT CONVERGED: 2 HIGH, 1 MEDIUM. Claude
(`docs/reviews/claude/explain-w2-t6-r1-claude.md`) reported NOT CONVERGED: 2 MEDIUM, 2 LOW. Two of those are one
finding seen from both halves: CX-H1 = CL-M2 and CX-H2 = CL-M1.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-t6
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-H1, severity: High, aim: instrument, fix_induced: false, component: wave2-data-guards, disposition: fixed}
  - {id: CX-H2, severity: High, aim: instrument, fix_induced: false, component: wave2-foreign-content, disposition: fixed}
  - {id: CX-M1, severity: Medium, aim: instrument, fix_induced: false, component: wave2-red-before, disposition: fixed}
  - {id: CL-M1, severity: Medium, aim: instrument, fix_induced: false, component: wave2-foreign-content, disposition: fixed}
  - {id: CL-M2, severity: Medium, aim: instrument, fix_induced: false, component: wave2-data-guards, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: instrument, fix_induced: false, component: wave2-goals-refusal, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: instrument, fix_induced: false, component: wave2-page-facts, disposition: fixed}
```

## Rulings

| Ruling | Findings | What was done, and what was MEASURED |
|---|---|---|
| R1 | CX-H1 = CL-M2 | **FIXED.** New `plant_sites(tree, names, literal_edit, data_edit)` plants into the generator's literal when the generator holds it, and into `docs/backlog-page.json`'s key when that file exists and holds the key. It creates neither, and its `where` list names each location it planted. `g3_sites`, `goals_sites` and `group_sites` go through it. When `where` is empty, `planted_refused_rule` and `goals_reads_rule` return NOT MET `nothing to plant into: …` and no planted run happens. **Measured:** 9 cases (3 guards × literals only / file only / both) run each plant in a stand-in tree and read it back the way a reader of that state reads: the generator's namespace and/or `json.load` of the file. Each plant is seen in every location present, it creates no location, and the tree is restored. A zero-location case shows `[[], [], []]` and NOT MET from both rules. On a copy of the real generator: literals only → 1 location each; with a data file added → 2 each; with the literals removed → the data file only. The three guards are MET at this head (gate table). Mutations: *a plant skips the data file*, *a plant writes an absent literal* and *a guard judged with nothing planted*, each killed by hand by its named case. |
| R2 | (both halves, the amendment's Task-9 claim) | **FIXED.** `refuses_edits` writes `docs/backlog-page.json` without `roots`/`depends`. When the file exists, its other keys are kept. When it does not, the file is written with `version`, `summaries`, `groups`, `answers` and `notes`; this is the observation's input, not a plant, and `planted` removes the file afterwards. Each literal that exists is also emptied. **Measured:** one case over the four states (literals only, file only, both, neither). Today's run is still NOT MET: `rc 0, no refusal names ROOTS or DEPENDS — wrote fragment …`. After Task 9, gen-goals-page reads the file, finds no key and refuses, so the first amendment's "Task 9 (behaviour 5) turns it green" is now true and the plan text is unchanged. Mutation: *the refusal input keeps roots/depends*, killed. |
| R3 | CX-H2 = CL-M1 | **FIXED.** `foreign_rule` returns NOT MET when any of the five `CONTENT_KEYS` was not planted, and names the keys it lacks. `fetch_foreign` plants the literals in the staged generator at import, as before. If this repository's `docs/backlog-page.json` exists, `plant_data` marks it in memory: every value's text, and a `depends` value only in its note. The marked copy is written over the staged tree's copy only if the subset shipped one, which is the spec's mutation "ship this repository's data file". `planted` is the union of the two. ⚠ Interpretation, stated: the plant goes into this repository's content (Task 10 behaviour 1: "a marker planted in every key of this repository's data file"). If it went only into files present in the staged world, the target would be NOT MET after Task 10, which Task 10's FAILS IF forbids. **Measured:** with an empty planted list the case is NOT MET, naming all five keys (before this fold it was MET: the vacuous pass both reviewers ran). With ANSWERS missing it is NOT MET naming ANSWERS. The plant_data case pins which strings get marked. Today: NOT MET for cut E. Mutations: *foreign content passing with keys unplanted* and *plant_data marking a depends relation*, both killed. |
| R4 | CX-M1 | **FIXED (case added; no rule code changed).** The existing cases checked only the boolean. New case *r1 R4* feeds each rule facts from a generator run that SUCCEEDED (rc 0) but breaks the target's own condition. Page root: the page is under `<HOME>/explainers`, giving `NOT inside the page root, …EXISTS`. Foreign: a marker on a page, giving `a page holds w2mark-SUMMARIES`. Tray: rc 0 with no qbox, giving `no id="qbox"`. Each is NOT MET, and none of the reasons contains `CUT_E`. Task 7 was not simulated, as ruled. No mutation: no code changed. |
| R5 | CL-L1 | **FIXED.** `CRASH_LINE` matches `^Traceback\b` or an exception line (`^Name(Error\|Exception): `). MET now needs rc ≠ 0, a non-crash line naming ROOTS/DEPENDS/roots/depends, and no crash line. **Measured:** the reviewer's traceback, with a source line naming `roots`, is `(False, "rc 1, a traceback, not a refusal — KeyError: 'ROOTS'")`. The exception line alone is NOT MET. `REFUSED: … has no key roots` under rc 2 is MET. The existing case gained `REFUSED: an invented reason` (rc 1, names neither key) → NOT MET. Mutations: *a crash read as a refusal* (new), and *accepts any non-zero rc*, re-bound to the `named` line because its old anchor was gone. Both killed. Bound: a refusal line that itself begins `SomethingError: ` would read as a crash; Task 9's refusals are `REFUSED:`/`CANNOT RUN` lines. |
| R6 | CL-L2 | **FIXED.** `EDGE` captures the relation, and `page_facts` edges are `(row, root, relation)`. This departs from the plan's interface line (`tuple[int, str]`) by ruling. **Measured:** relabelling the stand-in's edge gives `["2 edges differ"]` and NOT MET. Re-run `--wave 2 --run`: `MET: w2-home-page-unchanged — 533 summaries, 7 groups, 6 edges equal at 1b995b75 and now`. Mutation: *edges dropping the relation*, killed. |

## Counts

Self-test 205 → 221 (+16: 9 R1 per-state cases, R1 zero, R2, plant_data, R3, R4, R5, R6). The docstring now says 221,
and `check-selftest-counts --only` passes. Mutations 140 → 148 (`expected_mutations.py` matched). Each new mutation,
and the re-bound one, was applied to a tracked-file copy and run through the whole self-test. Each went red, with its
named case among the failures. The harness sweep was not run locally: the 10-minute local refusal applies.

## Route and bet

**ACCRETE.** These are instrument fixes inside one script. None came from an earlier fold. This subject's
decision-log row, carrying the bet for round 2, was appended to `docs/reviews/decision-scheme/decision-log.jsonl`
before round 2.
