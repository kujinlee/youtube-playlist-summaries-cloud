<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR** — [gen-features-page.py:2304](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w3-small-1100/scripts/gen-features-page.py:2304), `_real_tree_cases.counts`. **Claims B and G.** The case misses extra gap text unless it is inside a span whose class starts with `gaps`. I wrapped `gaps_html` in memory so that `summarise-a-playlist` also rendered `<span class="other">claims no area — gaps not counted</span>` after its correct count. Both its index line and heading then displayed the contradictory sentence, but `counts` passed and the full self-test passed **132/132**. This meets #1100’s stated failure condition despite its closing sentence. Compare the visible text of each complete index line and heading against the expected content, including text outside `gaps` spans, and add a mutation for the alternate-class or bare-text form.

## Held

- **A:** The diff changes the generator and feature checker only inside self-tests. The wave checker’s allocator change is also inside its self-test.
- **B, remaining checks:** A missing index line or heading produces an empty match and fails against the required one-element list; two empty `said` results cannot pass. The new equality retains the old containment requirement for the expected text.
- **C:** Removing the band clause made the named fixture case fail: it received the no-area sentence instead of `0 gaps`. The fixture supplies a closed backlog item directly; it tests the predicate’s treatment of a placed row.
- **D:** Removing `branch = []` made the named case fail with `d` parented to `a`; the suite reported 156/157.
- **E:** `free` is added to `handed` before the pool starts. The pool has joined before `repeated` runs, so its neighbours cannot alter that result or hold the lock during its check. The unmodified acceptance-case group passed; removing the bound produced the named failure after 101 calls, with the lock free.
- **F:** Each new edit’s old text occurs exactly once. All four mutations produced the named failure with an exact `expect` match in targeted runs; their edits correspond to their names.
- **G, remaining checks:** Manifest lengths are 139, 112 and 348, matching the pins. The wave-3 suite lists total their written counts, including 157 for the feature checker. The growth row rounds 59.055 seconds to 60. The #1101 and #1102 closing sentences match the checked behavior.
- **H:** The architecture review chose to inspect only `gaps` spans. That choice leaves the visible-text hole in CX-1; the real-tree check needs a broader comparison to satisfy #1100.

## Not checked

- The complete mutation sweep and full `check-explain-waves.py --self-test` were not run. The wave mutation was exercised through its acceptance-case group.
- Missing-node and empty-list behavior was assessed from the comparison and lookup code, not by separate mutations.
- No network, GitHub action, or workflow was used. Temporary probes were deleted.

## Loosening answers
LOOSENING-CHECK 3d338578ae83: not a loosening
LOOSENING-CHECK 79fec6ba784c: not a loosening
LOOSENING-CHECK 90c3fda8e456: not a loosening
LOOSENING-CHECK efc269781c29: not a loosening
LOOSENING-CHECK 8eae342e57cd: not a loosening
LOOSENING-CHECK 79e095a997f9: not a loosening
LOOSENING-CHECK 15a158b15b6d: not a loosening
LOOSENING-CHECK af2a3e72d5a5: not a loosening
LOOSENING-CHECK a1abffa19779: not a loosening
LOOSENING-CHECK bf39f0dbc64c: not a loosening
LOOSENING-CHECK 74d196275a97: not a loosening
LOOSENING-CHECK 8ca35b887619: not a loosening
LOOSENING-CHECK e35eeddf9867: not a loosening
LOOSENING-CHECK fdce4453735d: not a loosening
LOOSENING-CHECK 96de42ed1f4b: not a loosening
LOOSENING-CHECK 771d4701bbb0: not a loosening
LOOSENING-CHECK 2387b45deafa: not a loosening
LOOSENING-CHECK 311a07058152: not a loosening
LOOSENING-CHECK 2e508cc18aa5: not a loosening
LOOSENING-CHECK 80d4df3a2f8d: not a loosening
LOOSENING-CHECK 409843f60bbc: not a loosening
LOOSENING-CHECK e4e14d8702b2: not a loosening
LOOSENING-CHECK 0b0101390dd4: not a loosening
LOOSENING-CHECK 6ee6a327c709: not a loosening
LOOSENING-CHECK 8b86d2d9da40: not a loosening
LOOSENING-CHECK 1dc6e0473b2f: not a loosening
LOOSENING-CHECK f147366b062d: not a loosening
LOOSENING-CHECK d1afff47f247: not a loosening
LOOSENING-CHECK 644986bc2d5a: not a loosening
LOOSENING-CHECK 8e19d84aedca: not a loosening
LOOSENING-CHECK ffb035de8d42: not a loosening
LOOSENING-CHECK b6c18952eba4: not a loosening
LOOSENING-CHECK 67adc62d1d92: not a loosening
LOOSENING-CHECK 4466cfa6e448: not a loosening
LOOSENING-CHECK ab0473a089cf: not a loosening
LOOSENING-CHECK 3e224a28fe50: not a loosening
LOOSENING-CHECK f471f18f700b: not a loosening
LOOSENING-CHECK ed212f61b52c: not a loosening
LOOSENING-CHECK 02587e893496: not a loosening
LOOSENING-CHECK af8d72b26d89: not a loosening
LOOSENING-CHECK 7c0a8f68a6b5: not a loosening
LOOSENING-CHECK 37d43ece1936: not a loosening
LOOSENING-CHECK bf9bb10420c4: not a loosening
LOOSENING-CHECK 1ab651746bfc: not a loosening
LOOSENING-CHECK c0c8a2255748: not a loosening
LOOSENING-CHECK d3115f672106: not a loosening
LOOSENING-CHECK 628fe93ae36e: not a loosening
LOOSENING-CHECK fc474937fe6e: not a loosening
LOOSENING-CHECK eccaf3e011d4: not a loosening
LOOSENING-CHECK 2306f267b8e8: not a loosening
LOOSENING-CHECK 4227665da5cb: not a loosening
LOOSENING-CHECK 7d9f6a6618e2: not a loosening
LOOSENING-CHECK 1336fd5b965a: not a loosening
LOOSENING-CHECK 442126c34938: not a loosening
LOOSENING-CHECK 90f340196a59: not a loosening
LOOSENING-CHECK 0a8820552a3f: not a loosening
LOOSENING-CHECK ebbc3ab643ca: not a loosening
LOOSENING-CHECK 49d521cac611: not a loosening
LOOSENING-CHECK 998b4a5ad234: not a loosening
LOOSENING-CHECK 817270d89cb2: not a loosening
LOOSENING-CHECK 2e894e5fadb3: not a loosening
LOOSENING-CHECK edda9e51b13e: not a loosening
LOOSENING-CHECK 8a88a2b02fc2: not a loosening
LOOSENING-CHECK 9bcd9460471c: not a loosening
LOOSENING-CHECK b0c183b9a3bb: not a loosening
LOOSENING-CHECK 1dc528c6fdaf: not a loosening
VERDICT: NOT CONVERGED
