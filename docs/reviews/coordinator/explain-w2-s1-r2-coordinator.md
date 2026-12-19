# Round 2 — `explain-w2-s1` — coordinator — ⟳ NOT CONVERGED (Codex); ACCRETE (folded)

Subject: explain-plugin wave 2, slice S1 (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`, Task 5) —
`scripts/check-explain-wave1.py` renamed `scripts/check-explain-waves.py`, run by `--wave N`. Codex reviewed head
`c858b23ba` (the r1 fold): `docs/reviews/codex/explain-w2-s1-r2-codex.md` (NOT CONVERGED, one Medium, one Low).

REVIEW GAP: claude — alternation (round 2 is the Codex half; round 3 is the Claude half).

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w2-s1
halves:
  codex: ran
  claude: skipped
findings:
  - {id: XM1, severity: Medium, aim: instrument, fix_induced: true, component: wave-arg, disposition: fixed}
  - {id: XL1, severity: Low, aim: instrument, fix_induced: true, component: ci-pin, disposition: fixed}
```

## Rulings

| Id | Half | Finding | Ruling |
|---|---|---|---|
| XM1 | Codex Medium | A 5,000-digit `--wave` reaches `int()`, which raises past Python's digit limit: a traceback and rc 1, where Task 5 requires rc 2. **Fold-caused** — c858b23ba's ASCII-digit check replaced the `ValueError` handler | **FIXED.** `main` never calls `int()` on `--wave`: the validated digit string, leading zeros stripped (`"0"` kept for all zeros), is looked up among the known wave keys as strings. `"01"` is still wave 1; `"00"` is no wave 0. New case: a 5,000-digit `--wave` is rc 2 `CANNOT RUN: no wave 99…9 (the waves are 1)` under `--run` and under `--acceptance`, and `00` is `no wave 0`. Mutations: restoring `str(int(argv[1]))` (killed: the case raises), dropping `or "0"` (killed: `no wave ` with no number), dropping the zero strip (killed by r1's `'01'` case). r1's "main runs a wave it does not hold" mutation was re-bound to the new guard. |
| XL1 | Codex Low | The CI pins' `step_runs` (both scripts) read only an exact, unquoted single-line `run:` value: a trailing `# comment`, a quoted value or a `run: \|` block reads red although CI runs the command. **Fold-caused** — the readers came in c858b23ba | **FIXED by stating the form, not by a parser** (it fails CLOSED: a false red, never a false green). Both docstrings say the ONE supported form; a new `pin_red(workflow, cmd)` in each script returns the red message, which says the pin reads only a single-line, unquoted `run:` value with no trailing comment and to write the step as `run: <cmd>`. New case in each: the real `ci.yml` with the step written `run: <cmd> # CI pin` still holds the command, yet the pin is red and its message names the supported form. |
| XL1 (verified claim) | Codex note | "The reader also sees `run:` text inside block scalars, although the negative control prevents that alone from satisfying these cases" | **REFUTED by measurement, and fixed.** Probed before the fold: `step_runs` on a step `run: \|` whose text holds `run: python3 scripts/check-explain-waves.py --self-test` returned that command — block-scalar text alone DID satisfy a pin (a false green; the negative control only disables the real step, it cannot see a command moved into another step's text). `step_runs` now skips every line of a block scalar (any `key: \|` or `key: >`, by the key's column). The new cases assert it: the real step made `run: "true"`, with the command only inside an `env` block scalar or a `run: \|` block, is red. Mutation (each script): the skip removed — killed by the case. |

**Loosening lines:** Codex answered all 16 `LOOSENING-CHECK` ids `not a loosening` in the review text. (The verdict file's `loosening_answers` field reads `finding` for each id; that label was not
investigated in this fold.)

## Thrashing classification

Both findings are **fold-caused** (caused by r1's fold, c858b23ba), in one component — `check-explain-waves`' argument
and CI-pin handling. This is the **FIRST** fold-caused round for that component. If round 3 finds a defect caused by
**this** fold in the same component, that is two consecutive fold-caused rounds — **THRASHING**
(`docs/review-method.md` → *The arming condition*), and Phase 6 arms. Round 3 is the Claude half (alternation); from
round 4, findings are FILED unless a BLOCKER (§0 Q4c).

## Counts

Self-tests: `check-explain-waves` 183 → 185, `check-spend-log` 40 → 41 (both docstrings declare it). Mutations:
`check-explain-waves` 116 → 121 (+5, one re-bound), `check-spend-log` 42 → 44 (+2); `expected_mutations.py` matched.
Every new and re-bound mutation was applied by hand in a scratch copy and turned red the case it names, with the
unmutated control green; r1's two `step_runs`/pin mutations were re-checked and still die. The sweep-growth row adds
5 × 30 s + 2 × 1 s = 152 s.

## Route and bet

**ACCRETE.** Both findings are narrow (an unbounded conversion, an under-stated reader), fixed with cases and
mutations; no design change. r1's bet FAILED on its own failure observation (an r2 finding caused by the fold). The
decision-log row for this unit, with the bet for round 3, was appended to
`docs/reviews/decision-scheme/decision-log.jsonl` before round 3.
