<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX3-1 — BLOCKER**  
[scripts/gen-features-page.py:2304](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t5/scripts/gen-features-page.py:2304), `_real_tree_cases.counts`

**Claim B:** An ordinary backlog edit cannot make this case red when the page is correct.

The case expects the “claims no area” sentence whenever a node neither claims nor inherits an area. The renderer also considers whether the node has a backlog band: an `epic:` link can place a row under such a node, in which case it correctly displays a count.

In a temporary copy, I changed the existing, closed row #75’s parent from `epic: status-visibility` to `epic: cloud-sync`. `check-features.py` passed, but the page suite returned 1: the count case reported `(True, ['cloud-sync'], None, [])`. The separate literal no-area case also failed. The suite finished at 130/132. The new G7 check itself returned `None`.

**Fix:** Make the count case account for a nonempty band when determining whether the sentence is expected. Also update the separate no-area expectation so a valid `epic:` assignment does not require a test edit. This mismatch predates the round 2 fold, but it refutes the stated claim for the changed case.

## Held

- **A:** In an isolated copy, dropping long real rows from the band alone, the counts alone, and both made the named case fail. The combined omission reported 383 counted against 594 open rows. The stated same-severity swap bound remains.
- **C:** Here the unchanged suite passed 132/132. In the copied project without the source marker, it returned 4, reported four named cases NOT RUN, and passed 128/128. The real-tree guard returns before their rendering.
- **D:** The comment describes the added aggregate comparison. `check-plan-code.py` requires the named expected case to fail and permits additional failed cases. Spec C1 explicitly asks for a plain checker run with neither goal-tree file.

## Not checked

- **A:** The fault injections do not prove detection of every possible combination of omissions and compensating rendering faults.
- **B:** I did not exhaust every listed backlog and feature-tree edit, clock state, ordering, or network condition. CX3-1 is a concrete counterexample.
- **C:** I tested one copied foreign-project setup, not every possible project layout.
- **D:** I inspected the cited harness and specification paths; I did not run mutation mode.

## Loosening answers
LOOSENING-CHECK 96de42ed1f4b: not a loosening
LOOSENING-CHECK f147366b062d: finding: a plain run can pass with neither goal-tree file where master refused to read the missing threads file
LOOSENING-CHECK d1afff47f247: finding: a plain run can pass with neither goal-tree file where master refused to read the missing answers file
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
