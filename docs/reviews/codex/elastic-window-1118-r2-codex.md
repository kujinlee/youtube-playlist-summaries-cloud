<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX2-1 — BLOCKER — A usage row without a model restores the stale 1M limit.**  
[scripts/check-compaction-boundary.py:248](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/elastic-window-1118/scripts/check-compaction-boundary.py:248)

Input: with `autoCompactWindow=200000` and an armed plan, a fresh assistant row naming `claude-opus-5-6` at 250,000 tokens, followed by a user row beginning `<command-name>/model</command-name>`, followed by an assistant row with `usage: {"input_tokens": 250000}` and no `model`.

The switch is recorded, but the final row clears `switched` while retaining the old model. The decision is `block-plan` with a 1M limit. The same happens if the final model is an empty string or an empty list. An absent model should use the older setting-based guess; at this setting that permits compaction. If the switch was to a 200k model, the session is held past its limit despite the recorded switch.

Evidence: I ran the sequence through `evaluate` in a scratch project. It returned `block-plan`, `model=claude-opus-5-6`, `switched=False`, and `limit=1000000`; a final row naming `claude-haiku-4-5` returned `allow-ceiling`.

Fix: when an assistant usage arrives, replace the retained model with that row’s model, including an absent or invalid value, before clearing the switch note. Add a case for a usage row without a model following a switch. This also corrects row 1118’s statement that the limit remains 200,000 until a reply names the new model.

**CX2-2 — MAJOR — The cases do not protect system-form command rows.**  
[scripts/check-compaction-boundary.py:241](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/elastic-window-1118/scripts/check-compaction-boundary.py:241)

Input: an assistant usage on `claude-opus-5-6` at 250,000 tokens, followed by a system row whose `content` starts `<command-name>/model</command-name>`, with a plan armed and `autoCompactWindow=200000`.

The current code returns `allow-ceiling`, as required. In a scratch copy, I changed only the predicate so system rows recognize the confirmation prefix but not the command prefix. The mutated hook returned `block-plan` for that input, yet its self-test still passed **120/120**. The existing system-row case exercises only the confirmation prefix.

Fix: add a case for the system-form command row, so losing either prefix for either supported row type makes the suite fail.

## Held

1. The recorded command row, confirmation row, both together, and those rows with intervening user activity each produced the 200k limit. A subsequent named 1M usage restored the hold. CX2-1 identifies an unhandled subsequent usage.
2. Other local commands, a quotation, a tool result, a teammate message, and a background notice did not set the note in the probes. A list of text blocks and leading whitespace also did not set it. A cut first line was discarded while a complete subsequent switch row was detected.
3. The required self-test ran and passed **120/120**. Tested odd values for model, content, `agent_id`, and `agent_type` did not raise in `evaluate`.
4. The baseline grid covered the six requested settings, 12 context sizes, and five named, unknown, synthetic, or absent model inputs. Its observed differences were consistent with the known-200k rule. The switch-specific probes are covered above.
5. All seven listed new mutations failed through their exact expected case names. CX2-2 shows an additional consequential mutation that passed.
6. The changed descriptions of the switch rule are affected by CX2-1. The tested no-headroom and known-model behavior matched the remaining changed claims.

## Not checked

- I did not establish that every possible error fails open or that every possible output contains exactly one decision; the self-test and odd-type probes cover examples, not all errors.
- I did not inspect real transcript rows or verify that list-form or whitespace-prefixed content occurs as a recorded switch. The implementation recognizes the two recorded prefixes only at the start of a string.
- The finite grid and mutation probes do not establish that every possible input or every possible change to a new line has been covered.
- No network access was used to recheck vendor documentation or historical measurements. The scratch files were deleted; no tracked file was changed.

## Loosening answers
LOOSENING-CHECK 55c187907d99: finding: at W 300000 with a known 200k model and an active plan, the branch allows compaction that master blocked
LOOSENING-CHECK 4ceb81340488: finding: at W 300000 with a known 200k model and an active plan, the branch allows compaction that master blocked
LOOSENING-CHECK dbb357d3a56c: not a loosening
LOOSENING-CHECK a5ea42990009: not a loosening
LOOSENING-CHECK 2eca4f923b67: not a loosening
LOOSENING-CHECK 40cbc1126a0d: not a loosening
LOOSENING-CHECK e6a991a5452f: finding: at W 300000 with a known 200k model and an active plan, the branch allows compaction that master blocked
VERDICT: NOT CONVERGED
