<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX5-1 — Major**  
File and symbol: [scripts/gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t5/scripts/gen-features-page.py:2303), `_real_tree_cases.counts`

Claim C says removing the rendered page from `no_area` lost nothing, and the comment above `counts` says the sentence appears instead of a count.

A page can show **both** for a node that claims an area and still pass the suite. I changed `gaps_html` in memory to append `<span class="gaps none">claims no area — gaps not counted</span>` after the normal count for `summarise-a-playlist`. The full suite returned **132/132, exit 0**. `counts` accepts the expected count as a substring, while the new `no_area` never reads the extra sentence. The previous `no_area` would have included that slug from the index and failed its literal comparison.

Fix: check the rendered summary’s complete meaning, including that the sentence is absent wherever a count belongs, and add a case that supplies both outputs.

## Held

- **A:** With readable inputs, `no_area` uses node areas and ancestry, not backlog rows. Moving row 75 to `cloud-sync` left all four real-tree cases green.
- **B:** Giving `cloud-sync` an area made `no_area` red both with row 75 placed there and without it. Adding a node with no claimed or inherited area also made it red.
- **C:** Forcing `claims_no_area` always true or always false made `counts` red. Breaking the ancestor walk made `no_area` red. The additional `gaps_html` fault in CX5-1 refutes the broader claim.
- **D:** The tree-only description and the measured outcomes I repeated held. The `counts` comment’s “instead of” assertion is not enforced, as CX5-1 shows.

## Not checked

- **A:** I did not enumerate every possible backlog edit. The case setup reads the backlog before invoking `no_area`, so an unreadable backlog fails the cases rather than producing a tree-only answer.
- **B:** I did not separately run the added-node probe with a row placed under that new node.
- **C:** I did not enumerate every possible fault in the three functions.
- **D:** I did not independently repeat every measurement in the ruling, including its complete staged-copy suite runs.

## Loosening answers
LOOSENING-CHECK 96de42ed1f4b: not a loosening
LOOSENING-CHECK f147366b062d: finding: a plain run with neither goal-tree file and no done reference can pass instead of refusing the missing threads file
LOOSENING-CHECK d1afff47f247: finding: a plain run with neither goal-tree file and no done reference can pass instead of refusing the missing answers file
LOOSENING-CHECK 644986bc2d5a: not a loosening
LOOSENING-CHECK 8e19d84aedca: not a loosening
LOOSENING-CHECK ffb035de8d42: not a loosening
LOOSENING-CHECK b6c18952eba4: not a loosening
LOOSENING-CHECK 67adc62d1d92: not a loosening
LOOSENING-CHECK 4466cfa6e448: not a loosening
LOOSENING-CHECK ab0473a089cf: not a loosening
LOOSENING-CHECK c0c8a2255748: not a loosening
LOOSENING-CHECK d3115f672106: not a loosening
LOOSENING-CHECK b0c183b9a3bb: not a loosening
LOOSENING-CHECK 1dc528c6fdaf: not a loosening
VERDICT: NOT CONVERGED
