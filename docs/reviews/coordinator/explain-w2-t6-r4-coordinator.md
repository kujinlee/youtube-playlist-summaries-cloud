# Round 4 — `explain-w2-t6` — coordinator — NOT CONVERGED (codex); design review; one BLOCKER fixed

Codex reviewed `4e2378d23` (the round-3 fold) in `docs/reviews/codex/explain-w2-t6-r4-codex.md`, as the DESIGN review
round 3 convened on thrashing: NOT CONVERGED, one BLOCKER and one design observation. There `--self-test` passed
231/231; its `--wave 2 --run` was started but its tally was not obtained, so it is not evidence (not a finding).

REVIEW GAP: claude — alternation (round 4 runs ONE half; round 3 ran Claude).

```yaml
round: 4
fixes_nontrivial: true
subject: explain-w2-t6
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX4-B1, severity: Blocker, aim: instrument, fix_induced: false, component: wave2-data-guards, disposition: fixed}
  - {id: CX4-D1, severity: Low, aim: instrument, fix_induced: false, component: wave2-data-guards, disposition: declined}
```

## Thrashing does NOT advance

CX4-B1 was not caused by round 3's fold. `g3_sites` has planted only a `ROOTS` key since this task's build: round 1's
R1 planted the stale ROOTS key into every location, round 2's R7 moved it by stage, round 3's R9 made the stage a
required input — none of them added or removed a `DEPENDS` observation. It is a branch-coverage gap the guard always
had, so it is `fix_induced: false`, and the thrashing count in `wave2-data-guards` does not advance. Round 3's bet
("no finding caused by this fold") holds for this round.

## Rulings

| Ruling | Finding | What was done, and what was MEASURED |
|---|---|---|
| R13 | CX4-B1 (BLOCKER, verified by hand by the coordinator) | **FIXED.** Spec `:255`: `w2-g3-still-reads` FAILS IF `check-anchors.py` "no longer judges G3 over `ROOTS`/`DEPENDS`". `check-anchors.py` judges them in two independent `# G3` loops (`for key in ROOTS_KEY.findall(roots_text)` and `for item, root in _depends_roots(roots_text)`), and the guard planted only a ROOTS key, so a Task 9 that moved ROOTS and left DEPENDS on the literal stayed green, and at Task 10 `_depends_roots` returns `[]` — the vacuity spec §4 finding 8 names. Now the guard makes TWO observations, both required for MET: the stale ROOTS key `w2-stale-root` (as before) and a DEPENDS entry, row `W2_ROW`, whose root is the distinct stale slug `w2-stale-dep-root` (`G3_NAMES`). Both are planted by the same stage rules (`plant_sites(..., ("ROOTS", "DEPENDS"), ..., stage=stage)`, stage still explicit, r3 R9): at `"literals"` into the literal and the data file when it holds both keys; at `"data"` into the data file only, with decoys in the literal while it exists — the ROOTS key `w2-decoy-root` and a DEPENDS entry, row `W2_DECOY_ROW`, onto `w2-decoy-dep-root`. `planted_refused_rule` takes `obs["name"]` as a `{label: slug}` dict: MET needs every slug named by the planted run, none by the control, and no decoy text (a tuple now) named. **Measured:** one new case, `r4 R13: …`, over the planted stand-in tree with the G3 guard's own rule: a G3 judging only ROOTS is NOT MET with `DEPENDS root \`w2-stale-dep-root\` NOT named`; judging both is MET; at stage data a G3 taking ROOTS from the file and DEPENDS from the literal is NOT MET `reader still reads the generator's literal: the planted run names the decoy \`w2-decoy-dep-root\``; a control that already names a planted slug is NOT MET. The r1 R1 plant-location cases now check both the ROOTS key and the DEPENDS entry land, and the r2 R7 simulated G3 judges both. In this repository (stage literals, no data file) the guard is MET with both slugs named by `check-anchors.py`: `MET: w2-g3-still-reads — control rc 0, planted ROOTS key + DEPENDS root rc 1, named \`w2-stale-root\`, \`w2-stale-dep-root\``; the run's tally is 5 met, 8 not met, 0 not run, rc 0. Plan: Task 6 gains a round-4 amendment, Task 9's rows 1 and 11 name both observations (dated). No spec text changed. |
| R14 | — (exhaustiveness) | **The three reader guards against every input the spec names (`:255-261`):** see the table below. One further possible gap is reported, not fixed (the spec's reading is not settled by the text). |
| R15 | R14's reported row (coordinator ruling, after this round's fold) | **FIXED — the coordinator's ruling:** spec `:258` "no `ROOTS`/`DEPENDS`" is read as EACH key missing alone (stricter; satisfies plan Task 9 row 5's "or" too). `w2-goals-refuses-missing` now runs two inputs — the data file without `roots` (`depends` kept) and without `depends` (`roots` kept) — and is MET only if each meets the r3 R11 line rule (`goals_refuses_each_rule`); the NOT MET reason names the failing input. New case `r4b R15: …`: a reader refusing only when both are missing is NOT MET naming each single-key input; refusing only a missing roots is NOT MET naming the depends input; refusing each is MET. Self-test 232 → 233; mutations 161 → 163 (+2: MET by any one input; each input dropping both keys), 1 re-bound (r1 R2's input keeping the key). Plan Task 9 row 5 and the r3 note amended (dated). No spec text changed. |
| — | CX4-D1 | **DECLINED.** Codex: a no-flip design is possible "but couples the guard to an implementation shape that must survive refactoring … The explicit stage is a reasonable tradeoff, provided its synchronization cost is accepted." The explicit stage stays. |

### R14 — every input the spec line names, and what the guard observes

| Guard (spec line) | Input the spec names | Observed by | Gap? |
|---|---|---|---|
| `w2-g3-still-reads` (:255-256) | `ROOTS` judged | stale ROOTS key `w2-stale-root` must be named by the planted run | no |
| | `DEPENDS` judged | stale DEPENDS root `w2-stale-dep-root` (row `W2_ROW`) must be named (**R13, new**) | fixed this round |
| | "planted in the data" | stage `"data"`: both plants go into `docs/backlog-page.json` only; no file / a key missing is NOT MET saying so | no |
| | mutation "point G3 at the old location" (either loop) | decoys in the literal for BOTH keys; either decoy named is NOT MET | fixed this round (DEPENDS decoy new) |
| `w2-goals-still-reads` (:257-258, clause 1) | a root slug planted in the data reaches the backlog bands | the planted slug as a ROOTS key plus a DEPENDS row onto it; the chip must appear in that card and not in the control | no |
| | `ROOTS` read from the old location | decoy root `w2-decoy-goal-root` (no node) surfaces in the stray-roots warning (r3 R12) | no |
| | `DEPENDS` read from the old location | decoy row `W2_DECOY_ROW`'s chip | no |
| | mutation "point `parse_roots` at the old location" | both decoys | no |
| `w2-goals-refuses-missing` (:258-259, clause 2) | "a data file with no `ROOTS`/`DEPENDS`" prints a refusal | ONE input: the data file with BOTH keys removed (literals emptied); the R11 line rule — **R15: now TWO inputs, each key missing alone** | **fixed by R15 (coordinator ruling: each key alone).** Originally reported, not fixed: if the spec means "no ROOTS **or** no DEPENDS" (plan Task 9 row 5 says "without `roots` or `depends`"), a reader that refuses only when both are missing passes. The guard plants the reading "neither key". The coordinator decides. |
| `w2-group-claims-still-reads` (:260-261) | a group planted in the data with one open member is refused | `W2_GROUP` with one open member, named by the planted run; decoy group in the literal at stage data | no |
| | mutation "point `load_groups` at the old location" | decoy `W2_DECOY_GROUP` | no |

Not a gap, noted: `gen-goals-page`'s `roots` feeds only its stray-roots warning (the band is built from `depends`), so a
`gen-goals-page` that stopped reading ROOTS altogether draws the same bands. The spec's clause 1 observes the bands,
so this is outside what `:257` names.

## Counts

- **Self-test:** 231 → 232 (the R13 case). The docstring says 232, and `check-selftest-counts --only` passes.
- **Mutations:** 156 → 161, and `expected_mutations.py` matches.
  - 5 new, each expecting the R13 case: the G3 guard requiring only the ROOTS key named; a several-observation guard MET
    by any one; the decoy looked for by its first text only; the G3 decoy planting no DEPENDS entry; a control that
    already names a planted slug accepted.
  - 2 re-bound, expects unchanged: *g3_sites plants by READERS_STAGE* to `g3_sites`'s new call, and *a planted-refusal
    guard accepts a refusal that does not name the planted item* to the new `not missed` clause (its old anchor
    `prc != 0 and named` was gone; `check-plan-code --anchors` caught it).
  - Each was applied in memory and the whole self-test run (measured below). The harness sweep was not run
    locally (the 10-minute local refusal applies).

**Measured:** all 40 `explain-w2-t6` entries (121-160), not only the changed ones, were applied one at a time in
memory and the whole self-test run against this tree. **40 of 40 went red with the named case among the failures**
(the 5 new and the 2 re-bound included; 136: 230/232, 152: 228/232, each R13 entry: 231/232).

## Route and bet

Round 4 is the round cap's first round: non-BLOCKER findings are FILED. The one BLOCKER is fixed; the design
observation is declined. Route stays **redesign** (the r3 shape is kept; R13 adds an observation to it).
