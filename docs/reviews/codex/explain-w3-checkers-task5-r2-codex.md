<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — MAJOR — [scripts/gen-features-page.py:2302](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t5/scripts/gen-features-page.py:2302), `counts` — claim A.** The new comparison can miss real rows omitted from the rendered page. In an isolated copy, I filtered backlog labels longer than 150 characters from both `render_fragments` and `open_gaps`. The real fragments contained 369 such labels, yet the suite passed **132/132** both at this branch and at `c8cd3d62b`. The heading, index and band agree with one another after the same omission, so `gap_disagreements` does not establish that the band contains the rows collected from the backlog. Fix by comparing rendered row identities against an independently derived set of expected real rows.

**CX2-2 — MINOR — [scripts/gen-features-page.py:2308](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t5/scripts/gen-features-page.py:2308), `counts` — claim B.** The new call uses `render(nodes, frag)` without a fixed build time. `render` calls `datetime.now()`. When I substituted a clock whose `now()` raises `OSError`, `_real_tree_cases` raised that error outside its case result, even though the page’s row counts had not been found incorrect. Pass a fixed `built_at` value for this comparison.

**CX2-3 — MINOR — [scripts/mutations/gen-features-page.json:1483](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t5/scripts/mutations/gen-features-page.json:1483), ADR-folder mutation — claim E.** The new name describes the edit, but the mutation does not die by exactly its named case. Applying it in an isolated copy with the repository documents present produced **130/132**: both `collect: ADRs come from the node's adrs` and the named cut-N ADR case failed. Adjust the expected attribution or the probe so the stated attribution matches the observed failures.

**CX2-4 — MINOR — [scripts/check-features.py:698](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t5/scripts/check-features.py:698), `main` — flagged failure paths.** A plain run now permits a sound feature tree with neither goal-tree file, provided no `done:` row requires the threads file. Master attempted both reads and returned NOT RUN for missing files. This is the branch’s explicit no-goal-tree behavior; `--goal-tree` retains the strict requirement. If master’s refusal is required for plain runs, restore unconditional reads or require `--goal-tree` at the relevant caller.

## Held

- **A:** The unchanged suite passed 132/132 here. The omission probe above refutes the broader claim.
- **B:** The normal suite passed; the clock dependency above refutes the stated independence.
- **C:** In an isolated project with no repository documents, the suite named all four real-tree cases NOT RUN and ended 128/128, with four NOT RUN. The real-tree branch returns before rendering there.
- **D:** Inspection found no other case passing real row text to the card renderer.
- **E:** The renamed mutation describes its edit. A search found no use of the old name in `scripts/` or outside review records in `docs/`.
- **F:** The CI step has the 15-minute cap and comment, and its required list matches `WAVE3_REQUIRED`. Both merged logs contain every parent line as a multiset. Anchor validation and sweep-growth validation passed; the spend-log self-test passed 44/44.

## Not checked

- **A:** I did not separately run duplicate-row and lost-glyph fault probes.
- **B:** I did not exhaustively test ordinary backlog or feature-map edits, ordering, or every external dependency.
- **C:** I did not test every possible foreign project.
- **D:** This conclusion is from inspection rather than an instrumented call trace.
- **E:** I did not run the full mutation sweep.
- **F:** I did not verify parent-line ordering in the merged logs. The requested bare `check-spend-log.py` command exits with a usage error because `--wave` is required; a wave-specific run could not inspect its transcript folder under the isolated HOME, so full spend-log validation remains NOT RUN.

## Loosening answers
LOOSENING-CHECK 96de42ed1f4b: not a loosening
LOOSENING-CHECK f147366b062d: finding: a plain run can pass with neither goal-tree file where master returned NOT RUN
LOOSENING-CHECK d1afff47f247: finding: a plain run can pass with neither goal-tree file where master returned NOT RUN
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
