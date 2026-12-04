<!-- codex-review: model=gpt-6.1-terra -->

1. **BLOCKER — D2/D5, lines 167–182 and 224–232: a mutant-dependent wrapper can turn a full failure green.**  
   **Evidence:** The red probe runs only the clean source. Consider an adopted `check-main-drivable` mutant that makes the real case “the live reconcile finished within 45 s” fail and sets a module global when that case runs; mutate its wrapper to return 0 after `suite_stop.run` only when that global is set and the returned rc is 1. In a full mutant run, the case records its failure, `run` returns 1, and the wrapper returns 0: the harness takes the survivor path. In a stopped run, `run` returns 5 and the wrapper preserves it: the harness reports KILLED. Both clean probes pass because the clean case does not set the global. This is neither an uncatchable exit nor a raw print nor the stated duplicate difference. The counterexample is constructed from a real case; the proposed module does not yet exist, so it was not executed.  
   **fix_induced:** yes.  
   **Fix:** Do not claim equivalence based on a clean probe. Either establish a verifiable invariant that the actual mutant cannot alter the post-`run` exit path, or run the mutant fully before accepting its kill. Add this conditional-wrapper mutant as an early-versus-full integration case.

2. **High — D4–D5, lines 197–210 and 224–232: rc 5 plus a summary does not prove the module stopped.**  
   **Evidence:** A mutant can bypass `st.record`, print the expected failure and a syntactically valid summary, and exit 5, or crash with `SystemExit(5)` after those lines. F5 accepts the rc, attribution and summary. The clean stop and red probes still pass. Task 2 case 8(iv) tests a crash that exits 5, but its stated observations cannot distinguish a crash *after a valid summary* from the intended stopped run. F4 does reject 5 and 6 when their matching variable is absent; the gap is a mutant run where the stop variable is present.  
   **fix_induced:** no; round one identified the underlying per-mutant wiring gap, and the fold’s summary check does not close it.  
   **Fix:** Add the valid-summary crash and late bypass fixtures. Require independently verifiable evidence tied to the actual stop and completed module exit, or fail closed when that cannot be established.

3. **High — D2 and Tasks 3–8, lines 175–182 and 365–371: adoption omits `check-main-drivable`’s exit checks.**  
   **Evidence:** Its existing `_self_test` checks for a declared case count, returns 2 when that declaration is missing, and returns 1 on count drift. The adoption instructions specify handing a declared-count tail to `check-plan-code` only. Replacing `check-main-drivable`’s exit with the stated generic `run(body, summary)` loses both checks, allowing a missing declaration or count drift to pass. A count comparison against a total declared “before adoption” does not specify a runtime check or the missing-declaration behavior.  
   **fix_induced:** yes.  
   **Fix:** Inventory each guard’s current summary and exit checks explicitly. Preserve `check-main-drivable`’s missing-count rc 2 and drift rc 1 in full mode, with guard-local tests and mutations that remove each check. Define how tails express rc 2 as well as rc 1.

4. **Medium — Task 1 manifest, lines 322–337: a named mutation is not killed by its named case as specified.**  
   **Evidence:** Case 9’s failed-run scenarios require rc 1 regardless of whether the tail is called or returns false. The mutation “let a tail’s false result set the rc on a failed run” cannot be shown to change that assertion: false naturally leaves the already-failed rc at 1. The plan also defines a tail as returning *true* to add red, so the mutation’s intended altered result is ambiguous. The general instruction to run mutations red is useful, but does not make this mapping test-first or demonstrate the intended rule.  
   **fix_induced:** yes.  
   **Fix:** Specify an executable mutation, such as consulting a tail that returns a value interpreted as green after a recorded failure, and assert both the exit code and that the tail was not called. Run that mutation against the named case before accepting implementation.

5. **Medium — Tasks 3–8, lines 365–388: reporter-site coverage is asserted, not demonstrated for all six guards.**  
   **Evidence:** The plan identifies explainer-serve’s two sites, but gives the other guards a shared generic instruction and one reporter test. A declared total can detect an omitted call only if the declared-count check actually runs and the old reporter does not compensate the count; the omitted `check-main-drivable` check demonstrates that this prerequisite is not established. The scratch reporter test also does not exercise each real call site or an exception arm.  
   **fix_induced:** yes.  
   **Fix:** Enumerate the reporter sites and existing exit/count checks per guard. For each site, run a mutation bypassing its `st.record` call through the actual suite and assert a red control or NOT CHECKED result.

The **red-probe cost does not erase the stated aggregate saving** on the plan’s estimates: 24,401 seconds gross minus approximately 850 seconds for explainer-serve’s red probes leaves approximately 23,551 seconds before the other guards’ probes and remaining overhead. The figures are estimates, and they do not establish the PR critical-path saving. The probe does reject a clean wrapper that always turns a recorded failure green; it cannot prove the same for mutant-dependent behavior, as finding 1 shows.

| Check | rc | Result |
|---|---:|---|
| Read round-one coordinator and reviews, and current plan | 0 | Reviewed the folded design and decisions |
| Inspect runner, fixture exit and attribution contracts, guard sites, and plan excerpts | 0 | Used for findings above |
| Inspect HEAD and worktree status | 0 | HEAD is `c784d9f5`; `docs/backlog.md` was already modified |

**NOT RUN:** Proposed implementation tests, probe tests, or mutation sweeps: the implementation does not exist. The constructed counterexample was not executed. No GitHub calls were made, no files were edited, and no commit was made.

VERDICT: NOT CONVERGED
