<!-- codex-review: model=gpt-6.1-sol effort=high -->

**CX-1 — BLOCKER — Task 2, Steps 4–5; mutation registration table**

The plan adds cut L to `WAVE3_CUTS` and extends `fetch_w3_mutations` to read `check-features.py`, while keeping the already-required `w3-mutations-grew` green.

That cannot work with the prescribed changes. `wave3_suites()` runs only `WAVE3_BASE_COUNTS`, which excludes both checkers. `fetch_w3_mutations()` obtains passed names from that result; an added checker therefore gets an empty `obs["ok"]`. Moreover, Task 4 introduces `check-features.py`’s passed-case printing, after Task 2 needs it.

A small call to `w3_mutations_rule`, with otherwise-satisfactory observations and cut L registered, returned:

`False, 'cut L, check-features.py: not printed as passed: explain wave 3 cut L: sample'`

Task 3 has the same missing-suite wiring for `check-anchors.py`.

**Fix:** explicitly provide the checker suite observations to mutation verification, preserving the page’s separate base counts. Introduce passed-name reporting for Task 2’s L cases in Task 2, and test the real observation path before registering each cut.

**CX-2 — MAJOR — Task 5, Step 4; inherited local-run constraints**

The mandatory `--mutate --only scripts/gen-features-page.py` validation cannot pass the local duration guard. Even interpreting the shorthand with its required ROOT argument, `--only` selects all mutations targeting that script.

Using the plan’s own 129 entries and 14.1-second suite time, `local_budget_refusal()` returned:

`REFUSED LOCALLY — this run would take over 30.6 min here (local budget 10 min)`

The estimate is `(129 + 1) × 14.1 = 1,833 seconds`. This also exceeds the inherited approximately 270-second command limit.

**Fix:** give fully spelled-out local commands that fit the limits, and make the PR’s CI sweep the required kill evidence for the complete manifest. Explicitly exclude CI-only sweep commands from the blanket “every check step” local instructions.

**CX-3 — MAJOR — Task 1 fetch interfaces; Task 6, Step 2**

Task 6 promises four additional steps “in the same world,” but directs the builder to implement them by “reusing the fetches of Task 1.”

Those fetches stage worlds for their targets. Their supplied construction primitive, `wave3_world()`, unconditionally creates a fresh temporary world and tree. No interface is specified for observing the existing acceptance world. Reusing the fetches directly would test fresh projects instead of the project left by the page’s acceptance steps; the stand-in cases A6–A7 do not require world identity.

**Fix:** specify shared observation helpers taking `(world, tree, run)`. Target fetches should construct worlds and call those helpers; acceptance should pass its existing world and tree. Add a case that verifies all four steps receive those same objects without another world build.

**CX-4 — MINOR — Task 2, Step 1**

The instruction says L5 fails today.

It already passes its stated expectation. Over the shipped templates, adding both a duplicate `onboarding` claim and a well-formed `done:` line, with neither goal-tree file present, produced exit 2, empty stdout, and only the threads-file refusal on stderr. `main()` returns from its `ThreadsUnreadable` handler before printing collected faults.

**Fix:** classify L5 with L2, L3, L4 and L6 as an existing boundary that must remain green.

**CX-5 — MINOR — Existing-behaviour boundary; flagged `315b11ea24c0`**

The shared acceptance setup changes a wave-2 refusal path. Master calls the supplied port finder once, then refuses an invalid first result. The branch wraps it in `free_port()`, which retries.

With socket observations stubbed—no connection made—a finder returning `7391`, then `50123`, let branch `accept_world(2, …)` complete setup on `50123`. Master’s setup refused the first result with:

`port 7391 is the live server's; the acceptance run never uses it`

This fails the flagged-lines requirement that every master refusal remain refused on that path.

**Fix:** add a compatibility regression and preserve wave 2’s single-result supplied-finder behaviour; restrict the new retry behaviour to wave 3.

## Held

- **A:** Every lettered C1–C4 observation has a mapped task and target or the spec-authorized CI/person observation. Q1 A, Q2 A and Q5b A are retained.
- **B:** Confirmed suite counts **132/38/126**, mutation counts **81/17/129**, reporter formats, and the sampled situation outcomes.
- **C:** The per-suite target split supports staged requirements; CX-1 prevents the stated ordering from passing CI.
- **D:** Mutation pins, shipping registrations and fixture-variation updates are generally identified; CX-2 and CX-3 leave concrete execution gaps.
- **E:** Eighteen original situations plus rows 45–46 matched their stated current outcomes. All twenty met expectations with the cut-L prototype, including single-file and unreadable-file refusals.
- **F:** The prototype preserved this repository’s plain checker exit code, stdout and stderr exactly with both files present. World suite failures and unchanged 19-file inventories also reproduced.
- **G:** Task prices total **9.0 hours**. The quoted mutation floor computes to **142.202 seconds**, approximately 142; fourteen instrument entries cost 420 seconds. G0 is explicitly separate.

## Not checked

- **A:** The proposed targets and cases are not implemented, so their enforcement cannot yet be executed.
- **B:** Did not rerun every situation or every §3 fact row.
- **C:** No CI runs or actual task merges.
- **D:** No mutation sweep; tested its duration refusal through the pure function only.
- **E:** No cut-N implementation or mixed failure/NOT-RUN integration run.
- **F:** No future fixture-conversion kill evidence or complete page comparison.
- **G:** No future CI duration measurements.

## Loosening answers
LOOSENING-CHECK 08b189886428: not a loosening
LOOSENING-CHECK 185a044528c4: not a loosening
LOOSENING-CHECK 315b11ea24c0: finding: a supplied finder returning 7391 then a free port now proceeds past setup on the latter; master refused the first result before building the world
LOOSENING-CHECK f58123870c5f: not a loosening
LOOSENING-CHECK b0f5d92ebeeb: not a loosening
LOOSENING-CHECK 304fa38901ee: not a loosening
LOOSENING-CHECK 41554507c53e: not a loosening
LOOSENING-CHECK 0572680478a8: not a loosening
LOOSENING-CHECK 72a5a8bd08dc: not a loosening
LOOSENING-CHECK fda55157a069: not a loosening
LOOSENING-CHECK c37a9dc5ef4c: not a loosening
LOOSENING-CHECK 82ae5fee872c: not a loosening
LOOSENING-CHECK 140760ad7615: not a loosening
LOOSENING-CHECK 8c68f68a4799: not a loosening
LOOSENING-CHECK aed525a24598: not a loosening
LOOSENING-CHECK 47c5db3dad88: not a loosening
LOOSENING-CHECK d0e13cfce59c: not a loosening
LOOSENING-CHECK 6c1c3e063ae4: not a loosening
LOOSENING-CHECK 0080558c7e75: not a loosening
LOOSENING-CHECK 538ba4b696f9: not a loosening
LOOSENING-CHECK 93010aaad4bd: not a loosening
LOOSENING-CHECK 95690c6aa3c2: not a loosening
LOOSENING-CHECK 48705d6135d4: not a loosening
LOOSENING-CHECK d4d689fb8163: not a loosening
LOOSENING-CHECK 1ef15d876fa7: not a loosening
LOOSENING-CHECK 53ba64738ea5: not a loosening
LOOSENING-CHECK f0c89946aa74: not a loosening
LOOSENING-CHECK f4c06d219336: not a loosening
LOOSENING-CHECK 8bbb8461385c: not a loosening
LOOSENING-CHECK 0bfe361f1a83: not a loosening
LOOSENING-CHECK 8d4ef76948fe: not a loosening

VERDICT: NOT CONVERGED
