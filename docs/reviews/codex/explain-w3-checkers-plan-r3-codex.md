<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — Slice map, “What can be built at the same time.”**

The general merge instruction says the second task to merge adds “its own two ids” to `WAVE3_REQUIRED` and W3-2, removes those two from `W3_NOT_YET_REQUIRED`, and adds its script to cut N.

Task 2 instead owns **three** IDs and adds `check-features.py` to **cut L**. If Task 2 merges second after Task 3 or 5 and the builder follows the general instruction literally, one of Task 2’s targets remains unrequired or remains in `W3_NOT_YET_REQUIRED`; alternatively, the checker is registered against the wrong cut. The task-specific Step 5 gives the correct three IDs, but it conflicts with the general instruction at precisely the merge point it governs.

Change the general instruction to state Task 2’s three-ID, cut-L operation separately from Tasks 3–5’s two-ID, cut-N operations. The pairwise result should be:

| Parallel pair | Combined required IDs, also removed from `W3_NOT_YET_REQUIRED` | `WAVE3_CUTS` additions |
|---|---|---|
| 2 + 3 | Task 2’s three and anchors’ two | L: features; N: anchors |
| 2 + 5 | Task 2’s three and page’s two | L: features; N: page |
| 3 + 5 | anchors’ two and page’s two | N: anchors and page |
| 4 + 3 | features-suite two and anchors two, in addition to already-merged Task 2’s three | N: features and anchors; retain L: features |
| 4 + 5 | features-suite two and page two, in addition to already-merged Task 2’s three | N: features and page; retain L: features |

For every pair, W3-2 must match `WAVE3_REQUIRED`, and the instrument docstring must take the count printed by the combined suite, not either branch’s count.

**CX-2 — MAJOR — Task 2, “The rule, as probed”; Review Focus 1; C2 situations.**

The plan puts the “no goal tree” disclosure only in the success summary. `main()` returns before that summary when it finds a feature-tree fault. In my cut-L prototype, the shipped tree with both goal-tree files absent and `onboarding` claimed twice exited 1 and printed the duplicate-area fault, but did not say that goal-tree names were not checked.

That misses the requested no-silent-pass boundary for a project that keeps no goal tree. The situation target checks the fault and exit code but does not require the disclosure for faulting runs.

Add a named case for a tree fault with neither goal-tree file and require an explicit disclosure on that path. Preserve the separately specified refusal-first behavior for a well-formed `done:` line; do not replace or hide the fault.

## Held

**R1 and F — output changes.** The round-2 correction accurately identifies an additional output change: the suites themselves change. Here, Task 2 makes `check-features.py --self-test` print passed-case names; Task 3 changes `check-anchors.py --self-test` from `✓` lines to `ok` lines; the instrument’s self-test output and count also change as cases are added. These are distinct from the approved plain-checker change when both goal-tree files are absent. The plan preserves the plain checker’s output with both files present in the prototype’s relevant path.

**R2 and B — situations.** In a scratch copy with the shipped templates and the checker’s local dependencies, I ran all 44 table situations against both today’s checker and a literal cut-L prototype. Today, exactly rows **1–6, 27, 29, 31 and 33** missed the specified post-cut outcome; with the prototype, all **44** met their row’s exit-code and required-word checks. This includes the situations not listed as run in round 1. The separate faulting no-goal-tree run exposed CX-2.

**R2 and D — mutation fetch.** In a small scratch Git repository, I adapted the real `fetch_w3_mutations` body to read a checker manifest and the proposed cached suite result. It observed a new cut-L entry, its printed passed name, and counts **81 → 82**; a subsequent suite read reused the cache, so the checker runner was called once. This supports the proposed wiring for that path, with the limits below.

**A — coverage.** The plan maps the lettered C1–C4 observations to tasks and either named targets or the spec’s person/CI observations. I found no lettered observation or owner answer wholly without a mapped task and observation. CX-2 identifies an additional boundary that the planned cases do not enforce.

**C — intended required-target order.** Subject to CX-1 and actual implementation:

- **Task 1:** the existing 18 page targets remain required; the nine new targets are registered but excluded from the required list. Its changes must keep the existing `w3-mutations-grew` green.
- **Task 2:** adds the no-goal-tree, situations, and goal-tree-step targets because cut L and W3-3 make them pass.
- **Task 3:** adds the anchors world and here targets when its suite and written lists make them pass.
- **Task 4:** after Task 2, adds the features world and here targets when its suite and lists make them pass.
- **Task 5:** adds the page world and here targets when its suite and lists make them pass.
- **Task 6:** requires no additional target; all nine should already be required, and A8 checks the completed list.
- **Task 7:** records the acceptance run and adds no target.

The existing page targets remain required throughout. This is the plan’s intended ordering, not evidence of actual green PR runs.

**E — refusals and suite return codes.** The cut-L prototype retained nonzero outcomes for the table’s single-file and unreadable-file situations. `fixture_git.suite_rc` gives a real failed case precedence over NOT RUN: `passed < ran` returns 1 before the exit-4 branch.

**G — arithmetic.** Tasks 1–7 total **9.0 hours**. The stated minimum mutation growth is approximately **142 seconds**, and 14 instrument entries at 30 seconds each give **420 seconds**. G0 is expressly identified as separate, unpriced gate work.

## Not checked

- **A:** The targets and cases do not yet exist, so their eventual enforcement and every mutation kill remain unverified.
- **B:** I did not independently rerun every measured fact in spec §3 or audit every real-file read in the three suites.
- **C:** No task was implemented, merged, or run in CI. The green explanations above are conditional on implementing the stated work and resolving CX-1.
- **D:** The fetch prototype exercised one checker and its cache, not S12–S16 in full. In particular, I did not demonstrate both checker manifests, the missing-output NOT RUN path, or the two distinct base commits through that prototype.
- **E:** Cut N was not implemented; the final NOT-RUN lists, their caps, and mixed failure/NOT-RUN suite behavior were not integration-tested.
- **F:** I did not run every repository command after each hypothetical task or prove every converted case still kills its mutation. The disclosed suite-output changes already mean the literal claim that *no command* changes output is false.
- **G:** Future CI durations and the accuracy of the argued hours were not measured.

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
