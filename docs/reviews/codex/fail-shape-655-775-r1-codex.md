<!-- codex-review: model=gpt-6.1-terra -->

**Findings**

- **Medium — the new regression case can itself become unattributable when it fails.** [scripts/peer-sites.py:814](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fail-shape-655-775/scripts/peer-sites.py:814) names the case with `: got `, and its observed value can contain that delimiter too. Removing the message rewrite on a copy makes the case fail, but the real parser reads its name as `…even when the name has a colon and the message carries ': got ': got "a: b`, rather than the case name. The test detects the defect in the suite’s exit status, but a mutation expecting that case cannot attribute it.

- **Low — the copied parser rule can drift without a direct equivalence check.** [scripts/peer-sites.py:810](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fail-shape-655-775/scripts/peer-sites.py:810) reproduces the extraction expression for a single valid failure line, but omits the real parser’s line selection and splitting. The manifest mutation exercises the real consumer for one ordinary exception; it does not compare the two rules or cover the delimiter example end to end.

- **Low — other suites have the same message-delimiter attribution defect.** A raised exception containing `: got ` puts a later delimiter in the printed value, so the parser includes part of the runtime message in the case name. Sites found are [recall-llm.py:1337](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fail-shape-655-775/scripts/recall-llm.py:1337), [recall-llm.py:1359](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fail-shape-655-775/scripts/recall-llm.py:1359), [recall-llm.py:1366](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fail-shape-655-775/scripts/recall-llm.py:1366), [check-test-counts.py:374](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fail-shape-655-775/scripts/check-test-counts.py:374), [check-stalled-work.py:1152](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fail-shape-655-775/scripts/check-stalled-work.py:1152), [check-memory-link.py:99](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fail-shape-655-775/scripts/check-memory-link.py:99), [check-plan-leak.py:643](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fail-shape-655-775/scripts/check-plan-leak.py:643), and [explainer-serve.py:7483](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fail-shape-655-775/scripts/explainer-serve.py:7483). In addition, [check-memory-link.py:156](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fail-shape-655-775/scripts/check-memory-link.py:156) uses `: got ` across two literals, so it is attributable for ordinary messages but has the same delimiter problem.

**Refutation results**

1. The new raising reporter round-trips names containing colons, ` — `, and `: got `, including with quoted, multiline messages containing `: got `. It does **not** round-trip names with leading or trailing whitespace, which the parser strips, or names containing a newline, which it splits. I found no live peer-sites case name with those shapes. The live case at line 814 does contain `: got `; its *raising* reporter handles that name, while its ordinary failed-value report has the separate defect above.

2. The literal matches the real extraction expression for one correctly prefixed line, but is not the whole parser. The mutation provides partial end-to-end coverage, not a drift check.

3. On a copy, the new mutation made three cases red: `unparseable source yields no containers`, `…and no advice`, and `…and it REFUSES rather than raising — the ratchetable form`. The expected first case is attributed because of the new reporter. With the old reporter it still fails, but its parsed name includes ` — SyntaxError: invalid syntax (<unknown>, line 1)`, so the manifest expectation would not match.

4. The documentation matches the implementation: it reads green artifacts, uses a 36-hour threshold, and does not use a red run to update that timestamp. A green marker 40 hours old therefore yields `STALE` even after a red run; this conclusion follows from the marker reader and status function, rather than a separate live GitHub run.

5. The other reporter sites are listed in the finding above. Name-only first lines in `check-rc-contract.py` and `check-surface-recall.py` remain attributable despite printing exception details on the next line.

6. Removing the `: got ` rewrite on a copy made the new colon/message case fail, with the attribution limitation described above.

| Requested gate | rc | Result |
|---|---:|---|
| `peer-sites.py --self-test` | 0 | 75/75 passed |
| `check-selftest-counts.py --only scripts/peer-sites.py` | 0 | Passed |
| `check-plan-code.py --mutate . --only scripts/peer-sites.py` | 0 | 26 killed, 26 attributed |
| `check-docs.py` | 0 | Passed; existing budget warning |
| `check-reference-namespace.py` | 0 | Passed |

**NOT RUN:** Full mutation sweep; a live scheduled red sweep and GitHub marker lookup. The requested diagnostic slice and the local copy experiments were run. The worktree remained unchanged.

## Loosening answers
LOOSENING-CHECK f47960acf156: not a loosening
VERDICT: NOT CONVERGED
