<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — MAJOR — [scripts/check-features.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t4/scripts/check-features.py:841), `_first_item` and `_decorated_row`**

Claims B and C say the probe is placed in the first row of `## Items` and that the real-file case catches a decorated row accepted there. `_first_item` instead searches the entire file for the first line with the same **number** as the parsed Items row.

In a scratch copy, I put a valid `## Found` table before `## Items`, copying the first Items row, number 31, into it. Both checker commands accepted the resulting backlog and the unmodified suite printed `156/156`. `_first_item` selected the Found row before `## Items`. With a simulated `backlog_areas` fault that drops the decorated-row problem only when the probe is in Items, the new real-file case passed. The case at `40b7ea813` inserted after row 381 in Items and failed under the same fault.

Return the actual source position of the parsed Items row, rather than matching its number globally. Add a fixture with the same number in a preceding table and distinct row contents, and check the position as well as the returned text.

**CX2-2 — MINOR — [scripts/check-features.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t4/scripts/check-features.py:1694), ADR-case comment**

Claim G says comments do not say more than the code establishes. The comment says no project numbers its ADRs as high as 9101 and 9102. Other projects can contain those numbers. The three-way test can still distinguish the folder when both numbers exist outside it, because its third run omits 9102 from the built folder.

The comment was added after `40b7ea813`. Replace the claim about all projects with an explanation of why the three outcomes distinguish the folders.

**CX2-3 — MINOR — [scripts/mutations/check-features.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t4/scripts/mutations/check-features.json), heading-count mutation**

Claim F says each new mutation dies by exactly its named case. All seven mutations failed their named case in the scratch run, but the mutation that counts only `### ` headings failed two cases: the named grammar case **and** the real-tree slugless case, yielding `154/156`. This mutation did not exist at `40b7ea813`.

If exclusive attribution is required, narrow the mutation so only its named case fails. Otherwise, state the contract as requiring the named case to fail, without exclusive attribution.

## Held

- **A:** The duplicate-number edit above passed both checker commands and left the self-test green. I did not find an accepted edit that turned it red.
- **B:** The duplicate-number counterexample refutes the decorated-row guarantee; see CX2-1. The seven listed mutations all failed their named cases.
- **C:** Refuted by CX2-1.
- **D:** Removing the early `done_problems` return made `G9: no done line needs no threads file` fail with `AssertionError`.
- **E:** The listed ADR-directory mutation failed the named ADR case. Inspection supports the three-outcome distinction even if the outside project has both numbers.
- **F:** The suite printed `156/156`. With the source marker removed in the scratch copy, it printed `150/150`, six NOT RUN lines, and exited 4. All seven new mutations failed their named case; the exclusivity claim is refuted by CX2-3.
- **G:** Refuted by CX2-1 and CX2-2.

## Not checked

- **A:** The space of accepted single and combined edits is not exhausted.
- **B:** I did not exhaust possible faults in either reader.
- **C:** I did not prove behavior for every malformed table or every exception the page parser can raise.
- **D:** No further mutation variants were tried.
- **E:** I did not execute the ADR mutation against every possible project content or environmental failure.
- **F:** I did not independently audit every list entry, index, expected count, or the recorded growth runtime.
- **G:** I did not audit every unchanged name and comment.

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
LOOSENING-CHECK f147366b062d: finding: the plain checker accepts a sound project with both goal-tree files absent, which master refused
LOOSENING-CHECK d1afff47f247: finding: the plain checker accepts a sound project with both goal-tree files absent, which master refused
LOOSENING-CHECK 644986bc2d5a: not a loosening
LOOSENING-CHECK 8e19d84aedca: not a loosening
LOOSENING-CHECK ffb035de8d42: not a loosening
LOOSENING-CHECK b6c18952eba4: not a loosening
LOOSENING-CHECK 67adc62d1d92: not a loosening
LOOSENING-CHECK 4466cfa6e448: not a loosening
LOOSENING-CHECK ab0473a089cf: not a loosening
LOOSENING-CHECK 3e224a28fe50: not a loosening
LOOSENING-CHECK f471f18f700b: finding: a backlog without the exact row spelling `| 381 |` can pass the self-test, which master stopped
LOOSENING-CHECK ed212f61b52c: finding: with a duplicate number before Items, the real case can pass a gate fault that accepts the decorated row in Items
LOOSENING-CHECK 02587e893496: finding: with a duplicate number before Items, the real case can pass a gate fault that accepts the decorated row in Items
LOOSENING-CHECK af8d72b26d89: finding: with a duplicate number before Items, the real case can pass a gate fault that accepts the decorated row in Items
LOOSENING-CHECK 7c0a8f68a6b5: finding: with a duplicate number before Items, the real case can pass a gate fault that accepts the decorated row in Items
LOOSENING-CHECK 37d43ece1936: not a loosening
LOOSENING-CHECK bf9bb10420c4: not a loosening
LOOSENING-CHECK 1ab651746bfc: not a loosening
LOOSENING-CHECK c0c8a2255748: not a loosening
LOOSENING-CHECK d3115f672106: not a loosening
VERDICT: NOT CONVERGED
