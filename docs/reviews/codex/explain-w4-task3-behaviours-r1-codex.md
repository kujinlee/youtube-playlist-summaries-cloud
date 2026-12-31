<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — BLOCKER — Task 3, `w4-closure` and consumed `WAVE4_SUBSET`.** The task assumes Task 1 has supplied the subset and its constant. In this checkout, neither is present: `components.json` ends its subset list at `explain-wave-3`, and the instrument has no `WAVE4_SUBSET`. With scratch `HOME` and page root, the prescribed closure command exited **2**:

> `CANNOT RUN: 'explain-wave-4' is no subset of docs/marketplace/components.json`

**Change:** Before Task 3 starts, merge Task 1 and verify the subset, constant and W4-1 pin in the actual checkout. Keep `w4-closure` required from Task 3. This finding concerns the supplied tree; it does not establish that Task 1’s implementation is wrong.

**CX-2 — BLOCKER — Task 3, adding `WAVES[4]`.** The existing instrument suite hard-codes the known waves as `1, 2, 3`. Adding wave 4 changes the output before any new target runs, so the suite fails. The affected cases are:

- `wave 2 Task 5 behaviour 3: --run or --acceptance without --wave is rc 2 naming the flag, and runs nothing`
- `wave 2 Task 5 behaviour 4: an unknown wave, or one that is no number, is rc 2 naming the known waves`
- `wave 2 Task 5 r1 Info: --wave takes ASCII digits alone ...`
- `wave 2 Task 5 r2 Codex M: a 5,000-digit --wave is rc 2 ...`
- `wave 2 Task 5: WAVES holds wave 1 ... waves 2 and 3 ...`

The last case is named by mutation `explain-w2-s1 r1 Claude M1: wave_tree of a wave it does not hold is not refused`; the first two are also named by existing mutations. This follows directly from `_known_waves()` sorting `WAVES` and the literal expected strings in the cases. **Change:** Add a Task 3 step to update all five expected results and rebind renamed `expect` fields without changing their mutation intent. Run the suite and the affected mutations’ named cases.

**CX-3 — BLOCKER — Task 3, `w4-backlog-page-unchanged`.** The row says the two pages must be equal, but `gen-backlog-page.py` embeds the current minute and timezone in its build stamp and provenance. Runs across a minute boundary can differ with identical behavior. It also reads git history and the working backlog, so “one fixed input” must include those inputs. **Change:** Specify a shared controlled clock and identical committed and working inputs for both builds, or explicitly normalize only the volatile fields. Add cases for a minute boundary, a genuine content change, failed generation, and two absent or empty pages.

**CX-4 — MAJOR — Task 3, `w4-no-sweep-lines`.** The row can pass the world half if `session-state.py` exits before printing either line. In the scratch world, the real script exited **0** and printed both `SWEEP-RED ISSUES: none open (gh answered).` and `FULL SWEEP: ...`; the current behavior is therefore observable. **Change:** Require exit 0 and a recognizable state-report boundary in both runs, then test that a silent exit, nonzero exit, and missing output are NOT MET.

**CX-5 — MAJOR — Task 3, page and link targets.** Several negative observations can be empty or stale:

- `w4-page-words` accepts an empty page.
- `w4-page-links` can miss relative, fragment-only, and external links: `follow_links` selects only hrefs beginning `/` and strips fragments before fetching. The actual page has fragment-bearing links, and a valid HTTP response alone does not establish that the fragment exists.
- `w4-features-links` can inspect an old features page unless both builds’ exits and fresh outputs are checked.
- `w4-plain-builds` and `w4-print-out` need a comparison that can distinguish a write during a run from one in the same clock tick; a single newest mtime also cannot establish that no pre-existing file was changed and backdated.

The scratch page had four `/goal-tree#goal-...` links whose IDs existed; the trial server returned **404** for `/goals` and `/work-lines-archive`. **Change:** For each row require successful commands and freshly observed, nonempty expected content. Record links before following them, resolve relative URLs against the page, check same-page and served-page fragment IDs, and explicitly decide how external links are treated without network access. Compare before/after file inventories and bytes or high-resolution metadata, with an explicit freshness strategy. Add one NOT MET case for each empty, stale, broken-fragment and same-tick observation.

**CX-6 — MAJOR — Task 3, `w4-here-refuses` and `w4-plain-builds`.** Their stated checks permit the right exit code for the wrong reason: `w4-here-refuses` accepts any backticked runner command, and `w4-plain-builds` only rejects names of absent scripts. A different refusal or an unrelated successful command can satisfy those observations. In this tree, the scratch-home run exited **2** and named `` `python3 scripts/regen-pages.py --page goal-tree` `` and `in this tree`. A successful scratch-project run exited **0**, logged a snapshot and named its generated page. **Change:** Assert the exact runner command and refusal cause; for the plain build assert the expected page path and meaningful page content. Add wrong-reason observations with the same exit codes.

**CX-7 — MAJOR — Task 3, `w4-served`.** “The id” and “ok true” need concrete witnesses. A server could return an unrelated page containing some ID, or a canned `{"ok": true}` for every since request. The spec specifically names `id="goal-welcome-screen"` and the page’s request with `t=yesterday` and its header. My scratch trial returned **200** for `/goal-tree` and **200** with `ok: true` for that since request. **Change:** Name the exact ID, query and header in the row; require successful page generation and JSON parsing. Add cases for the wrong ID, missing header, wrong query, malformed JSON and a refused answer.

**CX-8 — MAJOR — Task 3, world builder.** A bare origin, one commit and “a stand-in `gh`” do not determine the required responses or isolate the reads. The first scratch stand-in returned `[]` to every `gh` call: `goal-tree.py` exited **2** with `gh pr list: 'list' object has no attribute 'get'`, because `gh repo view` expects an object. A stand-in returning PR and issue arrays, a `nameWithOwner` object, and an artifact response let the build exit **0**. The world also needs a valid dated, quoted thread request, a usable `origin/master` tracking ref, and a suitable Python: the system Python selected by an initial PATH could not parse the shipped code.

**Change:** Specify each `gh` response by command, log unexpected calls and fail them; fetch the local origin’s branch into the tracking ref; specify valid thread syntax and the supported interpreter. Construct the child environment from an allow-list, including scratch `HOME`, page root and temporary directory; suppress host git configuration and prompts. Add a case that plants hostile inherited git, runner and path variables and proves they do not reach the child. Specify the clock and control git identity and dates for comparisons.

**CX-9 — MAJOR — Task 3, `w4-subset-holds` suite cases.** The five listed negatives do not establish equality of the 24 IDs. For example, a rule that checks only `page-chrome`, `suite-stop`, and the three owners could pass all five negatives and a positive while accepting an extra component or omitting another required component. **Change:** Add cases removing each required ID independently and adding an unexpected ID, each naming the difference; also test duplicate IDs if the map reader permits them.

**CX-10 — MAJOR — Task 3, pin W4-2.** `pin_red` proves that an exact command occurs as a step; it does not prove that the step is allowed to fail or is actually run. Existing W3 cases separately use `step_excused` for `if` and `continue-on-error`. **Change:** Add W4-2 to an equivalent case, testing both keys before and after the command and a comment or neighboring step as controls.

**CX-11 — MINOR — Task 3, helper reuse.** `fetch_w3_home` is not a drop-in backlog comparison: it copies scripts from an archived commit, builds the features page in a history-bearing copy, and uses the features-specific `W3_SET_ASIDE` and node-heading rule. Applying those assumptions unchanged either compares the wrong output or ignores the wrong differences. **Change:** Reuse the history and archive machinery, but specify a backlog-specific fixed input, output witness and normalization, with the cases in CX-3.

**CX-12 — MINOR — Global Constraints and mutation table.** The quoted “today” counts are stale in this checkout: for example, the pinned counts are `goal-tree` **1185**, `explainer-serve` **329**, and `regen-pages` **95**, rather than the table’s 1156/1171, 328 and 93. **Change:** Refresh the table from the merged base and require the builder to read the actual pins before adding entries; retain exact count, growth-log and fit checks.

## Held

- **A:** The hand-built project used the 14 wave-3 components plus the ten named additions, templates, threads, `docs/asks/.gitkeep`, one commit, a local bare origin, stand-in `gh`, scratch home and page root. With corrected `gh` responses, plain build and features build each exited **0**; the latter produced four links, all with matching goal-tree IDs. `session-state.py` exited **0** and printed both sweep lines. The required closure target is currently **NOT MET** as shown in CX-1.
- **E:** `served` chose a free port other than 7391, started the scratch server and stopped it on leaving the block in the successful trial. Its code also has teardown paths for failures. `no_acceptance_run(world_dir, port, judged)` fits `Wave.accept`; `accept_main` catches its exception, prints `CANNOT RUN`, and exits 2. `verify-2` uses `fetch-depth: 0`, so an ancestor commit available in the fetched history should be reachable; the future literal itself cannot yet be checked.
- **F:** The current tree’s plain command, with scratch home and page root, exited **2** and named the runner in this tree. `scripts/explainer-pages.json` and its runner are tracked, so the refusal does not depend on a separate main checkout. With a stand-in and no network, the state report exited **0** and printed both sweep lines; its failure wording also preserves those lines when `gh` cannot answer.
- **G:** The five hard-coded known-wave cases and affected mutation references are identified in CX-2. W-5 and W3-2 pin their own wave lists; adding wave 4 does not by itself alter those lists.
- **H:** The approved spec requires every goal-tree link to answer 200, the named since request, and a meaningful page; the changes in CX-5 and CX-7 make the target observations match those claims.

## Not checked

- **A:** I did not establish which later-task target is already MET today. The proposed wave-4 targets do not yet exist, and the scratch observations above are not a substitute for running each complete target. The first-page scratch build had no `qbox`; the page-words and sweep-line observations were also red.
- **B:** I did not exhaustively trace every environment, clock, git and home read in all five scripts. CX-8 records the dependencies exercised and the isolation gaps found.
- **C–D:** The listed counterexamples expose holes, but I did not construct and execute every possible wrong rule against the proposed cases. The proposed cases themselves have not been built.
- **E:** I did not test `served` under every failure and interruption path, or execute the future backlog comparison against a real `WAVE4_PAGE_BASE`.
- **F:** I did not reproduce an actual CI checkout; the conclusion about its runner registration is from tracked files and the local run.
- **G:** I did not complete an exhaustive audit of every loop, CI-reading self-test, count and mutation entry that may be affected by joining wave 4.
- **H:** I did not complete a full cross-check against every other task and slice-map dependency.

The scratch folder was deleted. No repository file was changed.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: finding: a direct page build to the former default served path is allowed when neither the running tree nor its main checkout registers a runner.
LOOSENING-CHECK 2ee3a62ea535: finding: a direct page build to the former default served path is allowed when neither the running tree nor its main checkout registers a runner.
LOOSENING-CHECK ba6e3033008f: finding: a direct page build to the former default served path is allowed when neither the running tree nor its main checkout registers a runner.
LOOSENING-CHECK e625d61f4336: finding: a direct page build to the former default served path is allowed when neither the running tree nor its main checkout registers a runner.
LOOSENING-CHECK 10f1d57f7a89: finding: a direct page build to the former default served path is allowed when neither the running tree nor its main checkout registers a runner.
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
