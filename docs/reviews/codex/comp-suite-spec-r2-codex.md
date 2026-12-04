<!-- codex-review: model=gpt-6.1-terra -->

**Verdict: not converged.** The fold resolves several round 1 gaps, but introduces conflicts in the composer, identity rules, and gate.

1. **High — Required composer type breaks generated pages. `fix_induced`**  
   **Where:** [spec §5 and §6.2](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md:183).  
   **Evidence:** The spec requires `brief-compose.py` to refuse every invocation without `--type topic|walkthrough`. The goal tree, backlog table, and features generator call that composer to supply their Ask tray without a type; for example, [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/scripts/goal-tree.py:3748) and [gen-backlog-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/scripts/gen-backlog-page.py:4480). Neither type describes those generated pages.  
   **Fix:** Specify a supported composition mode for generated pages, its callers and metadata behavior, while requiring a type for new hand-written pages. Test all existing generator call paths and missing-type refusal for hand-written composition.  
   **CHANGES OWNER ANSWER Q4: no.**

2. **High — Q2’s reference and grouping rules conflict on kind. `fix_induced`**  
   **Where:** [spec §6.1](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md:276).  
   **Evidence:** A live entry with one identity is called a reference, and lines 303–305 require a row to leave waiting whenever a live entry carries that identity. But consolidation matches both row **and kind**; an action entry naming a decision row remains separate, as does an ask whose declared action identity conflicts with its decision kind ([goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/scripts/goal-tree.py:1550)). Both groups’ stated rules cannot hold for those inputs. Also, `identity()` deduplicates identical tokens before counting them, so two identical occurrences still resolve, contrary to “exactly one.”  
   **Fix:** Define a reference as the validated `(row, kind)` identity that actually merges, specify how conflicts and repeated identical tokens are displayed, and test both kinds of mismatch and duplicate tokens.  
   **CHANGES OWNER ANSWER Q2: no.**

3. **High — The owned-count gate cannot establish the stated computation rule. `fix_induced`**  
   **Where:** [spec §5](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md:192).  
   **Evidence:** The entry describes one owner function, then names both `open_rows_by_node` and `gap_counts`; the displayed total is `len(gaps)`, while `gap_counts` tallies the filtered subset ([goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/scripts/goal-tree.py:2758)). An AST check that merely finds a call somewhere in the borrowing module cannot establish that the rendered value comes from that call: an unused call plus an independently calculated linked value passes. Equality on one build also cannot prove shared computation.  
   **Fix:** Define the owned quantity and its actual producer pipeline, then specify a check tied to the rendering path and meaningful fixtures that reject an unused owner-function call plus an independently calculated value. Include zero and absent-node cases.  
   **CHANGES OWNER ANSWER Q3: no.**

4. **High — The legacy exemption is not an enforceable frozen baseline. `fix_induced`**  
   **Where:** [spec §5](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md:188).  
   **Evidence:** `LEGACY_UNTYPED` “may only shrink,” but the spec provides no immutable comparison point or method for a gate to tell a newly added name from one present at the plan’s merge. Editing the literal and adding an untyped page together can pass the other listed conditions. “Every fragment at the plan’s merge commit” also leaves the baseline dependent on an implementation commit that does not yet exist.  
   **Fix:** Define a reviewable initial manifest and a check against a trusted prior revision or equivalent ratchet, including behavior for renames, deletions, and unreadable history. Test adding a page and its name together. Freezing legacy fragments rather than tagging them remains implementable with that mechanism.  
   **CHANGES OWNER ANSWER Q4: no.**

5. **Medium — The gate’s coverage and negative tests remain underspecified. `fix_induced`**  
   **Where:** [spec §5](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md:200).  
   **Evidence:** The declaration checks do not require their sentences to equal §2’s sentences, despite line 88 saying they do. “A cell … made concrete” supplies no observable test for broad cells such as “status” or “current state,” and “one [negative case] per bullet” does not cover the several independent conditions within each bullet. An unreadable fragment is likewise not explicitly a refusal.  
   **Fix:** Require exact registry-to-§2 agreement; enumerate observable forbidden elements or source patterns and their scope for every cell; require unreadable inputs to report CANNOT RUN; specify a negative fixture for each independent failure condition.  
   **CHANGES OWNER ANSWER Q1 or Q4: no.**

6. **Medium — Existing pages are exempted from the reader-level role test. `fix_induced`**  
   **Where:** [spec §2 and §5](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md:103).  
   **Evidence:** Every existing fragment is described as frozen history with no question, including recent topic and walkthrough pages. The architecture review checks only “every page type,” while backlog #384’s falsifier concerns a **page** whose stated question another page answers. Thus an existing page can remain presented to readers with overlapping current content while escaping the proposed review.  
   **Fix:** Define how readers distinguish historical pages from current answers and require the reader-level review to inspect reachable legacy pages as well as types, or document and test a clear historical presentation that prevents them being mistaken for current answers.  
   **CHANGES OWNER ANSWER Q1 or Q4: no.**

7. **Medium — The freshness fold asserts a guarantee the hook does not provide. `fix_induced`**  
   **Where:** [spec §3](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md:126).  
   **Evidence:** The hook explicitly never blocks and can report failed or timed-out generators, leaving pages stale ([regen-pages.sh](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/.claude/hooks/regen-pages.sh:13)). The spec says rebuilding is built and fails if any served page is older after a matching merge, without accounting for those failures. Its assertion that `/_stale` marks outside-session merges is also bounded by watched `PAGE_SOURCES`, not all changes affecting a page.  
   **Fix:** Describe the hook as an attempted rebuild, specify failure reporting and the limits of source-based staleness detection, and distinguish that observed behavior from any stronger desired guarantee.  
   **CHANGES OWNER ANSWER Q1: no.**

8. **Low — The Q1 status change lacks a test for the promised note. `fix_induced`**  
   **Where:** [spec §6.2](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md:312).  
   **Evidence:** The proposed `⛔ obsolete` value exists in [check-goal-status.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-spec/scripts/check-goal-status.py:139), and treating the earlier document as history is consistent with Q1-A. But the falsifier checks only status and a path in the first 18 lines; a path with no statement that this spec is the current design passes.  
   **Fix:** Add a failure observation for a missing or misleading top note identifying the current design.  
   **CHANGES OWNER ANSWER Q1: no.**

The round 1 folds for the recount, #768’s closed status, the semantic whole-suite falsifier, and the distinction between `waits_on_owner` and declared `owner-wait` are supported by the repository. M5 remains with the owner and is not re-raised. The remaining round 1 concerns are addressed only to the extent qualified by the findings above.

| Command group | rc |
|---|---:|
| HEAD, status and both round 1 reviews | 0 |
| Revised spec | 0 |
| Earlier spec, ADRs, context, feature and backlog searches | 0; output truncated |
| Targeted generators, identity, registration and composer searches | 0; output truncated |
| Targeted counts, freshness, status and approval checks | 0 |

**NOT RUN:** generators, server, browser, tests, review-verdict recorder, GitHub or network calls. No files were edited. Truncated reads limit independent verification of the complete earlier spec, ADRs, context, and all named pages and generators.

VERDICT: NOT CONVERGED
