<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

### CX2-1 — MAJOR — G2’s first world contradicts G6 R13

**Place:** §3, G2 and G6 R13; §8, “The page root rule.”

**Claim:** In the world borrowed from wave 4, the plain command builds when the page-root folder is absent. R13 also says an absent folder named by `EXPLAINER_SERVE_ROOT` must be refused as today.

**Evidence:** Wave 4 defines the world with `EXPLAINER_SERVE_ROOT` set to the project’s `docs/explainers`. G2 requires a successful build when that folder is absent; G6 R13 requires exit 1 for that same input. §8 says to retain `served_root` as the one rule. In [brief-compose.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/scripts/brief-compose.py:139), that rule refuses an invalid named directory.

A right build cannot satisfy both observations in the specified world. I ran the current generator in a scratch wave-4 project, but its missing-data refusal occurred first, so that run did not independently reach the page-root check.

**Smallest fix:** Decide which absent-root case should build and specify how it differs from R13. If the first-page test is meant to use the unset-variable default, say so and test that world explicitly.

### CX2-2 — MAJOR — G3 still permits missing documents and pairs

**Place:** §3, G3; round 1 finding CX1-6.

**Claim:** The listed values on two nodes’ cards establish that the cards show what the project’s documents say.

**Evidence:** [G3](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:101) requires the listed *values*, but does not require every example document name, every pair, or missing-side labels. A generator could render all listed values for one pair on each node while silently dropping a second pair and its document names. That meets the written failures while producing an incomplete page. This leaves the complete-pairs part of CX1-6 unanswered.

**Smallest fix:** Give each example node an explicit expected set of document names, pairs, missing-side labels and milestones, and compare the complete sets on its card.

### CX2-3 — MAJOR — G7 rejects a correct suite that runs all its cases

**Place:** §3, G7; question 2’s account of the wave 3 checker decision.

**Claim:** The suite must exit 4 and report exactly the two named cases as NOT RUN.

**Evidence:** [G7](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:155) rejects every exit other than 4. The approved [wave 3 checkers spec](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-checkers-design.md:273) allows a new-project suite to exit 0, or exit 4 naming cases not run. A corrected suite can make its two data-dependent cases use controlled fixture data, run all cases and exit 0. G7 would fail that build solely because it skipped nothing. CL1-14 asked for 0 or 4, and this part remains unresolved.

The current no-data suite did fail in the scratch project:

```text
self-test exit 1
FileNotFoundError: .../tree/docs/backlog-page.json
```

**Smallest fix:** Accept exit 0 when all cases run and pass; accept exit 4 only when the named permissible cases are the only cases not run.

### CX2-4 — MAJOR — G8 omits changes required by the absent-page link rule

**Place:** §2 cut I; §3 G5 and G8.

**Claim:** A correct after-wave page may differ from the before-wave page only in G8’s enumerated lines.

**Evidence:** The current [xview_html](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/scripts/gen-goals-page.py:874) unconditionally renders links to both `/features` and `/goal-tree`. G5 requires those links to be omitted when their pages are absent. [G8’s list](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:161) permits no such difference, and does not specify that both target pages must exist for the comparison. A correct build compared with an absent target fails the regression item.

**Smallest fix:** Specify the page-root contents for both fresh builds and allow exactly the link omissions required by G5 when targets are absent. Check both target-present and target-absent conditions.

## Held

- **A:** The fold addresses the old-page preservation wording, corrects the closure command and membership check, adds the absent-page and build-order cut, corrects the approved checker decision, and accounts for estimate exclusions. G3 and G7 retain the defects identified above. I did not finish an independent finding-by-finding verification of all 26.
- **B:** The revised table incorporates the documented round 1 corrections for backlog selection, pair state, milestone source, PR fan-out and topic links. I did not rebuild the two documented nodes or verify every cell.
- **C:** G1 now uses the subset closure form and separately checks membership. G2 checks that the invocation writes a page and checks cards. G3, G7 and G8 have the defects above. G5 now checks matching fragments and target IDs and names the failed-rebuild observation here. I did not construct and run a correct and an incorrect implementation for each item.
- **D:** G6 has thirteen rows and preserves earlier page bytes on refusal. R13 conflicts with G2 as described above. I did not rerun all thirteen rows or establish that every remaining after-state is reachable.
- **E:** The map names all nine cuts. The G2/R13 and G5/G8 interactions need correction.
- **F:** The approved wave 3 checkers spec permits exit 0 or a named exit 4 and says the new-project checker is not claimed to work under its approved option A. The stated arithmetic is approximately `5 × 163 / 60 = 13.6` hours, with the listed exclusions disclosed.
- **G:** In the scratch project, the no-data generator refused naming four files, and its self-test exited 1 with a missing-data traceback, consistent with T3 and T17. The scratch folder was deleted.

## Not checked

- **A:** Every individual round 1 finding and every potential new defect introduced while folding it.
- **B:** The requested complete comparison of the features page, goal tree and goals page for two documented nodes, including served pages.
- **C:** Executable right-build and wrong-build trials for each of G1–G8; all four G2 worlds; both G5 worlds; and the failed-rebuild display in this repository’s suites.
- **D:** Independent reruns of all thirteen today states, both preservation conditions for every refusal, and all proposed after states.
- **E:** Every cross-reference and possible contradiction among the cuts, done items, map, scope and options.
- **F:** Every consequence of all options, the underlying spend-log totals, and whether any further owner decision has been taken silently.
- **G:** Every RUN appendix row on which §1 or a done item rests. No past session transcript was opened, and no repository file was changed.

VERDICT: NOT CONVERGED
