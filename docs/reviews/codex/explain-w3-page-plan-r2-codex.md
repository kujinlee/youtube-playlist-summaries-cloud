<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — MAJOR — Task 1, `w3-closure` and `w3-closure-generator`.** The plan says these targets cover P1(a)–(c), including that the subset is **exactly** wave 2’s eleven components plus the three named components. Their stated observations are closure and the generator’s dependency closure. A subset with an unrelated extra component, or one missing a wave-2 component that the generator does not depend on, can still satisfy those observations. Add an explicit equality check against the 14 component IDs and a red case for both an extra and a missing component.

**CX-2 — MAJOR — Task 3, “The build, in order,” step 2.** The plan instructs the builder to create a private folder inside the output’s folder, but does not say to create that parent first. A fresh project’s `docs/explainers` is explicitly allowed to be missing: `brief-compose.served_root()` returns the missing path and does not create it. Creating a temporary directory *inside* that nonexistent path fails before the composer can run. Task 2 says to make a missing root after rendering, but the new Task 3 sequence omits that action. State exactly when to create the output parent, including the unset-HOME and explicit-`--out` cases, and test the missing-parent path and cleanup on failure.

**CX-3 — MAJOR — Wiring pins, W3-2 timeout.** The prescribed cap is 240 seconds plus approximately 165 seconds for six suites, rounded up. But `check-explain-waves.run()` executes targets sequentially, and the plan gives many targets their own subprocesses and worlds. A 240-second **per-child** bound does not bound the sum of those children. Measuring the step on Task 1 also does not measure the additional work and changed behavior introduced by later tasks. This is only a rewording of round 1 CL-14’s missing workable time limit: it supplies a number without a sound bound for the step it limits. Measure the complete step after each task, set a cap for its aggregate work with headroom, and specify what happens when it cannot fit the job budget.

**CX-4 — MAJOR — Task 1, `w3-suites-fresh`.** P7(a) requires all six suites to **exit 0** as well as meet the base case counts. The target’s “Reads” cell specifies case-count comparisons but no exit codes. A suite can print its full tally and exit nonzero; the described target can pass it. Add each suite’s exit status to the observation, and a test where the count is unchanged but the process exits nonzero.

**CX-5 — MAJOR — Task 1, `w3-mutations-grew`.** The rewritten target counts entries by a case-name prefix and checks that they were absent from the base manifest. P7(d) requires an entry for each cut **naming a case that cut added**. A newly added manifest entry can name a suitably prefixed case that already existed at the base, or name a nonexistent case; the stated prefix comparison alone does not establish that the case was added by the cut. Compare the named cases with the base and current suites as well as the manifests, and make both counterexamples red. This is an incomplete fix for round 1 CL-4.

## Held

- **A — Coverage mapping, as written:** P1(a) uses `w3-closure`; P1(b) has the gap in CX-1; P1(c) uses W3-1 and its `pin_red`; P1(d) uses `w3-template-shipped`; P1(e) uses W3-2 and its pin. P2(a)–(c) use `w3-page-under-project-root`, P2(d) uses `w3-print-out` and `w3-root-settings`, and P2(e) uses `w3-out-flags`. P3(a)–(c) use `w3-no-tree-refusal`. P4(a)–(c) use `w3-tray-on-first-page`, and P4(d) uses `w3-no-runner-refresh`. P5(a)–(e) use `w3-links-present-only`. P6(a)–(f) use `w3-own-words`, and P6(g) uses `w3-held-words` plus the acceptance record. P7(a) uses `w3-suites-fresh`, subject to CX-4; P7(b) uses `w3-checkers-here`; P7(c) uses `w3-home-page-unchanged`; P7(d) uses `w3-mutations-grew`, subject to CX-5, and the CI sweep and growth check. P8(a)–(d) use `w3-keeps-tray-page`.
- **B — Facts:** A search for actual `key_link` calls supports the five external callers named in Task 4. The additional `check-retired-references.py` search hits are documentation, test strings and AST inspection, not calls.
- **C — Order:** The plan explicitly serializes Tasks 1–6 and names their shared files. The current instrument’s `run()` does allow unrequired targets to remain NOT MET or NOT RUN; an unrequired target that becomes MET makes the command fail until required.
- **D — Buildability:** The plan now names the three `_seed_names` test substitutions, the stand-in composer and the two backlog mutation entries that need to move.
- **G — Price:** The displayed argued hours sum to 14.5, and the rounded task column sums to 30.7 while 14.5 × 2.11 rounds to 30.6.

## Not checked

This review is **incomplete**. In particular, I have not established that all 22 round-1 findings are fixed, nor tested the new seed retry, context-manager restoration, held-word extraction, base counts, mutation prices, or all task transitions. I have not independently recomputed the 2.11 ratio from the spend log. The coverage mapping above identifies the plan’s intended checks; it is not a finding that every other observation is adequately checked.

For **E** and **F**, I did not run the complete existing-project or fresh-project workflows, including page answers, refresh, failure markers and the shipped-file boundary. The remaining flagged lines were not individually compared in enough context to give a reliable loosening answer; their missing answers must remain on HOLD. No repository files were changed and no network commands were run.

## Loosening answers
LOOSENING-CHECK c648ae32c940: finding: a pending marker no longer always blocks implementation dispatch; a successful convergence-record check can permit it while the marker remains
LOOSENING-CHECK 87d62672d29a: finding: a pending marker no longer always blocks implementation dispatch; a successful convergence-record check can permit it while the marker remains
LOOSENING-CHECK 09a6cebca519: not a loosening
LOOSENING-CHECK 1dcdc07e6019: not a loosening
LOOSENING-CHECK 38dda95f0cb0: not a loosening
VERDICT: NOT CONVERGED
