<!-- codex-review: model=gpt-6.1-terra -->
REVIEW GAP: claude — alternation


## Findings

- **MINOR — Repeated slugless trunk names can still merge across a heading.** [scripts/gen-features-page.py:242](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/page-coherence-767/scripts/gen-features-page.py:242) starts with `group_tree(nodes)`, which has already merged groups with the same name. For `## T / ### a / ## U / ## T / ### b`, `map_trunks` finds three trunks, but `sections` produces only `T` containing both nodes and an empty `U`. The second `T` has no row or section, and `g7_refusal` returns `None`. Consecutive `T` headings merge too. Build groups using heading boundaries, and test repeated names both with and without an intervening empty trunk.

- **MINOR — The production call is not covered by the empty-trunk case.** [scripts/gen-features-page.py:2277](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/page-coherence-767/scripts/gen-features-page.py:2277) correctly passes `trunks=map_trunks(map_text)`, but removing that argument on an archive copy left all 76 self-tests green. Add a case that runs `main` against a temporary map containing an empty trunk and checks its output, then bind a mutation removing this argument to that case.

The first, middle, last, and sole empty-trunk probes produced a section and zero row through `sections`; a map with no nodes at all is still refused by `main`. `map_trunks` and `parse_features` use the same heading test, including trailing whitespace and `###`; neither treats fences specially. The reordered trunk-head mutation failed the order case, and the `·` header was read correctly by the tally reader and refusal.

The requested gates ran: self-test **76/76**, feature check, sweep-growth check, scoped self-test-count check, and all-manifest anchor resolution (**7,008 entries, zero problems**) passed. Three new mutations were killed by their named cases on an archive copy. Scratch builds reported **433** open rows in both the features tally and backlog page. The full mutation sweep was not run.

## Loosening answers
LOOSENING-CHECK a16511369027: not a loosening
VERDICT: CONVERGED
