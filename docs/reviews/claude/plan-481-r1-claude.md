Reviewed head: b6c54c507e5eb69d23494533fb0f2d506a955832

# Plan review r1 (Claude half) — backlog #481, mutation early stop

Subject: `docs/superpowers/plans/2026-12-03-mutation-early-stop.md` at b6c54c50. Adversarial mandate: refute.
Code read: `scripts/check-plan-code.py` (`child_env`, `mutation_env`, `run_suite_parts`, `run_mutations`,
`parse_fail_names`, `_drift_rc`, `_item_cost`, `select_manifests`), `scripts/fixture_git.py` (`suite_rc`,
`report_not_run`), the six guards' reporters, `scripts/sweep-costs.json`, `scripts/mutations/expected_mutations.py`,
backlog #481. The plan contains no fenced code, so there was nothing to extract and run.

## Findings

### H1 (High) — D3's "can never turn SURVIVED into KILLED" is false: a LATER case can end the process with rc 0

- **Where:** plan D3 ("It can never turn **SURVIVED** into **KILLED**"), D2 step 4 (`run` catches only `Stopped`).
- **Evidence:** `run_mutations` sets `caught = rc == 1`. A case after the named one that raises `SystemExit(0)`
  (a guard's `main()` called in-process whose mutated path is `sys.exit(0)`), calls `os._exit(0)`, or kills its
  own process, ends a FULL run with rc 0 although the named case already printed `[FAIL]`. `run` does not catch
  `SystemExit`, so the tail never runs either. Today that is a survivor: re-run, then SURVIVED or FLAKY, red. Under
  early stop the later case never runs: rc 5, attributed, KILLED. That is also the WRONG verdict, because the CI
  `--self-test` of that mutant exits 0, so CI would not catch the mutation. D3's proof step 1 ("a full run's rc is ≥ 1
  too") holds only while the process reaches the tail.
- **Bound on harm:** the nightly seeded sweep is FULL (D6), so it would show SURVIVED on a mutant a PR recorded as
  KILLED, up to ~38 h later. It is not silent, but D3 states a property that does not hold, and reviewer question (a)
  asks for exactly this.
- **Fix:** restate D3. Early KILLED means "the named case printed `[FAIL]`, and every case before it ran as in a full
  run". It differs from a full run when a later case HANGS (rc 2), leaves cases NOT RUN (rc 4), or ENDS THE PROCESS
  (`SystemExit`, `os._exit`, a signal: rc 0 → SURVIVED). Add that third class to *What it does NOT save* / the bound.
  Also add a Task 1 case: a body whose case after the named one raises `SystemExit(0)`. FULL gives rc 0 and early
  gives rc 5, asserted as the documented difference so it cannot drift silently. Alternatively, make Tasks 3–8's
  escape audit list every in-process `SystemExit`/`os._exit` path a case can reach.

### M1 (Medium) — "combined with the tail" is undefined, and the precedence the behaviours imply contradicts `suite_rc`

- **Where:** D2 step 5; Task 1 behaviours 8 and 9.
- **Evidence:** `fixture_git.suite_rc` returns 1 BEFORE 4 (`passed < ran` is checked first). Behaviour 8 makes the
  tail's 4 WIN over the module's 1 after a stop, so it uses the opposite precedence. #481's FAILS-IF suite has a tail
  that reads a staged `.md` and returns 0 whatever the counts. If "combined" means the module's count can raise the
  rc (e.g. `max`), early gives 5 where the suite's own pre-adoption full run gives 0. That is the #405 r5 defect. It
  is safe only if the SAME combination also runs in full mode, which changes that suite's full-mode verdict at
  adoption. Behaviour 9 tests a tail that returns 1, not the r5 tail that returns 0. Task 2 case 11 covers it at the
  harness, but Task 1 would build the module without the rule pinned.
- **Fix:** write the combination as one rule, e.g. "rc = tail's rc if the tail returns 2, 4 or 0, else the module's
  suite_rc". Say explicitly that it is applied identically in both modes, and that adoption can therefore change a
  guard's FULL-mode rc. Add a Task 1 behaviour whose tail returns 0 after a red named case, with full rc == early rc
  (both 0, never 5).

### M2 (Medium) — the probe's pass condition contradicts D2 step 5, and "exactly one case recorded" needs a text read

- **Where:** D5, F1, D2 step 5, Task 1 behaviour 13.
- **Evidence:** in a CLEAN probe the first case PASSES. By D2 step 5, `run` returns 5 only "if the stop fired and the
  combined rc is 1". For most suites a tail over one passed case gives `suite_rc(1,1,0) = 0`, so the probe returns 0
  and F1 fires on a correctly wired guard. check-plan-code's tail is `_drift_rc`, which returns 1 on the
  declared-count drift, so it would return 5. The same probe therefore behaves differently per guard. F1 also says
  "exactly one case recorded", but D2 says the harness "reads a new exit code, never a line of text". The count can
  reach the harness only through text (the `ran/total` summary) or some other channel.
- **Fix:** give the probe its own rule. In probe mode `run` returns `STOPPED_RC` iff the stop fired on the FIRST
  record, regardless of pass/fail and of the tail. Drop "exactly one recorded" from F1, or encode it in a second exit
  code (e.g. 6 = probe stopped late) rather than a text parse.

### M3 (Medium) — the probe proves ONE reporter; the guard's manifest names can still miss `st.record`, found only as per-mutant F2 reds

- **Where:** D5, F2, Tasks 3–8 (reviewer question (b)/(c)).
- **Evidence:** explainer-serve reports from two sites (`_self_test_body`'s `for name, fn in cases` loop: the falsy
  arm and the `except Exception` arm). The probe's first case passes, so it exercises only the PASS path of one arm.
  Separately, the harness attributes by `parse_fail_names` (strip, then cut at the LAST `": got "`), while the stop
  matches the RAW name given to `st.record`. A name with leading or trailing whitespace, or one whose printed line
  differs from the recorded name, never stops (F2: NOT CHECKED) after a full-length run. Each of those is 85 s for
  explainer-serve.
- **Fix:** add a Task 3–8 step and a Task 2 helper. Run the clean suite once FULL (the control already does), have
  `suite_stop` count `st.record` calls, and make the tail fail when `recorded != len(cases)`. Since `st.record`
  "replaces the suite's own counters", a bypassing site then shows up as a declared-count drift in the CONTROL. Also
  assert statically that every `expect` in the guard's manifest is a name the control recorded, since all are case
  names of the clean suite.

### M4 (Medium) — adoption must edit at least one existing case, against the Global Constraint "never edit a guard's case logic"

- **Where:** Global Constraints bullet 1; Task 3.
- **Evidence:** explainer-serve's case "the failure line is `[FAIL] ` at BOTH report sites — the shape check-plan-code
  parses" reads `inspect.getsource(_self_test_body).split("\n        for name, fn in cases:", 1)[1]` and asserts
  `count('print(f"  [FAIL] ') == 2`. "Split the body" moves that loop or reindents it, so the `split(...)[1]` raises
  IndexError, or the count changes, and that case goes red in every run. Other guards may have similar
  source-introspecting cases on their own runner.
- **Fix:** amend the constraint to "a case's assertions do not change, except cases that introspect the runner's own
  source, each listed in the task with its new anchor". In Tasks 3–8, grep each guard for `getsource` /
  `_runner_src`-style reads of `_self_test*`.

### M5 (Medium) — the plan omits two artefacts CI requires: the pin bumps and a price row for the new target

- **Where:** File map; Task 1; Tasks 2–8.
- **Evidence:** `scripts/mutations/expected_mutations.py` pins EVERY target's mutation count EXACTLY (`pin_drift`
  refuses a mismatch in every shard), and `check-merge-ready` HOLDS a pin that falls. Every task that adds mutations
  (all of 1–8), and the new target `suite_stop`, needs a pin edit. None is in the file map. `sweep-costs.json`
  `sources` records that a new target's MISSING ROW "was the PR #664 CI red" (`_item_cost` falls back to defaults).
  Task 1 adds the new target `suite_stop` with no hand-timed row.
- **Fix:** add `scripts/mutations/expected_mutations.py` (Tasks 1–8) and a hand-timed `scripts/sweep-costs.json` row
  for `suite_stop.py` (Task 1) to the file map and the task steps.

### L1 (Low) — `PLAN_CODE_STOP_PROBE` is not popped by `child_env`

- **Where:** D2 last paragraph; Task 2 behaviour 10.
- **Evidence:** only `PLAN_CODE_STOP_AT` is popped. When check-plan-code's own suite is probed (Task 5), a nested
  harness or a borrowed `child_env` child inherits the probe variable. An opted-in nested suite then stops after one
  case.
- **Fix:** `child_env` pops both, and `suite_stop` pops both. Extend behaviour 10 and Task 1 behaviour 11 to the
  probe variable.

### L2 (Low) — an unattributed (duplicate `[FAIL]` line) full run can become KILLED, which D3 does not list

- **Where:** D3 "Duplicate case names".
- **Evidence:** the duplicate refusal covers names that pass through `st.record`. A `[FAIL] X` line printed by any
  other path after the stop (a nested child's echoed output, a tail check) makes a full run match `X` twice:
  unattributed and red. A stopped run never prints it, so it is KILLED. The one-way difference is therefore broader
  than "NOT CHECKED → KILLED".
- **Fix:** list "unattributed → KILLED" in D3's bound, or rely on M3's static check (every printed `[FAIL]` name is a
  recorded name).

### L3 (Low) — stale scale figure, and a price that learns nothing

- "214 of 3,313 entries name two or more" (D3) is the 11-03 figure. Today over `scripts/mutations/*.json` it is
  **403 of 7,168** (run below). The rule is unchanged; re-measure the figure before citing it.
- *What it does NOT save* says shards idle "until prices learn". But `sweep-costs.json`'s sources are nightly job
  timings, and the nightly stays FULL (D6), so the prices never learn on their own. Only O3's manual decision changes
  them. Say so.
- Explainer-serve's 85 s price is itself "an estimate by ratio, not a CI timing" (sweep-costs `sources`), and it
  carries 26.7% of the sweep and the largest saving. Label it so in the table.

### L4 (Low) — Task 1 behaviours 14 and 15 are unclear or have side effects

- Behaviour 14 says "a TypeError at `run`, so the rc is the tail's". A raised TypeError ends the process with a
  traceback (rc 1), not the tail's rc. State which one is meant.
- Behaviour 15 (record off the main thread → RuntimeError) applies in FULL mode too. check-usage-pace starts worker
  threads. Make Tasks 3–8's escape audit say explicitly whether any thread reaches the reporter.

## Checks against the brief's six questions

1. **Attribution.** An early unrelated red, exit 5 without the named case (F5), and a two-match name are all handled
   or loud. H1 (a later process exit) and L2 (a duplicate printed line) are the two paths to a wrong KILLED.
2. **Fail-loud.** F2, F4 and F5 are loud. The probe as written is wrong in the OTHER direction: it false-fails a good
   guard (M2).
3. **Parsed output.** `ev_muts[...]["fails"]` is truncated under a stop, but no script reads `["fails"]` (grep below).
   The flaky re-run and the control are FULL. The `_drift_rc` drift line in a stopped check-plan-code run is not a
   `[FAIL]` line, so it is harmless. No break found.
4. **Savings.** Recomputed from the plan's table: 19,786 s (33.1%) and 24,298 s (40.6%), matching the plan's
   19,806 / 24,320 to rounding. The "does NOT save" bound is honest except for L3's price note.
5. **Test-first.** Tasks 1–2 enumerate behaviours with red-first steps. Gaps: M1 (the tail-0 behaviour), H1 (the
   process-exit behaviour), M2 (the probe rc).
6. **Sweep-growth, nightly, shards.** The nightly stays FULL (seeded path, `if seeds:`). PR partitions use the
   unchanged FULL prices. M5 is the CI break: pins and the new target's price row.

## Commands run

| command | rc | result |
|---|---|---|
| `git log --oneline -2` | 0 | HEAD b6c54c50 = the subject commit |
| `grep -c '```' <plan>` | 0 | 0 fences: no plan code to extract |
| arithmetic over the plan's table (python3 -c) | 0 | 19,786 s / 24,298 s; 33.1% / 40.6% |
| sweep-costs rows for the six targets (python3 -c) | 0 | prices match the table (85.0, 15.3, 23.0, 16.3, 11.1, 10.9) |
| manifest entry counts for the six targets | 0 | 186 / 373 / 212 / 229 / 223 / 208, matching the table |
| expect cardinality over `scripts/mutations/*.json` | 0 | 7,168 entries, 403 with two or more names, 0 with no expect |
| `grep -rn 'exit(5)\|return 5' scripts/*.py` | 0 | only inside check-explain-wave1 fixture strings |
| `grep -ln '["fails"]' scripts/*.py` | 1 | no reader of the evidence `fails` list |
| `python3 scripts/record-review-verdict.py --help` | 0 | usage read |

## NOT RUN

- No suite was run, mutated or timed. The sampled and all-entries fractions were not re-measured.
- H1 is shown from the code paths (`caught = rc == 1`; `run` catches only `Stopped`). No toy suite was run to
  demonstrate it.
- M3's whitespace or format mismatch between recorded and parsed names was not measured over the six guards'
  manifests.
- M4: only explainer-serve was checked for source-introspecting runner cases; the other five were not.
- The import-closure selection of the six guards by a `suite_stop.py` change (`select_manifests` `modules`) was not
  exercised.

VERDICT: NOT CONVERGED
