<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major — [scripts/gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w3-small-1100/scripts/gen-features-page.py:2304), `_real_tree_cases.counts` — claims A and E.** The matcher searches HTML source after removing tags, without decoding character references. A browser renders `&#8212;` as the em dash in the no-area sentence, but `said` does not recognize it. I inserted ` <span class="note">claims no area &#8212; gaps not counted</span>` after the count for `summarise-a-playlist`, in memory. The full self-test returned **0 with no failed cases**, although both texts appear to a reader in the index and heading. The comment and backlog #1100’s closing sentence consequently overstate what the case holds. Decode HTML text as a browser does before matching, and add a regression probe for character references.

## Held

- **A:** The revised manifest mutation, which adds the literal sentence in a span of another class, failed exactly the named real-tree count case.
- **C:** The comparison requires both extracted lists to equal a singleton expected label, so two empty lists cannot pass; differing counts, severity lists or text choices cannot equal that singleton.
- **D:** The revised mutation’s anchor occurs once, its name describes the edit, and its only reported failure was its named case.

## Not checked

- **A:** I did not run every combination of location, tag, nesting and attribute order. The character-reference counterexample above refutes the general claim.
- **B:** I did not exhaust possible real-tree names, statuses, and `gap_label` outputs.
- **C:** I did not separately run every missing-line, missing-heading and wrong-label variant.
- **D:** I identified the other two manifest entries touching these symbols. My in-memory runs of both raised `ValueError` in a separate self-test before completing, so I did not establish their sweep attribution or whether this fix changed it.
- **E:** The character-reference counterexample refutes the stated guarantee; I did not independently verify every other assertion in the comment and backlog sentence.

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
LOOSENING-CHECK f147366b062d: finding: a sound project without either goal-tree file can pass where master refused the missing threads file
LOOSENING-CHECK d1afff47f247: finding: a sound project without either goal-tree file can pass where master refused the missing answers file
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
