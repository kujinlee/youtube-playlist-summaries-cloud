# Mutation harness early stop, opt-in per guard — implementation plan (backlog #481)

> **Anchor:** `dev-speed` — **ADR:** none
> **Goal:** A change gets its verdict as fast as the evidence allows, with mutation coverage identical.

**Status:** 🟠 current — DRAFT plan, written 2026-12-03, review round 1 folded the same day. Phase 2: dual
adversarial review to convergence or the round cap (`docs/review-method.md` §0 Q4c) before any task is dispatched.
Nothing is built. It supersedes backlog #405's withdrawn design (the harness inferred the stop from printed text)
and implements #481's shape (the SUITE stops itself, under an environment variable naming the expected cases).

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax.

**Goal:** When a mutant's suite has recorded every case its manifest entry names as failed, the suite stops
running cases, prints its summary and exits with a code that says "stopped". The harness records the kill. Six
opted-in guards are ESTIMATED to lose 60–93% of their mutant seconds, about a third of the sweep's predicted
seconds (see *Measured basis*: every saving figure in this plan is an estimate).

**Architecture:**
- One stdlib module, `scripts/suite_stop.py`, owns the case counter, the `[FAIL]` line, the summary line, the
  stop decision and the exit code. A guard keeps only its cases.
- A guard opts in by declaring a top-level constant, which the harness reads by AST and never executes.
- The harness sets one environment variable for an opted-in target's MUTANT runs only, and reads a new exit
  code (5).
- Controls, re-controls, survivor re-runs and the nightly seeded sweep stay FULL.

**Tech Stack:** Python 3 standard library; each script's own `--self-test`; mutation manifests under
`scripts/mutations/`; `scripts/check-plan-code.py --mutate`.

---

## Round 1's central finding, and the decision

Both review halves found the same flaw. Early stop skips the cases after the named one, and a skipped case can
change what a full run reports: the exit rule may read state a later case writes (Codex 1), a later case may end
the process with rc 0 (Claude H1), and a later case may report the named name a second time (Codex 3, Claude L2).
The first draft claimed "never SURVIVED → KILLED". That claim was false.

**Decision: redefine the kill, and refuse a guard that cannot honour the definition.** No early stop can know
what code it did not run, so exact equality with a full run is not available for arbitrary Python. What is
available is a kill that does not READ anything a later case can change:

> **A stopped kill** = every case the entry names was RECORDED as failed through `suite_stop`, each exactly
> once; the stop reached `suite_stop.run`; the process exited through the module's own exit rule, which is a
> function of the module's counts only; and the module's summary line was printed.

Three structural rules make a full run of an ADOPTED suite agree with that definition:

1. **The exit rule belongs to the module, not the guard.** `run` returns `fixture_git.suite_rc` over its own
   counts. A guard may pass a `tail`, but a tail can only turn a green run red. It is never consulted once a case
   has failed, so no state a later case writes can turn a failed run green.
2. **`run` catches everything the body raises, in BOTH modes.** A `SystemExit`, `KeyboardInterrupt` or any other
   exception that leaves the body is recorded as one failed case. A later case that raises `SystemExit(0)` then
   gives a full run rc 1, never rc 0.
3. **The module prints the `[FAIL]` line.** A name recorded twice is printed as `duplicate case name: <n>`, so
   the first report stays the only line carrying that name, in a full run and a stopped run alike.

A guard is refused (D5, the red probe) when a failure recorded in its clean suite does not come out of the
process as rc 1 after every case has run.

**What is tested, and what is not.**
- MEASURED 2026-12-03 (this fold, local Mac): 57 real mutants of the six guards, each run FULL, 19 of them naming
  two or more cases. The full-run harness rule (`rc == 1` and every name red exactly once) and the stopped-kill
  rule applied to the same run's ordered output up to the last named `[FAIL]` gave the SAME verdict on all 57:
  KILLED. In 29 of the 57 further cases went red after the stop point; none of them repeated a named name. The
  sample is 12 each of check-plan-code, check-shipping-sets, check-usage-pace and check-main-drivable, 6 of
  check-merge-ready and 3 of explainer-serve (seed 4811, half drawn from multi-name entries where they exist).
- The stopped verdict there is EMULATED from a full run's output. Nothing is built, so no suite was actually
  stopped. Zero disagreements in 57 bounds the disagreement rate below about 5% at 95% confidence, no better.
- MEASURED, from the 38 shard logs of full PR run 47040713975: every shard reported all of its mutations killed
  and attributed, in full runs. For today's entries a full run therefore already says KILLED. That a stopped run
  says the same for EVERY entry is INFERRED from it (it assumes the cases before the stop run identically), not
  measured.
- NOT TESTED: the three structural rules. Each is a named behaviour in Task 1 or Task 2 and is proven there.

**Where a stopped run and a full run still differ.** These are not closed, and no property is claimed for them:

| A case AFTER the stop would have… | full run | stopped run | Why it stays |
|---|---|---|---|
| hung past the suite's time limit | rc 2, NOT CHECKED | KILLED | CI is red either way; the named case did fail |
| ended the process without raising (`os._exit`, a signal, a kill) with rc 0 | SURVIVED | KILLED | ⚠ the one WRONG verdict: CI would be green on that mutant. Nothing in-process can catch it |
| printed `[FAIL] <a named name>` itself, bypassing the module (a raw `print`, a child's echoed output) | not attributed, red | KILLED | the module cannot see a line it did not print |

- The nightly seeded sweep stays FULL (D6), so each of these shows up there as a red on a mutant a pull request
  recorded as KILLED, up to about 38 hours later.
- Tasks 3–8 list every `os._exit` and every raw `[FAIL]` print a guard's suite process can reach. MEASURED by
  grep 2026-12-03: explainer-serve has two `os._exit(1)` sites; the other five guards have none in their own file.
- If the owner judges the second row unacceptable, the alternative is not to build early stop (*Open decisions*
  O8).

---

## Measured basis

The detail and every command are in the coordinator's scratchpad (`landing-measure-481.md`,
`landing-plan-481.md`, and this fold's `f481/`). The figures are local, on a Mac, run in a `stage_tree` copy
under `mutation_env`, with 2–6 runs going at once.

**The six largest targets.** Size is `_item_cost` of `scripts/sweep-costs.json` × the manifest's entry count,
plus control and re-control. Their shares are of the 59,831 s total over 110 targets:

| target | entries | s / mutation | share of sweep |
|---|---|---|---|
| explainer-serve | 186 | 85.0 (an estimate by ratio, not a CI timing: the table's own `sources` note) | 26.7% |
| check-plan-code | 373 | 15.3 | 9.6% |
| check-merge-ready | 212 | 23.0 | 8.2% |
| check-shipping-sets | 229 | 16.3 | 6.3% |
| check-usage-pace | 223 | 11.1 | 4.2% |
| check-main-drivable | 208 | 10.9 | 3.8% |

Together they are 58.9% of the sweep. The earlier measurement ranked by CI seconds and put `session-state` (3.5%)
sixth; the table above is the harness's own price table.

**Where the named case fails, as a fraction of the suite's wall time.** Two instruments:

| target | SAMPLED mutants (n of N), mean fraction → saving | ALL entries, from one green run's per-case report time → saving |
|---|---|---|
| explainer-serve | 5/186, .595 → 40% | 186/186, .359 → 64% |
| check-plan-code | not used (see below) | 373/373, .383 → 62% |
| check-merge-ready | 6/212, .273 → 73% | 212/212, .290 → 71% |
| check-shipping-sets | not used (see below) | 229/229, .175 → 82% |
| check-usage-pace | 6/223, .054 → 95% | 223/223, .164 → 84% |
| check-main-drivable | 6/208, .186 → 81% | 208/208, .068 → 93% |

- **Two rows were re-measured in this fold.** The first draft's profiling runs of check-shipping-sets and
  check-plan-code were NOT green: 170 of 209 and 505 of 508 cases passed, because the staged copy had no
  `node_modules/typescript`. Re-run 2026-12-03 with it present: 209/209 and 508/508, and the all-entries
  fractions moved from .186 to .175 and from .390 to .383. Their SAMPLED runs (6 each, .379 and .416) were made in
  the same incomplete staging, so they are dropped rather than quoted.
- The sampled column is MEASURED on real mutants, with the named `[FAIL]` line timestamped. Five or six mutants
  per guard is a small sample, and the fractions are bimodal.
- The all-entries column is INFERRED. It assumes a mutant does not change how long the cases before its named
  case take, and it starts the clock at the first instruction of `_self_test`.
- Price × entries × (1 − fraction), from the all-entries column: 24,401 s over the six guards, 41% of the table.
  From the sampled column, over the four guards that have one: 14,142 s. Both are ESTIMATES. Neither is a bound:
  the sample is small, the assumption can fail in either direction, and *What it does NOT save* lists costs they
  leave out.

---

## The design

### D1. How a guard opts in

- A guard declares `MUTATION_EARLY_STOP = True` at module top level.
- The harness reads it with `ast` from the CLEAN source, at manifest load. The precedent is
  `PINS_FILE`/`pin_display`, which reads declarations by AST and never executes them.
- A mutation therefore cannot switch its own guard's mode.
- Editing the constant is an edit to the guard, so the guard's own manifest is selected (`select_manifests`).
- Any value other than the literal `True` is a load problem that names the file. It never means "off".

### D2. The module: one reporter, one exit rule

The guard's `--self-test` returns `suite_stop.run(body, summary, tail=None)`.

1. **`body(st)` runs the cases.** Each case reports through `st.record(name, passed, detail=None)`, which is the
   ONLY thing that prints a failure line: `  [FAIL] <name>` or `  [FAIL] <name>: <detail>`. The shape
   `parse_fail_names` reads is unchanged. The name the module matches is the name it printed.
2. **`st.record` refuses a name it cannot attribute.** A name already recorded, a name with leading or trailing
   whitespace, a name holding a newline or `": got "`, and a call from a thread other than the main one are each
   recorded as a failed case of their own (`duplicate case name: <n>`, `unprintable case name`, `record off the
   main thread`). This holds in both modes, so the CONTROL goes red on it.
3. **The stop.** The module keeps `left`, the set of names from `PLAN_CODE_STOP_AT` not yet recorded as failed.
   A failed record removes its name. When `left` becomes empty, `st.record` raises `suite_stop.Stopped`, a
   `BaseException` subclass.
4. **The stop is STICKY.** Once it has fired, every later `st.record` raises again before counting or printing.
5. **`run` catches everything.** `Stopped` marks the stop as having reached `run`. Any other exception leaving
   the body, `SystemExit` included, is recorded as the failed case `suite body ended early: <type>`. A body that
   returns anything but `None` is recorded as the failed case `suite body returned a value`.
6. **A swallowed stop is CANNOT RUN.** If the stop fired and `Stopped` did not reach `run`, `run` prints
   `stop swallowed` and returns 2 (rule F3), whatever the body did afterwards.
7. **The summary.** `run` prints `summary` filled with the module's counts as the LAST line, in both modes. Each
   guard passes the text it prints today, so `summary_total` and `check-selftest-counts.py` read it unchanged. A
   stopped run's total is the number of cases that ran.
8. **The exit code, one rule:**
   - full run: `rc = fixture_git.suite_rc(passed, ran, fixture_git.report_not_run())`. Then, only if `rc == 0`
     and a `tail` was given and `tail(st)` is true, `rc = 1`. The tail's own printed line (check-plan-code's
     declared-count drift) is unchanged.
   - stopped run: 5 (`suite_stop.STOPPED_RC`). The tail is not run: at least one case has failed, so it could
     not change the result, and on a truncated run it would only report a false count drift.
   - A full run of an adopted suite therefore exits exactly as it does today, unless its body ends early (5
     above), which today can exit 0 and after adoption exits 1.

Exit codes 5 and 6 are unused by any suite's `--self-test` today. Measured 2026-12-03: the only `exit(5)` or
`return 5` under `scripts/` is inside a fixture string in `check-explain-wave1.py`.

`suite_stop` reads `PLAN_CODE_STOP_AT` and `PLAN_CODE_STOP_PROBE` once and pops both from `os.environ`.
`check-plan-code.child_env` pops both too, so a suite that runs NESTED harnesses never passes either on.

### D3. Attribution stays the harness's

- The stop waits for ALL named cases. MEASURED 2026-12-03 over `scripts/mutations/*.json`: 403 of 7,168 entries
  name two or more.
- A case that fails EARLIER than the named ones is one more name in `fails`. `run_mutations` still requires each
  `expect` entry to match exactly one red case, by equality. An early unrelated failure never triggers the stop
  and never satisfies attribution.
- The harness accepts a stopped kill only when rc is 5, every name matches exactly one `[FAIL]` line, and
  `summary_total` finds a summary line. That is the rule `rerun_kill` already applies to a re-run.
- The differences from a full run are the three rows under *Round 1's central finding*. Nothing else is claimed.

### D4. Fail-loud rules (each one is a row in Task 2's table)

| # | What the harness observes | Verdict |
|---|---|---|
| F1 | opted-in target, its STOP probe (D5) is not rc 6 with a parseable summary | every mutation of that target NOT CHECKED, red: "opted in, but the stop does not work" |
| F1b | opted-in target, its RED probe (D5) is not rc 1 with the probe's name as the ONLY red case and a parseable summary | every mutation of that target NOT CHECKED, red: "a recorded failure does not reach the exit" |
| F2 | mutant run with the variable set, rc 1, every want attributed | NOT CHECKED, red: "opted in, named cases red, but the suite did not stop" |
| F3 | the stop fired but `Stopped` never reached `run` (swallowed) | `run` returns 2 (CANNOT RUN), so the mutant is NOT CHECKED |
| F4 | rc 5 or rc 6 when the matching variable was NOT set (control, re-control, survivor re-run, seeded run, a target that did not opt in), or rc 6 on a mutant run | CANNOT RUN, red |
| F5 | rc 5, but some want is not matched exactly once, or there is no parseable summary line | NOT CHECKED, red |
| F6 | rc 0 | survivor, exactly as today: `rerun_fresh` in FULL mode decides FLAKY or SURVIVED |
| F7 | rc 2 or rc 4 | unchanged (NOT CHECKED) |

None of them is ever a pass. F2 and F4 are what stop an opt-in from degrading silently into "slow but green".

### D5. Two probes, once per target, each with its own signal

Both run on the CLEAN suite, before the target's mutants, in every shard that holds the target.

- **The stop probe, `PLAN_CODE_STOP_PROBE=first`.** The module stops at the FIRST record, whether it passed or
  failed, prints the summary and returns **6** (`suite_stop.PROBE_RC`), whatever the counts are. The harness reads
  rc 6 and the summary; it does not read a count. It proves `Stopped` travels from the reporter to `run`. It
  costs about one case plus start-up.
- **The red probe, `PLAN_CODE_STOP_PROBE=red`.** The module records one synthetic failed case,
  `suite_stop red probe`, before the body, then runs the body FULL. Expected: rc 1, that name the only red case,
  a summary. It proves that a recorded failure reaches the process's exit with EVERY later case run, through the
  guard's own wrapper. This is the check that refuses a guard whose exit could be turned green after a failure.
  It costs one full suite run.
- What the probes do not prove: that every reporter site of the guard goes through `st.record` (Tasks 3–8 check
  that by the summary total), and anything about a MUTANT's wiring. A mutant that breaks the wiring is caught per
  mutant: the stopped run goes through the same mutated wrapper, so it does not come out as a valid rc 5 (F2, F5,
  F6).

### D6. Where early stop does NOT apply

- Seeded runs (`--seeds`, the nightly) stay FULL. They are the backstop for the three differences.
- An empty or absent `expect` gets no variable.
- A survivor re-run never gets the variable.

---

## What it does NOT save — the bound

- **Staging, control and re-control.** They run FULL, every time, for every opted-in target.
- **The probes are a new cost.** ESTIMATE: one more full suite run per opted-in target per shard that holds it.
  The six suites' prices sum to 162 s. Explainer-serve's entries are spread over about ten shards (INFERRED from
  the ten single-file 17-entry shards of PR run 47040713975, not read from the partition), so its red probe alone
  is about 850 s per sweep. *Open decisions* O7.
- **Survivors.** rc 0 runs to the end, then `rerun_fresh` runs it again, FULL.
- **The nightly seeded sweep.** About 104–120k s, unchanged (D6).
- **The 41% of the sweep in the 104 targets that do not opt in.**
- **Interpreter start-up, import and the summary of every stopped mutant.** The all-entries column leaves that
  fixed cost out.
- **Mutants whose named case is near the end.** Explainer-serve's sampled kills sit at .71–.76 of the run, and
  that is why its two columns disagree (40% vs 64%).
- **Local `--only explainer-serve`.** It still exceeds the 10-minute local budget (186 × 85 s × ~.36 ≈ 5,700 s
  at CI speed, and local runs are 2.4–5.7× slower). Its proof stays a DRAFT pull request's CI run.
- **The PR critical path is not shortened in proportion.** Shards are packed by `sweep-costs.json`'s FULL
  prices, so a shard of opted-in targets finishes early and leaves its runner idle. The prices will NOT learn
  this on their own: their sources are nightly job timings, and the nightly stays FULL. Only O3 changes them.
- **Coverage.** A stopped kill is a weaker statement than a full-run kill in exactly the three rows under
  *Round 1's central finding*.

---

## Sweep-cost and sweep-growth effects

- **`scripts/sweep-costs.json` keeps FULL prices for the six guards** (*Open decisions* O3).
- **The new target needs its own row.** `_item_cost` prices a target with no row at the table's defaults (11.5 s
  a mutation, 23.3 s fixed), and a missing row was the PR #664 CI red (the table's `sources` note). Task 1 adds a
  hand-timed row for `scripts/suite_stop.py`, with its `sources` line.
- **`scripts/mutations/expected_mutations.py` pins every target's mutation count exactly** (`pin_drift`). Every
  task that adds entries edits the pin in the same pull request: Task 1 adds `scripts/suite_stop.py`, Task 2
  raises check-plan-code's, Tasks 3–8 each raise their guard's.
- **`scripts/check-sweep-growth.py` (backlog #755).** Each of those tasks appends its priced seconds to
  `scripts/sweep-growth.jsonl` in its own pull request. A price cut never buys allowance, so nothing here earns
  credit.
- **Selection.** Task 2 edits `check-plan-code.py`, so its PR runs the sampled harness selection. Tasks 3–8 each
  edit their own guard, so each selects that guard's manifest. Whether a change to `suite_stop.py` selects its
  importers' manifests is NOT VERIFIED, and no task depends on it.

---

## Global Constraints

- **A case's assertions do not change.** A guard adopts by reporting through `st.record` and handing its summary
  text to `run`. The one exception is a case that reads the runner's OWN source (`inspect.getsource` of
  `_self_test*`): each such case is listed in its task with its new anchor. Known today: explainer-serve's "the
  failure line is `[FAIL] ` at BOTH report sites", which counts `print` calls that adoption removes.
- **Every script edit is a two-file edit** with `scripts/mutations/<stem>.json`, plus the pin. After any edit,
  run the all-manifest anchor resolve.
- **A self-test failure line keeps the shape `[FAIL] <case name>: …`**, and the summary line stays last.
- **rc 2 is CANNOT RUN, rc 4 is NOT RUN, rc 5 is STOPPED, rc 6 is the stop PROBE.** A suite run without the
  matching variable never exits 5 or 6 (F4).
- **Every mutation a task adds is run and seen red via the case it names before the task is accepted.** A
  mutation that cannot be made to die is replaced or dropped, never kept. The mutations named in this plan have
  NOT been run.
- **Cite code by symbol, never by line number.** Never read `.claude/plans/`.

### The standard per-task footer

`docs/process-checklists.md` → *Per-Task Checklist*, applied to each task:
1. `TaskCreate` its items.
2. Behaviours-table Codex review where the checklist's conditions hold. Tasks 1 and 2 qualify (more than 8
   behaviours and multiple error paths).
3. Red first.
4. Both review halves per the round topology.
5. The declared case count and the pin in `expected_mutations.py` are updated.
6. `python3 scripts/check-plan-code.py --mutate . --only <script>` for each script edited. For explainer-serve,
   use the DRAFT PR's CI sweep instead (the local budget).
7. The growth line. The PR-only gates (`check-fixture-variation`, `check-shipping-sets --map`,
   `check-reference-namespace`) run locally before the push.

---

## File map

| File | Task | Change |
|---|---|---|
| `scripts/suite_stop.py` (new) | 1 | `Stopped`, `STOPPED_RC = 5`, `PROBE_RC = 6`, `State.record`, `run(body, summary, tail)`, both probes, `--self-test` |
| `scripts/mutations/suite_stop.json` (new) | 1 | the module's mutations |
| `scripts/sweep-costs.json` | 1 | a hand-timed row for `scripts/suite_stop.py` and its `sources` line |
| `scripts/mutations/expected_mutations.py` | 1–8 | the pin for each target whose manifest grows; a new pin in Task 1 |
| `scripts/check-plan-code.py` | 2 | `opts_in(src)`; variable set per mutant; F1–F7; both probes; `child_env` pops both; evidence `early_stop` |
| `scripts/mutations/check-plan-code.json` | 2, 5 | the harness rows' mutations; later the adoption wiring |
| `scripts/<guard>.py` + its manifest | 3–8 | `MUTATION_EARLY_STOP = True`, the reporter through `st.record`, `run` |
| `scripts/sweep-growth.jsonl` | 1–8 | one growth line per task that adds entries |
| `docs/backlog.md`, roadmap | 9 | #481 ticked with the realised saving |

---

## Task 1: `scripts/suite_stop.py` — the module and its own suite

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | no variable: nothing stops | `run` with 5 cases, 2 red, no env | all 5 recorded, rc 1, summary last |
| 2 | stops after the named case | env `["c2"]`, c2 red | c3–c5 not run, summary printed, rc 5 |
| 3 | waits for ALL named | env `["c2","c4"]`, both red | stops after c4, never after c2 |
| 4 | an earlier unnamed red does not stop | env `["c4"]`, c1 red, c4 red | c2, c3 ran; stops after c4 |
| 5 | a named case that PASSES never stops | env `["c2"]`, c2 green | full run, rc 0 |
| 6 | sticky | a body that catches `Stopped` with `except BaseException` and records again | the next record raises again, and counts nothing |
| 7 | swallowed stop, with later work | the body swallows every `Stopped`, writes a file, records nothing more, returns | rc 2, "stop swallowed" (F3) |
| 8 | the module prints the failure line | `record("a", False, "got 1 want 2")` | stdout `  [FAIL] a: got 1 want 2`; `parse_fail_names` gives `["a"]` |
| 9 | a tail can only add red | (i) green run, tail true; (ii) failed run, tail false; (iii) failed run, a tail that would return false ONLY because a later case wrote a file | (i) rc 1; (ii) rc 1; (iii) full rc 1 and stopped rc 5 — the Codex 1 counterexample |
| 10 | duplicate name | `record("a", False)` twice | one `[FAIL] a` line and one `[FAIL] duplicate case name: a`; `parse_fail_names(...).count("a") == 1` |
| 11 | both variables are popped | after the module reads them | neither is in `os.environ`; a child does not inherit either |
| 12 | malformed variable | `PLAN_CODE_STOP_AT=notjson`, `[]`, `[1]`; `PLAN_CODE_STOP_PROBE=maybe` | rc 2 CANNOT RUN, never a silent full run |
| 13 | the stop probe | `PLAN_CODE_STOP_PROBE=first`, first case (i) green, (ii) red | both: stops after the first record, summary printed, rc 6 |
| 14 | the red probe | `PLAN_CODE_STOP_PROBE=red`, a green 3-case body | all 3 run, `[FAIL] suite_stop red probe` once, rc 1 |
| 15 | not on the main thread | `record` from a worker thread, with and without the variable | a failed case `record off the main thread`, no stop raised in that thread |
| 16 | a stopped run prints a parseable summary LAST | env `["c2"]`, c2 red | `summary_total(out)` equals the cases that ran |
| 17 | a later case ends the body | c2 named and red, c4 raises `SystemExit(0)` | full: rc 1 with `suite body ended early: SystemExit`; stopped: rc 5. Both read as a kill |
| 18 | ⚠ the documented difference: a later case ends the PROCESS | c2 named and red, c4 calls `os._exit(0)`, each mode run in a subprocess | full rc 0, stopped rc 5 — asserted so the difference cannot drift silently |
| 19 | the body returns a value | a body that returns 1 | a failed case `suite body returned a value`, rc 1 |
| 20 | an unprintable name | a name with a trailing space, a newline, `": got "` | each a failed case `unprintable case name`, in both modes |

- [ ] Write the 20 cases red.
- [ ] Implement until they are green.
- [ ] Manifest. Each row below is one concrete edit and the case that must go red:

  | Edit | Case |
  |---|---|
  | remove a name from `left` on a PASSED record too | 5 |
  | stop when `left` is smaller than the wants, not when it is empty | 3 |
  | drop the re-raise at the top of `record` once the stop has fired | 6 |
  | return 1 where the stopped run returns `STOPPED_RC` | 2 |
  | drop the fired-but-not-reached check in `run` | 7 |
  | skip the summary print on a stopped run | 16 |
  | let a tail's false result set the rc on a failed run | 9 |
  | print the duplicate under its own name | 10 |
  | leave `PLAN_CODE_STOP_PROBE` in the environment | 11 |
  | return `STOPPED_RC` from the stop probe | 13 |
  | drop the red probe's synthetic record | 14 |
  | catch only `Exception` around the body | 17 |
- [ ] Price row and pin: time the new suite and its mutations by hand, add the `sweep-costs.json` row and the
  `expected_mutations.py` pin. Confirm `sweep_plan(root, muts, None, 38)` still returns a table, not a refusal.
- [ ] Growth line. Footer.

## Task 2: the harness reads the opt-in and the rc (`check-plan-code.py`)

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | `opts_in` reads the constant by AST | src with `MUTATION_EARLY_STOP = True` / absent / `= 1` / inside a function | True / False / load problem / False |
| 2 | a mutant of an opted-in target gets the variable | fixture target opted in | child env has `PLAN_CODE_STOP_AT` = the entry's wants as JSON |
| 3 | controls and re-controls never get it | same | control env lacks it |
| 4 | survivor re-run and seeded runs never get it | rc 0 mutant; `--seeds` | `rerun_fresh` / seeded env lacks it |
| 5 | rc 5, every want attributed, summary present | stopped fixture | KILLED, attributed, evidence `early_stop: true` |
| 6 | F2 | opted-in fixture that ignores the variable | NOT CHECKED, red, message names the target |
| 7 | F4 | non-opted fixture exiting 5; a control exiting 6; a mutant exiting 6 | CANNOT RUN, red, each |
| 8 | F5 | rc 5 with (i) a want unmatched, (ii) the named `[FAIL]` but NO summary, (iii) a malformed summary, (iv) a crash after the named line that exits 5 | NOT CHECKED, red, each |
| 9 | F1, the stop probe, through a real clean subprocess | opted-in fixtures: wired; no `st.record` call; a reporter that swallows `Stopped`; a suite that prints nothing | pass; then every mutation NOT CHECKED before any mutant runs, each |
| 10 | F1b, the red probe | opted-in fixture whose wrapper returns 0 whatever `run` returns; one whose later case flips the exit | every mutation of it NOT CHECKED |
| 11 | `child_env` pops both variables | both in the harness's own env | absent from every child |
| 12 | ⛔ the #481 FAILS-IF | a suite whose tail reads a staged `.md` that a LATER case writes (#405 round 5, Codex 1) | early and full verdicts EQUAL, both modes run in the case |
| 13 | an earlier unrelated red | fixture: c1 red (unnamed), c3 named red | KILLED via c3 only; c1 in `fails`, not counted as the kill |
| 14 | empty or absent `expect` | entry with no expect | no variable set |
| 15 | a mutant-dependent later duplicate, through the module | the mutant makes a later case record the named name | early and full verdicts EQUAL (KILLED) |
| 16 | ⚠ the documented difference: a later raw print | the mutant makes a later case `print("  [FAIL] <named>")` itself | full: not attributed; early: KILLED — asserted |
| 17 | a mutant that breaks the wiring late | the mutant makes the wrapper return 0 after `run`; another makes it exit 5 with no summary | survivor path (F6); NOT CHECKED (F5) |

- [ ] Write the cases red. Case 12 is the one #481 says the design fails without.
- [ ] Implement them, with these manifest rows:

  | Edit | Case |
  |---|---|
  | set the variable for controls too | 3 |
  | accept rc 5 without the attribution test | 8 (i) |
  | accept rc 5 without the summary test | 8 (ii) |
  | drop either pop in `child_env` | 11 |
  | read `opts_in` from the mutated source | 1, extended: a mutation removing the constant leaves the mode unchanged |
  | accept rc 5 from the stop probe | 9 |
  | skip the red probe | 10 |
- [ ] Growth line, pin. Footer.

## Tasks 3–8: adopt, one guard per pull request, in this order

The order is by ESTIMATED seconds saved: 3 explainer-serve (6.4–10.1k s), 4 check-merge-ready (3.5k),
5 check-plan-code (3.5k), 6 check-shipping-sets (3.1k), 7 check-usage-pace (2.1–2.3k),
8 check-main-drivable (1.9–2.1k). Each task does the same steps:

- [ ] **Move the reporter.** The suite's `case`/`check` becomes a module-level function that takes `st` and
  calls `st.record(name, passed, detail)`. Its own `print` of the failure line and its own counters go. For
  explainer-serve this is both report sites in its `for name, fn in cases` loop.
- [ ] **Hand over the exit.** `--self-test` returns `suite_stop.run(body, summary)`. check-plan-code passes its
  declared-count drift as the `tail`.
- [ ] **The summary total equals the count declared before adoption.** A reporter site left on the old counters
  lowers it, and the control goes red on the declared count.
- [ ] **List the runner-source cases.** Grep the guard for `getsource` reads of `_self_test*`; list each with its
  new anchor in the PR body (Global Constraints).
- [ ] **Audit escapes, and record the list in the PR body:**
  - every `except BaseException` between a case and `run` (each must re-raise `suite_stop.Stopped`);
  - every thread that could call the reporter (none may; check-usage-pace and explainer-serve start threads);
  - every `os._exit` and signal the suite PROCESS can reach, and every raw `[FAIL]` print left in it. These are
    the two differences nothing catches.
- [ ] **Add one guard-local case and its mutations.** The case calls the guard's reporter on a scratch
  `suite_stop.State` with a failing and a passing comparison and asserts one failed record and the printed
  `[FAIL]` line. Mutations: the reporter passes `True` for `passed`; the reporter drops the detail. Both name
  that case. Removing the constant, and returning 0 after `run`, are NOT manifest rows: no guard-local case can
  see them. Task 2's case 1 and the red probe on the clean tree guard them.
- [ ] **Run both probes locally,** then `--mutate . --only <guard>` (or the DRAFT PR's CI for explainer-serve).
  Write the guard's mutant seconds from this PR's sweep and from its last full run into the PR body.
- [ ] **Task 8 only.** check-main-drivable's hard-coded memo-lifetime stop (PR #486, backlog #427) STAYS. It is a
  stop for every run, not a mutation stop. Under the module it records its failure through `st.record` and
  returns from the body, so the module prints the summary and returns 1.
- [ ] Footer.

## Task 9: the record

- [ ] After all six are merged, collect each adoption PR's sweep (it selected that guard) and the last full
  nightly. From them, write the realised per-target mutant seconds into backlog #481's row. These are MEASURED;
  this plan's figures are estimates.
- [ ] Tick #481 and the roadmap row in the same PR.
- [ ] Decide O3 and O7 from the measured seconds.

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

- **O1 — the rc values.** The plan picks 5 (stopped) and 6 (stop probe), both unused. Alternative: reuse 1 and
  signal through a file. Rejected, because a file is a second channel and #405 died on a second channel.
- **O2 — how a guard opts in.** The plan picks an AST-read constant in the guard. Alternative: a registry data
  file. Rejected for now: a registry is a second place to keep in sync with the guard's wiring.
- **O3 — prices.** The plan keeps FULL prices. Alternative: an `early` per-mutation column in `sweep-costs.json`
  (schema bump), used for PR partitions only, while the nightly keeps full. Decide from Task 9's measurement.
- **O4 — the nightly stays FULL.** It is the only backstop for the three differences. Not proposed to change.
- **O5 — who prints.** Round 1 moved the `[FAIL]` line and the summary INTO the module. Recording and printing
  are then one act, which closes the duplicate-name and name-mismatch findings. The cost is that each adopting
  guard's reporter is rewritten.
- **O6 — the sixth guard.** By the price table it is check-main-drivable; by CI seconds it was session-state
  (73% inferred saving, 2,066 s). The plan follows the price table. session-state is the natural seventh.
- **O7 — where the red probe runs.** The plan runs it in every shard that holds the target, like the control.
  Alternative: only in the shard that holds the target's first entry. That is cheaper (about 85 s for
  explainer-serve, not about 850 s) and still reds the run, but it ties the probe to the partition.
- **O8 — whether to build it at all. DECIDED 2026-12-03 by the coordinator (owner AFK; reversible, nothing built): build.** The difference needs a mutant whose effect is a later case ending the process with rc 0 without raising, and the nightly FULL sweep reports its true verdict within about 38 h. The alternative lever is filed separately (backlog #807) and does not compete with this plan. The plan said yes, with the three differences stated and the nightly as
  their backstop. The case against: one of them (a later case that ends the process with rc 0) records KILLED
  for a mutant CI would not catch, and it cannot be closed. If that is not acceptable, close #481's lever and take
  the two that change no verdict: narrow the "`docs/backlog.md` is a shared module" selection rule, which made
  10 of 12 recent PR runs a full sweep (measured, `landing-measure-481.md`), and re-cut the shards.

## Post-Plan Gate

Dual adversarial review per `docs/process-checklists.md` → *Post-Plan Gate Checklist*. Both halves ran in
round 1; rounds 2 and 3 alternate. Rounds are saved under
`docs/reviews/{codex,claude,coordinator}/plan-481-r<N>-*.md`. At convergence: notify and proceed; from round 4
findings are FILED unless a BLOCKER.

Reviewers are asked to REFUTE:
- (a) that a full run of an adopted suite and a stopped run differ ONLY in the three rows listed. Find a fourth;
- (b) that a tail which can only add red, and is not run on a stopped run, removes the Codex 1 counterexample;
- (c) that the red probe refuses a guard whose exit can be turned green after a recorded failure;
- (d) that F2 cannot fire on a correctly wired guard;
- (e) each open decision, O8 first.
