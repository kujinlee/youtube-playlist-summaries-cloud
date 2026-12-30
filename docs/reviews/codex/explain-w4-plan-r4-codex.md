<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

### CX4-1 — MAJOR — Task 13, `w4-mutations-grew`

**Claim:** An entry turned round or replaced cannot satisfy a cut’s requirement for a new entry; the length check refuses it.

**What is true:** Length is checked for the list as a whole, while novelty is defined by an entry’s serialized content. A changed existing entry therefore appears new. For example, a base list of 10 entries for two cuts can contain a modified old entry naming the first cut and one genuinely new entry naming the second cut; one unrelated addition brings the length to 12. Both cut pairs have distinct apparently new entries and the length threshold passes, although the first cut added none. I ran that count as a small arithmetic counterexample. Task 6 itself establishes that entries may be inverted while retaining their name and place.

**Fix:** Identify additions by stable entry identity, and require a distinct identity absent from the base for each cut/script pair. Keep the aggregate length and pin checks as separate checks. Add the changed-entry-plus-padding observation to the rule’s cases.

**Last fold:** Caused by the fold’s replacement rule.

### CX4-2 — MAJOR — Task 8, `branch_literals`

**Claim:** Excluding top-level names used only by suite names finds production literals, and the case prevents a later reader from escaping the search.

**What is true:** That classification hides production functions already. My AST prototype reproduced **29** and **9**, but classified `session-state.py`’s `waits_on_owner` as suite-only because its production callers are in other modules: `goal-tree.py` calls `_SS.waits_on_owner` in `derive` and elsewhere. It similarly classified `ledger_done` as suite-only. A later branch literal in either function would be invisible. A production function whose name begins `self_test` or `_self_test` is also excluded by the stated naming rule, regardless of its callers.

The search also cannot see a branch name assembled from pieces or imported as another module’s constant. Today, production readers including `_blocker`, `eval_done_when`, and `ask_copies` already read branch-dependent constants without holding the literal themselves; the plan separately addresses those constants, but the literal case does not establish the claimed coverage.

**Fix:** Define the suite exclusion by explicit suite bodies and an explicit, checked list of suite-only helpers, rather than inferred local callers or a name prefix. Add negative cases for a production function called from another module and for a production function with a suite-like name. State the literal search’s limits and retain the caller tracing needed for indirect readers.

**Last fold:** Caused by the fold’s new search design.

### CX4-3 — MAJOR — Task 8, snapshot and `story`

**Step:** For a `declared on ` change line, take the words before the first `: ` as the heading and the rest as the thread.

**What is true:** The first split correctly finds the branch heading, but the remainder is **not just the thread**. `changes` writes a ledger handoff note and state after it. Today `story` additionally cuts at ` (was in the ledger` before extracting the reference. For a valid line whose thread is simply `PR #30`, using the rest directly produces `PR #30 (was in the ledger as [fix] PR #30 under g): ✅ merged` as the reference. I ran this extraction against a representative `changes` line. This can change the existing repository’s timeline prose.

**Fix:** Split at the first `: ` to remove the variable branch heading, then preserve the existing handoff-note cut before calling `ref`. Add a case with a thread reference that has no ` · ` suffix, on both `master` and `main`.

**Last fold:** Caused by the new `story` instruction.

### CX4-4 — MINOR — Task 8, failed lookup with a working fetch

**Step:** The three downstream results use `errors["merged"]` as their reason; `ask_copies` receives the failed lookup reason.

**What is true:** `ask_copies` currently treats its `fetch_why` argument as evidence that the fetch failed and emits “origin branches not refreshed.” If a builder passes the stated lookup reason into that existing argument after a successful fetch, the page makes a false claim. The plan’s new test checks for no traceback and the three inputs, but does not check that this sentence is absent.

**Fix:** Keep the fetch failure reason separate from the missing-default-branch reason. Pass only an actual fetch failure as `fetch_why`, and use the lookup reason for the new default-branch-not-read problem. Assert that a working fetch does not produce the “origin branches not refreshed” sentence.

**Last fold:** Caused by the new failed-lookup wording.

## Held

- **A — Branch value:** The plan explicitly supplies the value to `collect`, `landed_report`, a print without a build, and `thread_handoff`; it names the production callers of the changed merged-log functions. The constants and their indirect consumers found in the inspected code are addressed by the general instruction and named functions. This is not an exhaustive independent proof of all callers; see Not checked.
- **B — Literal counts:** My AST prototype returned **29** literals in `goal-tree.py` and **9** in `session-state.py`, matching the plan. The exclusions are unsound as described in CX4-2.
- **C — Snapshot key:** `fingerprint` excludes only `at` and `head`; omitting the key on a known `master` snapshot preserves its fingerprint. A failed lookup produces an incomplete live snapshot: `append_if_changed` refuses snapshots with `cannot`, and the renderer uses the earlier logged snapshot for the tree and page header. Thus a failed lookup does not write a misleading keyless snapshot to the log. The handoff parsing qualification is CX4-3.
- **D — Failed lookup:** The plan avoids calling `behind_master` and `behind_ff` without a branch and specifies their unknown results. `ask_copies` can retain its existing no-default-tip behavior, subject to the separate reason issue in CX4-4.
- **E — Wave 4 rule and acceptance:** The named helpers exist with the stated signatures. `Wave` fields are `subset`, `targets`, `tree`, `accept`; `accept_main` catches `NotRun` at its outer seam and returns 2 with `CANNOT RUN`. The replacement-plus-padding gap is CX4-1.
- **F — Fold consistency:** The two-line Task 6 anchor matched once. The inspected prices agree on 19.20 hours, 32–41 hours, 50 entries and 932 seconds. I found no remaining `accept_wave4` or Task 14a/14b reference in the searched plan text.
- **G — Measured checks:** I ran **2 of the 30 measured rows** in the plan and reproduced **2**: workflow marker counts, and `sweep-costs.py --fit` with 11,339 mutations, 132 shards, worst 1,955 seconds and 4,075/4,080 seconds for the other schedule. I also ran the literal-count prototype, anchor count, handoff extraction and mutation-length counterexample.

## Not checked

- **A:** I did not independently trace every call site and every literal through a built cut; the cut is not implemented. The plan’s general instruction covers more than the named call-site list, so I cannot certify that list as exhaustive.
- **B:** The prototype implements one interpretation of “only names of the suite use it”; it is not an implementation supplied by the plan. I did not search every other module for imported branch constants.
- **C:** I did not render a full page with a constructed handoff or compare complete page bytes after an implementation of Task 8.
- **D:** I did not execute the unimplemented `collect` path with a working fetch and failed lookup.
- **E:** I did not execute the unimplemented wave 4 rule or its acceptance case; CX4-1 is a counterexample to the specified predicates.
- **F–G:** I did not rerun the remaining **28 measured rows**. They require scratch worlds, copies, builds, git fixtures, or the unimplemented cuts; several require executing project test programs whose subprocess behavior was not fully established as harmless stand-ins. The full diff and full plan were requested; tool output was truncated during the bulk reads, so this review cannot claim a complete line-by-line read of either.
- The work used **two** temporary directories rather than the requested single directory. Both were outside the repository; no repository file was intentionally changed.

VERDICT: NOT CONVERGED
