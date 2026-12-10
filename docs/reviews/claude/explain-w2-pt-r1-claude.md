Reviewed head: 1eeaffe571c069d875fc3543ab300561e5f3b0ae

# explain-w2-pt — round 1, Claude half (adversarial)

Subject: plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` Task 3 (P-T, spec §7): `scripts/codex-review.py`
writes `started_at` / `ended_at` into the Codex verdict. Diff: `git diff origin/master...HEAD` (one commit, 1eeaffe5).

## What was run

| Check | Result |
|---|---|
| `python3 scripts/codex-review.py --self-test` at HEAD | 247/247 passed, rc 0 (docstring count 247 matches) |
| The 5 new manifest mutations, each applied to a `git archive HEAD` copy, suite run | all 5 killed; each named `expect` case is among the `[FAIL]` lines (details below) |
| Two extra mutations of the `ended_at` stamp (not in the manifest) | **both SURVIVE, 247/247** — finding M1 |
| `check-shipping-sets.py --map` at HEAD / with master's `components.json` | 0 gaps / `gap: scripts/record-review-verdict.py — in no component and no exclusion` — the new exclusion is required |
| `check-shipping-sets.py --closure` (whole, and `--subset explain-wave-1`) | 0 gaps |
| `check-sweep-growth.py --base origin/master` | growth 9.2 s, allowance 10 s, OK |
| Suite wall time, master copy vs HEAD copy, local, alternating | 15.3 / 11.5, then 9.4 / 13.0 s (noisy; HEAD adds an unconditional 1 s sleep + 3 CLI runs) |

Mutation kills (HEAD copy, suite output):
- "main's verdict call drops the arguments" — kills cases 1, 2, format (244/247).
- "writes both keys unconditionally" — kills the `verdict_record` regression case, the record-review-verdict case, the refusal case.
- "defaults started_at to the clock" — kills the same three (named: the record-review-verdict case).
- "started_at from the clock when emit is defined" — kills only the refusal case (246/247).
- "started_at re-taken per candidate" — kills the span case via `_s2 <= first start` (deterministic: the mutant's start is ≥ 1 s after the first call's start), 246/247.

## Refutation attempts that did not land

- **Span over every candidate, retries, timeouts.** `started_at` is taken once after `resolve_candidates()` and before the loop
  (codex-review.py:1653); `ended_at` after every `run_codex` (1657). A timeout is caught inside `run_codex`
  (`subprocess.TimeoutExpired` → rc 124) and returns, so it is stamped. `resolve_candidates` never returns an empty list
  (it `sys.exit`s), so no path emits a start without an end. Every post-loop `emit` (rc 0, rc 3, rc 1) carries both. An
  uncaught exception from `run_codex` (an `OSError` other than `FileNotFoundError`) writes no verdict at all — pre-existing,
  not introduced here.
- **Readers of verdict json.** `check-review-recorded.py` (`classify_verdict`, `_load_verdict`), `check-review-rounds.py`,
  `check-merge-ready.py`, `batch-ci.py`, `check-plan-code.py`, `record-review-verdict.py` all read by `.get` / named keys; no
  reader enforces a closed key set. Two additive keys break none.
- **components.json.** The new `import_module("record-review-verdict")` in `codex-review.py`'s self-test is a real new edge;
  removing the exclusion turns `--map` red (measured). `codex-review.py` itself is a governance exclusion, so classifying the
  file it loads the same way is consistent with its siblings (`codex-frontier-model.py`, `check-review-rounds.py`). Not listed
  in the plan's file map, but required by a gate the plan's own change trips; correct.
- **Behaviour 4 through `claude_record`, not the CLI.** `record-review-verdict.py`'s `main` builds its record with that same
  `claude_record` (record-review-verdict.py:255), so the in-process case covers the writer.

## Findings

### M1 — MEDIUM: the span case cannot tell `ended_at` after the last call from `ended_at` before it
`scripts/codex-review.py:3290` and `:3315`. Only the FIRST stub candidate sleeps; the second returns at once, so its start and
end fall in the same second. The assertion `_e2 >= second end` is then satisfied by an `ended_at` taken anywhere after the
first call. Measured, two mutations of codex-review.py:1657, each suite 247/247 rc 0:
1. the stamp moved to BEFORE `run_codex` inside the loop;
2. the stamp taken only once (`if span["ended_at"] is None:`), i.e. after the FIRST candidate.

Failure scenario: a refactor that does either ships green. In production the last candidate is the one that runs the 15-minute
review, so the verdict's `ended_at` precedes it and Task 4's grader records a 15-minute Codex run as `measured` ≈ 0 minutes —
exactly the plan's behaviour 2 ("`ended_at` follows the second") and its FAILS IF, with no case able to fail. Fix: make the
second candidate also outlast a second boundary (sleep 1 before writing), assert `_e2 > second start` as well, and add
mutation 1 above to the manifest (pin 101 → 102). Note this adds 1 s of suite time; see M2.

### M2 — MEDIUM: the suite got slower and the sweep row says "Not re-priced"
`scripts/sweep-growth.jsonl:141`, cost row `scripts/sweep-costs.json` `"scripts/codex-review.py"` (`mutation: 1.85`,
`control: 2.086`). The new block adds an unconditional `sleep 1` (codex-review.py:3290) and three stubbed CLI runs to the
suite every mutant runs, while the CI price per mutation is 1.85 s. A ≥ 1 s floor on a 1.85 s run is a ≥ 54 % rise on every
codex-review mutant (101 manifest entries; the cost table counts 273), i.e. ≥ 100 s of sweep time, against 10 s allowed.
`check-sweep-growth.py` cannot see it (it multiplies added mutations by the stored price and charges a price rise only when the
price is edited), so OK is not evidence. Failure scenario: the shard holding codex-review overruns its budget with mutations
not reached — the land-1208b row (sweep-growth.jsonl:140) records this exact mechanism (an under-priced suite) putting PR #725
and a nightly red. Fix: re-price the codex-review row (control, re-control, mutation) by the measured added wall time, or
state the measurement that shows the sleep is masked; widen the allowance row accordingly.

### L1 — LOW: the sweep-growth row's counts are wrong
`scripts/sweep-growth.jsonl:141` says "the six new cases add four stubbed CLI runs … and one in-process record-review-verdict
record". The diff adds SEVEN `chk` cases (240 → 247, as the docstring says) and THREE CLI runs (`pt-r1-codex`, `pt-r2-codex`,
`pt-r6-codex`). Failure scenario: a later re-pricer trusts the row's inventory to attribute the slowdown and mis-sizes it.
Fix: "seven new cases add three stubbed CLI runs".

### L2 — LOW: one new-behaviour case is named by no mutation
`scripts/codex-review.py`, case "P-T verdict_record writes each passed value under its own key, unchanged" — it PASSES under all
five manifest mutations. A swap (`rec["started_at"] = ended_at`) would redden it (and the span case), but no manifest entry
names it, so the case is unproven as a fault detector. Failure scenario: the case is later weakened or deleted and nothing
notices. Fix: add the key-swap mutation naming this case, or drop the case as redundant with the span case.

### L3 — LOW: the pin moved with no history line
`scripts/mutations/expected_mutations.py:1501` — `96 -> 101` with no `⟳` comment, unlike every prior change to this pin
(#793, #793 r1 L-b, directly above). Failure scenario: the next person reconciling the count cannot tell which five entries
the change added. Fix: one comment line naming wave 2 P-T and the five mutations.

## Verdict rationale

Production code is correct for every path traced. M1 is a case that cannot fail for half of the behaviour it is named for, and
M2 is an unpriced sweep cost of the mechanism that has turned runs red before; both are cheap to fix and should be folded before
the change merges.

VERDICT: NOT CONVERGED
