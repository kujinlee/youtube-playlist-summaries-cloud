Reviewed head: ac25f5278bf5ad41c094967469cc932d9a6fd02e

# Review — explain-plugin wave 2 plan, round 1, Claude half

**Subject:** `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` at `ac25f527` (branch `explain-wave2-plan`).
**Against:** `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` (approved; owner answers Q1-A, Q2-A,
Q3-A, Q4-A, Q5-A, Q6-B, Q7-A, Q8-A, Q9-C, Q10-C, Q11-A not re-litigated).
**Stance:** `superpowers:requesting-code-review`, adversarial.

## What was run, and what reproduced

| Claim in the plan | Command / method | Result |
|---|---|---|
| Suite counts (gen-backlog-page 253, check-explain-wave1 134, check-docs 22, check-anchors 27, check-group-claims 31, gen-goals-page 94) | each `--self-test` | all reproduce |
| Manifest entry counts (check-explain-wave1 46, gen-backlog-page 85, check-anchors 13, gen-goals-page 41, check-group-claims 12, mkt_isolate 54, check-regen-features-hook 5, codex-review 96, check-plan-code 416) | `json.load` + len | all reproduce |
| Generator names `check-features` 11 times | grep | reproduces |
| `gen-backlog-page` closure today: 8 components, 5.25 h / 24.75 h | `check-shipping-sets.py --component-closure` | reproduces |
| After cut E: 6 components, 4.25 h / 18.75 h; subset `explain-wave-2` closes with 0 gaps | `git archive` copy, `git init`, `check-features` name removed from the generator, same commands | reproduces (rc 0, 0 gaps) |
| Wave-1 spend log: 68 run lines, 1,450 min, per-task median 158 | parsed `## Wave 1 (explain plugin)` run table | reproduces (68 / 1450 / 158.0) |
| Component-work price 6.5 h; cuts 12.0 h | sum of the price table (Tasks 5, 6, 15, 16; Tasks 7–14) | reproduces |
| No forward references between tasks | `check-plan-task-order.py` on the plan | rc 0, 16 produce / 16 consume |
| `1b995b75` is an ancestor of HEAD | `git merge-base --is-ancestor` | yes |
| Named scripts exist (`check-plan-task-order`, `check-doc-citations`, `check-reference-namespace`, `check-selftest-counts`, `check-sweep-growth`, `seed-page.html`) | `ls` | all exist |

Symbols confirmed present as the plan names them: `check-plan-code.anchor_problems`; `check-explain-wave1`'s
`wave1_tree`, `acceptance`, `accept_main`, `NotRun`, `Target`, `TARGETS`, `SUBSET`, `Accepted`, `closure_fetch`,
`subset_fetch`; `mkt_isolate.CannotRun`, `World`, `build_world`, `preflight`; `codex-review.verdict_record`;
`fixture_git.not_run`, `not_run_names`, `report_not_run`, `suite_rc`; `gen-backlog-page.parent_errors`, `node_slugs`,
`DEFAULT_OUT`; `check-features.kind_problems`; `brief-compose.served_root`.

## Findings

### R1-CL-H1 — the pooled ratio leaves out wave 2's cuts, contrary to Q11-A

- **Where:** plan lines 776–779 (Task 16, *Produces*); spec §8 Q11 option A (spec line ~611).
- **Scenario:** Q11-A, which the owner chose, says the pool is "summed measured minutes over summed plan-priced
  minutes, waves 1 and 2, **cuts included once wave 2 has priced its own**". Wave 2 does price its own cuts: 12.0 h
  for Tasks 7–14 (plan line 199). But Task 16 computes the ratio as (871 + wave-2 *component* minutes) ÷ (525 + 390),
  and 390 minutes is component work only (Tasks 5, 6, 15 and 16, 6.5 h). Wave 2's cuts are in neither the top nor the
  bottom of the fraction. The spec's own stated cost of option A ("a wave 1 that excludes its cuts and a wave 2 that
  includes its own") confirms that the pool was meant to hold wave 2's cuts. As written, the ratio that re-prices
  waves 3–7 (W1-H1) is a component-only ratio wearing option A's label. That is closer to an option the owner did not
  pick.
- **Fix:** pool (871 + wave-2 cut minutes + wave-2 component minutes) ÷ (525 + 720 + 390), so wave 2 contributes
  its 18.5 h. Keep wave 1's 579 cut minutes excluded and say so, as the spec requires. Show each wave's
  component-only ratio beside the pooled figure.

### R1-CL-M2 — the prerequisites are not independent, so "may be built concurrently" is wrong

- **Where:** plan lines 143–144 ("P-a to P-d … may be built concurrently"); lines 62–64 (global constraint: every
  run is logged when dispatched, prerequisite runs under `## Wave 2 prerequisites`); line 308 (Task 4 *creates*
  those sections); Task 2 *Files* and checklist; Task 4 *Consumes*.
- **Scenario:** three dependencies run between the prerequisites:
  1. Task 2 must pass `check-plan-code.py --anchors`, and Task 1 is what creates that command. If Task 2 is built
     at the same time as Task 1, it has no gate to pass.
  2. Task 4's grader reads the `started_at` and `ended_at` fields that Task 3 adds to the verdict. Built at the same
     time, its `measured` cases have nothing real to read, and the dry run over wave 1 cannot exercise those fields.
  3. Runs for Tasks 1–3 must be logged under `## Wave 2 prerequisites` with the new column format when they are
     dispatched. But Task 4 is what creates that section and that format. Until it lands, those runs have nowhere
     to be logged, and the global constraint is broken on the very first dispatch.

  Also, the Codex behaviours reviews for Tasks 2 and 4 run through `codex-review.py` before P-T (Task 3) has merged,
  so their verdicts carry no Start/End times. They then grade `reconstructed` even though the method was meant to
  measure them.
- **Fix:** state the order: Task 1 before Task 2, and Task 3 before Task 4. Create the two spend-log section headers
  and the run-table format as the first commit of P-a, or as a docs-only step 0, so runs can be logged from the first
  dispatch. Alternatively, explicitly allow runs made before Task 4 to be listed in wave 1's format and graded
  `reconstructed`.

### R1-CL-M3 — Task 6, behaviour 1 cannot pass at Task 6's head

- **Where:** plan line 417 (Task 6, behaviour 1: "none CANNOT RUN"); line 405 (`WAVES[2]` with subset name
  `explain-wave-2`); line 163 / W-7 line 82 (the subset is declared in `components.json` by Task 7).
- **Scenario:** at Task 6's head, `w2-closure` runs `check-shipping-sets.py --closure … --subset explain-wave-2`. I
  ran that command against today's `components.json`. It prints `CANNOT RUN: 'explain-wave-2' is no subset …` and
  returns rc 2. `subset_fetch`/`closure_fetch` turn rc 2 into `NotRun`. So behaviour 1's expected result ("each NOT
  MET for its named reason, none CANNOT RUN") fails before anything is built. A builder will either declare the
  subset early, which takes Task 7's work, or weaken the case.
- **Fix:** either declare the subset in Task 6, with only wave 1's eight components so that it still reads red until
  Task 7 adds the two, or change behaviour 1 to expect `w2-closure` to be NOT RUN at Task 6's head for that named
  reason.

### R1-CL-M4 — Task 9's "none imports or names the generator" contradicts what two of the readers do

- **Where:** plan lines 513–515 (Task 9, *Files*); Task 9 behaviour 9 ("for content").
- **Scenario:**
  - `gen-goals-page.py`'s `main` imports the generator (`_gbp_rows`) to call `publish_rows`, which is not content.
  - `check-group-claims.py`'s `_index_words()` imports it (`_gbp_idx`) for `INDEX_TITLE`/`INDEX_DEK`. Those two
    constants sit between the content literals (generator lines 413–414) but are not listed among the data-file
    keys (`roots`, `depends`, `groups`).
  - `gen-goals-page.main` and `check-anchors.main` refuse CANNOT RUN when the generator file is missing, which counts
    as "naming" it.

  As written, the rule cannot be met without moving `publish_rows` and the index words out too, and the plan gives
  neither a task. Behaviour 9 limits the rule to "for content", so the *Files* line and the behaviour disagree. The
  plan also does not say whether W-4's wave-1 expected lists (`closure-runner`, `closure-generator`) need
  re-measuring if these import edges change.
- **Fix:** scope the *Files* sentence to content ("none imports the generator for content"). Name each remaining use
  (`publish_rows`, `INDEX_TITLE`/`INDEX_DEK`, the presence refusals) and say what happens to it: it stays, or it
  moves (for example `index_title`/`index_dek` keys in `docs/backlog-page.json`). Add a step that re-runs
  `--component-closure` for the three readers and the wave-1 targets after Task 9.

### R1-CL-M5 — Task 13's `suite_rc` call passes a tuple where an int is required

- **Where:** plan line 665 (Task 13, *Produces*: `suite_rc(passed, ran, not_run_names())`).
- **Scenario:** `fixture_git.suite_rc(passed: int, ran: int, not_run: int)` evaluates `not_run > 0`, and
  `not_run_names()` returns a tuple. In Python 3, `() > 0` raises `TypeError`. A builder who follows the interface
  literally crashes the self-test on its last line, and the suite reports a traceback where it should report rc 4.
- **Fix:** write `suite_rc(passed, ran, len(not_run_names()))`, which is the form existing callers use.

### R1-CL-M6 — "every world is built by `build_world`" would put a non-shipped module into the generator's closure

- **Where:** plan lines 57–58 (global constraint); Tasks 11–12 (the generator's own self-test cases); W-7 (line 82).
- **Scenario:** the constraint covers every case. But `mkt_isolate.py` is not a shipped component, so it appears in
  no `components.json` entry. If the generator's self-test (shipped with `gen-backlog-page`, cut I) imports
  `mkt_isolate` to follow the rule, the shipped component gains an edge to a file outside every shipping set, and W-7
  (`--closure … --subset explain-wave-2`) goes red. The rule also asks for "the page root in disjoint directories",
  but `World` has no page-root field: `EXPLAINER_SERVE_ROOT` is set by the driver, so cases that follow the rule have
  nowhere to get a page root from.
- **Fix:** scope the constraint to the instrument's cases (`check-explain-wave1`'s `--wave 2` targets and the
  acceptance driver). For shipped suites, require their own fixture world (`fixture_git`, which is shipped) with
  `HOME` and the page root in disjoint temp directories. State where the page root is set.

### R1-CL-L7 — `_depends_roots` is given the wrong return type

- **Where:** plan line 520 (Task 9, *Produces*: `_depends_roots(data: dict) -> list[str]`).
- **Scenario:** today `_depends_roots` returns `list[tuple[str, str]]`, and `audit` unpacks each item as
  `for item, root in _depends_roots(...)`. A builder who follows the declared `list[str]` breaks G3's unpacking, or
  has to change `audit` without being told to.
- **Fix:** declare `-> list[tuple[str, str]]`, the type it returns today.

### R1-CL-L8 — Task 3's triggers describe seams `codex-review.py` does not have

- **Where:** plan lines 292–293 (Task 3, behaviours 1 and 2).
- **Scenario:**
  - `main` has no runner injection. The wrapper's self-test stubs `codex` through `PATH`, so "`main` with a stub
    runner" describes a seam that does not exist.
  - The "retry" is a loop over candidate models, not a retry of one call.
  - `main` writes verdicts at several `emit` sites, including refusals made before any Codex run. The plan does not
    say whether those records carry `started_at`/`ended_at` (absent, or equal times), so Task 4 cannot know whether
    a missing field means "an old record" or "refused before any run".
- **Fix:** describe the triggers as a PATH-stubbed `codex` that fails the first candidate model and succeeds on the
  second. State that refusals before any run omit both keys, which is how `verdict_record` already handles
  `loosening_answers=None`, and make Task 4 grade such a record `reconstructed`.

### R1-CL-L9 — Task 2 leaves out part of backlog #789's fix

- **Where:** plan lines 245–262 (Task 2).
- **Scenario:** backlog row 789 also asks to drop, or justify, `accept_main`'s own copy of the port check once
  `preflight` refuses ports outside 1–65535. Task 2 adds the `preflight` check but leaves the copy alone, so two
  rules for one bound remain and can drift.
- **Fix:** add a checklist line: remove `accept_main`'s port check in favour of `preflight`, or keep it with a
  one-line reason.

### R1-CL-L10 — Task 2's except clause drops today's `_CSS.CannotRun` member

- **Where:** plan line 252 (Task 2, *Produces*).
- **Scenario:** today's clause is `(NotRun, iso.CannotRun, OSError, *((_CSS.CannotRun,) if _CSS is not None else ()))`.
  The plan's `(NotRun, iso.CannotRun, OSError)` matches the backlog row's fix, but it does not say whether the
  `_CSS` member is dropped deliberately. If it is dropped by accident, a `check-shipping-sets` `CannotRun` escapes as
  a traceback.
- **Fix:** write the target clause with the `_CSS` member kept, or say why it is removed.

## Summary

| Severity | Count |
|---|---|
| BLOCKER | 0 |
| HIGH | 1 |
| MEDIUM | 5 |
| LOW | 4 |

The plan's measured figures all reproduce. The defects are:

- one answer applied against the owner's Q11-A (H1);
- an ordering among the prerequisites that the plan calls independent (M2);
- one case that cannot pass at its own task's head (M3);
- three interfaces that do not match the code they consume (M4, M5, M6).

VERDICT: NOT CONVERGED
