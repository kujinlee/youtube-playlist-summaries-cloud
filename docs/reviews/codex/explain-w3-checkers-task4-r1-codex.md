<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — [scripts/check-features.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t4/scripts/check-features.py:852), `_real_cases` — claims F and H**

A legal `done:` line makes the self-test and the required here target fail. In a scratch copy, I added `done: 2026-10-27 03:28 "continue in AFK mode"` to `guard-and-gate-harness`, matching an existing request under that goal. The plain checker exited 0, but the self-test exited 1 because the real-tree case calls `done_problems(_tree(), _never)` and `_never` raises.

The case assumes a temporary property of the live tree is a permanent rule. Make the probe conditional on the tree’s contents: exercise the no-read guard when no node has `done:`, and validate real `done:` entries against the threads file when they exist.

**CX-2 — MAJOR — [scripts/check-features.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t4/scripts/check-features.py:831), `_decorated_row` — claims F and H**

The probe requires the literal prefix `| 381 |`. In a scratch copy, changing that row’s opening to `|  381 |` left the plain checker at exit 0, but the self-test exited 1 with `RAISED StopIteration`. The failure neither identifies `docs/backlog.md` nor explains the assumption. The required here target therefore also rejects an accepted edit.

Find an insertion point from the parsed `## Items` table rather than a particular row’s spelling or number. Report the file and table if no suitable insertion point exists.

**CX-3 — MINOR — [scripts/check-features.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t4/scripts/check-features.py:857), `_real_cases` — claim E**

The new real-tree case says that requests quote retired slugs, but it only checks that `thread_name_problems` returns no problems. I replaced the retired slugs in request lines in a scratch copy; the suite still exited 0 and printed this case as passing.

Either establish that at least one request actually quotes a retired slug before making that claim, or name the case for the narrower check it performs.

## Held

- **A:** The observed suite totals were 155/155 here and 148/148 with seven named NOT RUN in an empty scratch project. Both targeted wave checks reported MET. This does not establish every project configuration.
- **B:** L8 is a justified seventh real-file case: it reads copied repository trees beside the repository’s documents and ADRs. I found no additional real-file reader in the converted paths I traced.
- **C:** `_drive_world` rebinds the six paths used by `main`, restores them and `sys.argv` in `finally`, and supplies its own documents. I found no missed path in the traced calls.
- **D:** All 146 baseline case names remain; the new suite prints 155. The five fixture halves retain their names and the real halves have separate names.
- **E:** The N-F3 name says “a case” and its probe drives one converted case. CX-3 is an overclaim in a different new case.
- **F:** Refuted by CX-1 and CX-2.
- **G:** All seven new mutations and the seven older entries I found naming the converted or split cases produced the exact expected name once in scratch runs.
- **H:** The targeted world and here checks passed on the unchanged tree. CX-1 and CX-2 demonstrate accepted edits for which the here target goes red.
- **I:** Plain and `--goal-tree` output matched the baseline in the tested tree. The specified inventory check excludes `__pycache__`; without `PYTHONDONTWRITEBYTECODE`, Python did create bytecode files in the scratch project’s `scripts/__pycache__`. That behavior predates this change and is excluded by C3(e).
- **J:** The observed suite counts are 146 before and 155 after; the mutation list contains 103 entries, seven more than the prior pin. The growth row records seven times 5.055 seconds, rounded up to 36.
- **K:** The seventh NOT-RUN case is a necessary departure from the plan’s six-name estimate. The real-tree assumptions in CX-1 and CX-2 need revision.

## Not checked

- **A:** Every combination of a foreign feature tree, git state, injected failure and early exception was not run.
- **B–D:** I did not inject every possible fault independently into both halves of all five splits.
- **E:** I could not establish the claimed order of edits and the original red run from the final diff.
- **F:** I did not exhaust all legal edits to ADRs, goal files and backlog placement.
- **G:** I did not run the complete mutation sweep.
- **H:** I did not exhaustively construct every possible counterfeit suite output.
- **I:** I did not inventory every possible file write in every project configuration.
- **J–K:** I did not run the full repository-wide count suite or CI workflow.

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
LOOSENING-CHECK 311a07058152: not a loosening
LOOSENING-CHECK 2e508cc18aa5: not a loosening
LOOSENING-CHECK 409843f60bbc: not a loosening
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
VERDICT: NOT CONVERGED
