# Mutation harness early stop, opt-in per guard — implementation plan (backlog #481)

> **Anchor:** `dev-speed` — **ADR:** none
> **Goal:** A change gets its verdict as fast as the evidence allows, with mutation coverage identical.

**Status:** 🟠 current — DRAFT plan, written 2026-12-03. Phase 2: dual adversarial review to convergence or the
round cap (`docs/review-method.md` §0 Q4c) before any task is dispatched. Nothing is built. It supersedes
backlog #405's withdrawn design (the harness inferred the stop from printed text) and implements #481's sound
shape (the SUITE stops itself, under an environment variable naming the expected cases).

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax.

**Goal:** When a mutant's suite has reported every case its manifest entry names as red, the suite stops running
cases, runs its own summary and exit checks, and exits with a code that says "stopped". The harness records the
kill exactly as it would have after a full run. Six opted-in guards are expected to lose 60–93% of their mutant
seconds. That is about a third of the sweep's predicted seconds, and these are INFERRED figures (see *Measured
basis*).

**Architecture:**
- One stdlib module, `scripts/suite_stop.py`, owns the case counter, the stop decision and the exit code.
- A guard opts in by declaring a top-level constant, which the harness reads by AST and never executes.
- The harness sets one environment variable for an opted-in target's MUTANT runs only. It reads a new exit code
  (5), never a line of text.
- Controls, re-controls, survivor re-runs and the nightly seeded sweep stay FULL. The full runs are the
  backstop that would show a wrong early verdict.

**Tech Stack:** Python 3 standard library; each script's own `--self-test`; mutation manifests under
`scripts/mutations/`; `scripts/check-plan-code.py --mutate`.

---

## Measured basis

The detail and every command are in the coordinator's scratchpad (`landing-measure-481.md`,
`landing-plan-481.md`). The figures are local, on a Mac, run in a `stage_tree` copy under `mutation_env`.

**The six largest targets.** Size is `_item_cost` of `scripts/sweep-costs.json` × the manifest's entry count,
plus control and re-control. Their shares are of the 59,831 s total over 110 targets:

| target | entries | s / mutation | share of sweep |
|---|---|---|---|
| explainer-serve | 186 | 85.0 | 26.7% |
| check-plan-code | 373 | 15.3 | 9.6% |
| check-merge-ready | 212 | 23.0 | 8.2% |
| check-shipping-sets | 229 | 16.3 | 6.3% |
| check-usage-pace | 223 | 11.1 | 4.2% |
| check-main-drivable | 208 | 10.9 | 3.8% |

Together they are 58.9% of the sweep. The earlier measurement ranked by CI seconds and put `session-state` (3.5%)
sixth; the table above is the harness's own price table.

**Where the named case fails, as a fraction of the suite's wall time.** Two instruments, which disagree for
explainer-serve:

| target | SAMPLED mutants (n of N), mean fraction → saving | ALL entries, from a green run's per-case report time → saving |
|---|---|---|
| explainer-serve | 5/186, .595 → 40% | 186/186, .359 → 64% |
| check-plan-code | 6/373, .416 → 58% | 373/373, .390 → 61% |
| check-merge-ready | 6/212, .273 → 73% | 212/212, .290 → 71% |
| check-shipping-sets | 6/229, .379 → 62% | 229/229, .186 → 81% |
| check-usage-pace | 6/223, .054 → 95% | 223/223, .164 → 84% |
| check-main-drivable | 6/208, .186 → 81% | 208/208, .068 → 93% |

- The sampled column is MEASURED: real mutants, the named `[FAIL]` line timestamped.
- The all-entries column is INFERRED. It assumes a mutant does not change how long the cases before its named
  case take.
- Price × entries × (1 − fraction) gives a saving of 19,806 s (33% of the table) from the sampled column and
  24,320 s (41%) from the all-entries column. Both are upper bounds; see *What it does NOT save*.

---

## The design

### D1. How a guard opts in

- A guard declares `MUTATION_EARLY_STOP = True` at module top level.
- The harness reads it with `ast` from the CLEAN source, at manifest load. The precedent is
  `PINS_FILE`/`pin_display`, which reads declarations by AST and never executes them.
- A mutation therefore cannot switch its own guard's mode.
- Editing the constant is an edit to the guard, so the guard's own manifest is selected (`select_manifests`).
- Any value other than the literal `True` is a load problem that names the file. It never means "off".

### D2. How the suite signals, with no text parse

The harness sets `PLAN_CODE_STOP_AT=<JSON list of the entry's expect names>` in the mutant's environment, and
only there. The suite runs its cases through `suite_stop.run(body, tail)`:

1. `body(st)` runs the cases. Each case reports its own `[FAIL] <name>…` line first, unchanged, because
   `parse_fail_names` still attributes the kill. It then calls `st.record(name, passed)` LAST.
2. `st.record` counts the case. Once every name in `PLAN_CODE_STOP_AT` has been recorded as failed, by exact
   equality, it raises `suite_stop.Stopped`. `Stopped` is a `BaseException` subclass, so `except Exception`
   does not swallow it.
3. The stop is STICKY: every later `st.record` raises again. A suite's `except BaseException` (check-merge-ready
   has several) cannot run on past the stop without being caught (rule F3).
4. `run` catches only its own `Stopped`, then ALWAYS calls `tail(st)`. The tail is the suite's own summary
   print, `report_not_run` and exit checks, and it runs in BOTH modes.
5. The exit code is `fixture_git.suite_rc` over the module's counts, combined with the tail. If the stop fired
   and the combined rc is 1, `run` returns **5** (`suite_stop.STOPPED_RC`). In every other case it returns the
   rc a full run's tail would compute.

Exit code 5 is unused by any suite's `--self-test` today. It was measured 2026-12-03: its only occurrence is
inside a fixture string in `check-explain-wave1.py`.

`suite_stop` reads `PLAN_CODE_STOP_AT` once and pops it from `os.environ`. `check-plan-code.child_env` also pops
it, so a suite that runs NESTED harnesses (check-plan-code's own) never passes it on.

### D3. Attribution stays the harness's, unchanged

- The stop waits for ALL named cases. 214 of 3,313 entries name two or more (backlog #481).
- A case that fails EARLIER than the named ones is just one more name in `fails`. `run_mutations` still
  requires each `expect` entry to match exactly one red case, by equality. An early unrelated failure never
  triggers the stop and never satisfies attribution.
- Why a stopped run is reported the same as a full run:
  1. The module's failure count only grows, so once a named case has failed, a full run's rc is ≥ 1 too.
  2. Every case before the stop ran identically, given the same input.
  3. The tail runs in both modes.

  So the stop can turn a full run's **NOT CHECKED** into a **KILLED** (when a LATER case would have timed out
  or left cases NOT RUN). It can never turn **SURVIVED** into **KILLED**. That one-way difference is stated as
  a bound, not hidden.
- **Duplicate case names.** In a full run a duplicate would make a want match twice, so the entry is not
  attributed. A stopped run ends before the second report and would attribute it. `st.record` therefore refuses
  a name it has already recorded: the duplicate is recorded as its own failed case, `duplicate case name: <n>`,
  so every CONTROL goes red on it. Measured 2026-12-03: none of the seven suites profiled reports any name
  twice.

### D4. Fail-loud rules (each one is a row in Task 2's table)

| # | What the harness observes | Verdict |
|---|---|---|
| F1 | opted-in target, its PROBE run (D5) is not rc 5 with exactly one case recorded | every mutation of that target NOT CHECKED, red, "opted in but not wired" |
| F2 | mutant run with the variable set, rc 1, every want attributed | NOT CHECKED, red: "opted in, named cases red, but the suite did not stop" |
| F3 | the stop fired but `Stopped` never reached `run` (swallowed) | `run` returns 2 (CANNOT RUN), so the mutant is NOT CHECKED |
| F4 | rc 5 when the variable was NOT set (control, re-control, survivor re-run, seeded run, or a target that did not opt in) | CANNOT RUN, red |
| F5 | rc 5 but some want is not matched exactly once | NOT CHECKED, red (the module stopped on names the harness cannot see) |
| F6 | rc 0 | survivor, exactly as today: `rerun_fresh` in FULL mode decides FLAKY or SURVIVED |
| F7 | rc 2 or rc 4 | unchanged (NOT CHECKED) |

None of them is ever a pass. F2 and F4 are what stop an opt-in from degrading silently into "slow but green".

### D5. The probe — a positive signal, once per target

- Before the mutants of an opted-in target, the harness runs its clean suite once with `PLAN_CODE_STOP_PROBE=1`.
- The module treats the first recorded case as the stop trigger, so the probe costs about one case plus
  interpreter start-up and the tail.
- Expected: rc 5, `st.recorded == 1`.
- This proves the wiring before any mutant seconds are spent. Without it, a guard that declares the constant
  but never calls `st.record` would be found only per mutant (F2), after a full-length run each.

### D6. Where early stop does NOT apply

- Seeded runs (`--seeds`, the nightly) stay FULL. They are the soundness backstop: a wrong early verdict shows
  up as a nightly red on a mutant the PR said was killed.
- An empty or absent `expect` gets no variable.
- A survivor re-run never gets the variable.

---

## What it does NOT save — the bound

- **Staging, control and re-control.** They run FULL, every time, for every opted-in target.
- **Survivors.** rc 0 runs to the end, then `rerun_fresh` runs it again, FULL.
- **The nightly seeded sweep.** About 104–120k s, unchanged (D6).
- **The 41% of the sweep in the 104 targets that do not opt in.**
- **Interpreter start-up, import and the tail of every stopped mutant.** The all-entries column measures from the
  first instruction of `_self_test`, so it overstates the saving by that fixed cost.
- **Mutants whose named case is near the end.** Explainer-serve's sampled kills sit at .71–.76 of the run, and
  that is why its two columns disagree (40% vs 64%).
- **Local `--only explainer-serve`.** It still exceeds the 10-minute local budget (186 × 85 s × ~.36 ≈ 5,700 s
  at CI speed, and local runs are 2.4–5.7× slower). Its proof stays a DRAFT pull request's CI run.
- **The PR critical path is not shortened in proportion.** Shards are packed by `sweep-costs.json`'s FULL
  prices (D7), so a shard of opted-in targets finishes early and leaves its runner idle until prices learn.
- **Coverage.** It is exactly as before, never more: early stop changes no verdict except NOT CHECKED → KILLED
  (D3).

---

## Sweep-cost and sweep-growth effects

- **`scripts/sweep-costs.json` keeps FULL prices** (this plan's choice; *Open decisions* O3). Under-pricing
  would let the partitioner overfill a shard, and the nightly still pays full price. Effect: PR shards holding
  opted-in targets finish early. The predicted cost does not fall until the prices are re-measured.
- **`scripts/check-sweep-growth.py` (backlog #755).** Each task below that adds manifest entries appends its
  priced seconds to `scripts/sweep-growth.jsonl` in its own pull request:
  - Task 1's new target `suite_stop` (control + re-control + N × its price);
  - each adoption task's wiring mutations (about 3 per guard, at that guard's FULL price).

  A price cut never buys allowance (#755), so nothing here earns credit.
- **Selection.** Task 2 edits `check-plan-code.py`, so its PR runs the sampled harness selection. Tasks 3–8 each
  select their own guard's manifest.

---

## Global Constraints

- **Never edit a guard's case logic to make it stop.** A guard adopts by moving its summary and exit code into
  a `tail` and calling `st.record` from its reporter. A case's assertions do not change.
- **Every script edit is a two-file edit** with `scripts/mutations/<stem>.json`. After any edit, run the
  all-manifest anchor resolve.
- **A self-test failure line keeps the shape `[FAIL] <case name>: …`**, and the summary line stays last.
  `parse_fail_names` and `check-selftest-counts.py` parse them.
- **rc 2 is CANNOT RUN, rc 4 is NOT RUN, rc 5 is STOPPED.** A suite run without the variable never exits 5 (F4).
- **Cite code by symbol, never by line number.** Never read `.claude/plans/`.

### The standard per-task footer

`docs/process-checklists.md` → *Per-Task Checklist*, applied to each task:
1. `TaskCreate` its items.
2. Behaviours-table Codex review where the checklist's conditions hold. Tasks 1 and 2 qualify (more than 8
   behaviours and multiple error paths).
3. Red first.
4. Both review halves per the round topology.
5. The declared case count is updated.
6. `python3 scripts/check-plan-code.py --mutate . --only <script>` for each script edited. For explainer-serve,
   use the DRAFT PR's CI sweep instead (the local budget).
7. The PR-only gates (`check-fixture-variation`, `check-shipping-sets --map`, `check-reference-namespace`) run
   locally before the push.

---

## File map

| File | Task | Change |
|---|---|---|
| `scripts/suite_stop.py` (new) | 1 | `Stopped`, `STOPPED_RC = 5`, `State.record`, `run(body, tail)`, the probe, `--self-test` |
| `scripts/mutations/suite_stop.json` (new) | 1 | the module's mutations |
| `scripts/check-plan-code.py` | 2 | `opts_in(src)`; variable set per mutant; F1–F7; the probe; `child_env` pops; evidence `early_stop` |
| `scripts/mutations/check-plan-code.json` | 2, 4 | the harness rows' mutations; later the adoption wiring |
| `scripts/<guard>.py` + its manifest | 3–8 | `MUTATION_EARLY_STOP = True`, a tail, `st.record` in the reporter |
| `scripts/sweep-growth.jsonl` | 1–8 | one growth line per task that adds entries |
| `docs/backlog.md`, roadmap | 9 | #481 ticked with the realised saving |

---

## Task 1: `scripts/suite_stop.py` — the module and its own suite

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | no variable: nothing stops | `run` with 5 cases, 2 red, no env | all 5 recorded, rc 1, tail ran once |
| 2 | stops after the named case | env `["c2"]`, c2 red | c3–c5 not run, tail ran, rc 5 |
| 3 | waits for ALL named | env `["c2","c4"]`, both red | stops after c4, never after c2 |
| 4 | an earlier unnamed red does not stop | env `["c4"]`, c1 red, c4 red | c2, c3 ran; stops after c4 |
| 5 | a named case that PASSES never stops | env `["c2"]`, c2 green | full run, rc as full |
| 6 | sticky | a body that catches `Stopped` with `except BaseException` and records again | the next record raises again |
| 7 | swallowed stop | the body swallows every `Stopped` and returns | rc 2, message names "stop swallowed" (F3) |
| 8 | the tail runs in both modes and its rc wins when it is not 1 | the tail returns 4 after a stop | rc 4, not 5 |
| 9 | the tail rc 1 (a staged file it reads is wrong) is the SAME in both modes | the round-5 fixture: the tail reads a file the case does not touch | full rc = early rc's underlying 1; never a 0→5 change |
| 10 | duplicate name | `record("a")` twice | the second is a failed case `duplicate case name: a` |
| 11 | the variable is popped | after `run` reads it | `PLAN_CODE_STOP_AT` not in `os.environ`; a child does not inherit it |
| 12 | malformed variable | `PLAN_CODE_STOP_AT=notjson` or `[]` | rc 2 CANNOT RUN at the first record, never a silent full run |
| 13 | the probe | `PLAN_CODE_STOP_PROBE=1` | stops after the first record, rc 5, recorded 1 |
| 14 | the body returns a value | a body that returns 1 | a `TypeError` at `run`, so the rc is the tail's, never the body's |
| 15 | not on the main thread | `record` from a worker thread | raises `RuntimeError`, counted as a failed case |

- [ ] Write 15 red cases.
- [ ] Implement until they are green.
- [ ] Manifest: one mutation per row's guarding line, each naming its case. For example, drop the sticky flag →
  case 6; `>=` for `==` on the want set → case 3; skip the tail on stop → case 9; return 1 not 5 → case 2.
- [ ] Growth line. Footer.

## Task 2: the harness reads the opt-in and the rc (`check-plan-code.py`)

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | `opts_in` reads the constant by AST | src with `MUTATION_EARLY_STOP = True` / absent / `= 1` / inside a function | True / False / load problem / False |
| 2 | a mutant of an opted-in target gets the variable | fixture target opted in | child env has `PLAN_CODE_STOP_AT` = the entry's wants as JSON |
| 3 | controls and re-controls never get it | same | control env lacks it |
| 4 | survivor re-run and seeded runs never get it | rc 0 mutant; `--seeds` | `rerun_fresh` / seeded env lacks it |
| 5 | rc 5 + every want attributed | stopped fixture | KILLED, attributed, evidence `early_stop: true` |
| 6 | F2 | opted-in fixture that ignores the variable | NOT CHECKED, red, message names the target |
| 7 | F4 | non-opted fixture exiting 5 | CANNOT RUN, red |
| 8 | F5 | rc 5, a want unmatched | NOT CHECKED, red |
| 9 | F1, the probe | opted-in fixture with no `st.record` call | every mutation of it NOT CHECKED before any mutant runs |
| 10 | `child_env` pops it | the variable in the harness's own env | absent from every child |
| 11 | ⛔ the #481 FAILS-IF | a constructed suite whose exit a staged `.md` controls (#405 round 5) | early and full verdicts EQUAL, both modes run in the case |
| 12 | an earlier unrelated red | fixture: c1 red (unnamed), c3 named red | KILLED via c3 only; c1 in `fails`, not counted as the kill |
| 13 | empty or absent `expect` | entry with no expect | no variable set |

- [ ] Write the cases red. Case 11 is the one #481 says the design fails without.
- [ ] Implement them, along with the manifest rows. For example: set the variable for controls → case 3; treat
  rc 5 as caught without attribution → case 8; drop the pop in `child_env` → case 10; read `opts_in` from the
  mutated source → a case where a mutation removes the constant and the verdict changes.
- [ ] Growth line. Footer.

## Tasks 3–8: adopt, one guard per pull request, in this order

The order is by INFERRED seconds saved: 3 explainer-serve (6.4–10.1k s), 4 check-merge-ready (3.5k),
5 check-plan-code (3.3–3.5k), 6 check-shipping-sets (2.3–3.0k), 7 check-usage-pace (2.1–2.3k),
8 check-main-drivable (1.9–2.1k). Each task does the same steps:

- [ ] **Split the body.** Move the summary print and `return fixture_git.suite_rc(...)` into `_self_test_tail(st)`,
  and pass `st` to the body.
- [ ] **Wire the reporter.** The suite's `case`/`check` prints its line, then calls `st.record(name, passed)`
  last. For explainer-serve this is both report sites in its `for name, fn in cases` loop.
- [ ] **Audit escapes.** List every `except BaseException` and every thread that could call the reporter. Each
  must re-raise `suite_stop.Stopped` or never reach `st.record`. Record the list in the PR body.
- [ ] **Add the wiring mutations to the guard's manifest:**
  - drop the `st.record` call → the probe's F1;
  - swap `tail` for a bare return → the round-5 case;
  - remove the constant → no saving, the same verdicts (a manifest row expecting nothing is not allowed, so
    this one is asserted by Task 2's case 1, not here).
- [ ] **Re-check the declared case count.** It stays the same: `st.record` replaces the suite's own counters, and
  a stopped run's summary prints `ran/total`.
- [ ] **Run the PROBE locally,** then `--mutate . --only <guard>` (or the DRAFT PR's CI for explainer-serve).
  Compare the sweep's seconds for the guard with its last full run, and write both into the PR body.
- [ ] **Task 8 only.** check-main-drivable's hard-coded memo-lifetime stop (PR #486, backlog #427) STAYS. It is a
  stop for every run, not a mutation stop, and returns rc 1 before the tail. Under the module it becomes a
  `Stopped`-independent early `return` that the tail must still follow. The task moves it to call the tail, so
  its summary is not skipped, and keeps its message.
- [ ] Footer.

## Task 9: the record

- [ ] After all six are merged, take the first GREEN PR sweep that selects them all and the last full nightly.
  From them, write the realised per-target mutant seconds into backlog #481's row. These are MEASURED; this
  plan's figures are INFERRED.
- [ ] Tick #481 and the roadmap row in the same PR.
- [ ] Decide O3 from the measured seconds.

---

## The alternative: reorder explainer-serve's slow cases

Measured 2026-12-03 from one green run of explainer-serve's 416 cases (per-case wall time):
- 46 cases take more than 1 s each. Together they take 125 s of 140 s.
- Those slow cases are named by 54 manifest entries, so they cannot all move.
- Moving the 25 slow cases that no entry names (each over 0.5 s) to the end lowers the mean named-case stop
  point from .359 to .241 of the run. INFERRED by replaying the measured durations in the new order, assuming
  the cases are independent.

**Verdict: a COMPLEMENT, not an alternative.**
1. **No saving on its own.** The harness runs every suite to its end, so a reordered suite costs exactly what it
   costs today. Reordering only moves the stop point that this plan creates.
2. **Small, with a risk attached.** With early stop it adds about 12 points for one guard, roughly 1,900 s,
   against a risk this plan does not otherwise take. Explainer-serve's cases share servers, ports and
   registration state built earlier in the run, and a moved case can pass or fail because of what ran before it
   (`a-case-can-pass-for-an-ambient-reason`).
3. **It decays.** Every new slow case that no entry names, if appended, undoes it.

It is filed as a follow-up to Task 3, worth doing only if Task 9's measured explainer-serve saving is below 50%.
It would need a case proving order-independence of the moved block (run the block first and last; same verdicts).

---

## Open decisions (this plan's choices, each open to a reviewer)

- **O1 — the rc value.** The plan picks 5 (unused). Alternative: reuse 1 and signal the stop through a file.
  Rejected, because a file is a second channel and #405 died on a second channel.
- **O2 — how a guard opts in.** The plan picks an AST-read constant in the guard. Alternative: a registry data
  file. Rejected for now: a registry is a second place to keep in sync with the guard's wiring, and the probe
  (D5) already proves the wiring per target.
- **O3 — prices.** The plan keeps FULL prices. Alternative: an `early` per-mutation column in `sweep-costs.json`
  (schema bump), used for PR partitions only, while the nightly keeps full. Decide from Task 9's measurement.
- **O4 — the nightly stays FULL.** Changing that would remove the backstop D3 relies on. Not proposed.
- **O5 — who prints.** The plan keeps the suite printing its own `[FAIL]` line. Moving printing into the module
  would make the contract one place, but it touches every suite's text.
- **O6 — the sixth guard.** By the price table it is check-main-drivable; by CI seconds it was session-state
  (73% inferred saving, 2,066 s). The plan follows the price table. session-state is the natural seventh.

## Post-Plan Gate

Dual adversarial review per `docs/process-checklists.md` → *Post-Plan Gate Checklist*. Both halves run in
round 1, then they alternate. Rounds are saved under `docs/reviews/{codex,claude,coordinator}/plan-481-r<N>-*.md`.
At convergence: notify and proceed; from round 4 findings are FILED unless a BLOCKER.

Reviewers are asked to REFUTE:
- (a) that D3's "never SURVIVED → KILLED" holds for any suite whose tail's verdict depends on a case after the
  stop;
- (b) that F2 cannot fire on a correctly wired guard. For example, can a named case be reported through a path
  that bypasses `st.record`?
- (c) that the probe proves the reporter used by MUTANT runs, not only the first case's;
- (d) each open decision.
