<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX4-1 — BLOCKER: A synthetic model notice can raise the ceiling past a known model’s limit.**  
[scripts/check-compaction-boundary.py:224](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/elastic-window-1118/scripts/check-compaction-boundary.py:224)

With `autoCompactWindow=300000`, an active plan, a 250,000-token assistant reply naming `claude-haiku-4-5`, followed by an `attachment` of type `model` whose `identity.modelId` is `"<synthetic>"`, the scratch evaluation returned `block-plan`, with `limit=1000000` and `ceiling=450000`. Before the notice, it returned `allow-ceiling`, with `limit=200000`.

The notice replaces the known model with `<synthetic>`, which then receives the setting-based guess. The requested rule says a row whose model is `<synthetic>` gives nothing, so the 200k model should remain in effect. This can hold the session past that model’s limit outside the stated switch bound.

Fix: reject `<synthetic>` as a model given by a notice, and add an end-to-end case at a setting where the fallback has headroom.

**CX4-2 — MAJOR: A synthetic assistant row can change an idle decision.**  
[scripts/check-compaction-boundary.py:256](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/elastic-window-1118/scripts/check-compaction-boundary.py:256)

At `W=300000`, with an active plan and a 250,000-token `claude-opus-5-6` reply timestamped 400 seconds before the offer, scratch evaluation returned `allow-idle`. Adding a zero-usage `<synthetic>` assistant row timestamped five seconds before the offer changed the result to `block-plan`; the logged size stayed 250,000.

The row updates `last_at` before `row_gives` ignores its size and model. This contradicts claim 1 that a quiet-turn end or failed call after a real reply changes neither the decision nor the logged size.

Fix: prevent these synthetic rows from refreshing activity for the idle decision, and cover both quiet-turn and failed-call shapes across the idle threshold.

**CX4-3 — MAJOR: The cases do not detect loss of the assistant-row guard.**  
[scripts/check-compaction-boundary.py:222](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/elastic-window-1118/scripts/check-compaction-boundary.py:222)

In a scratch copy, removing only `d.get("type") == "assistant" and` from the reply condition left the self-test green: **120/120 passed**.

The loss matters. With `W=300000`, an active plan, a 250,000-token reply naming `claude-haiku-4-5`, followed by a `user` row whose `message` contains `model: "claude-opus-5-6"` and `usage: {"input_tokens": 250000}`, the unmodified code returned `allow-ceiling`; the mutated code returned `block-plan`. A non-reply must give neither size nor model.

Fix: add a case with a non-assistant row carrying reply-shaped `message.model` and `message.usage`, and assert that it changes neither the size nor the model.

## Held

1. The required self-test ran and passed **120/120**. Its synthetic cases verify the ordinary quiet-turn and failed-call size and ceiling behavior. The idle-threshold counterexample is CX4-2.
2. An independent seeded comparison ran 20,000 random row sequences, including replies, notices, synthetic rows, sidechains and compaction marks. It found 2,605 mismatches, attributable to the synthetic-notice rule in CX4-1. A separate cut-first-line check discarded the partial line without marking the retained rows malformed.
3. The current files matched every notice to its next real reply: **697/697**, with no unmatched notices. IDs were `claude-opus-5-5` **413** and `claude-opus-5-6` **284**. All notices had `attachment.type`, `attachment.identity.modelId`, and the same attachment and identity key shapes; their top-level shapes differed by optional metadata keys. The design’s 695 count is a measurement from an earlier point in time.
4. Forty scratch `--hook` runs varied types in the attachment, identity, ID, usage and model. All exited zero and produced one output line; two malformed usages failed open. This is evidence for those inputs, not every possible error.
5. A 960-combination scratch comparison against `ba4ff6737` covered the six requested settings, eight sizes, four models and five row orders. Differences appeared in the notice, synthetic and switch orders; CX4-1 and CX4-2 qualify the claimed behavior.
6. Each of the five new manifest mutations went red through its named expected case. CX4-3 refutes the broader coverage claim.
7. The changed description that a `<synthetic>` row gives nothing is contradicted for a model notice by CX4-1.

## Not checked

1. The synthetic-row decision claim was not exhaustive across every activity and signal combination.
2. Random testing does not prove all row orders; cut-line behavior received one separate check.
3. The historical claim was counted from the files present now; the earlier 695-file-state measurement was not independently reconstructed.
4. Fail-open behavior was sampled, not proven for every error or arbitrary snapshot output.
5. The grid did not exhaust all settings, sizes, models or row orders, nor classify every difference individually.
6. I did not establish that every removed case covered nothing still present, or exhaust all possible changes to new lines.
7. I did not independently remeasure every historical assertion in the changed docstring and backlog row.

## Loosening answers
LOOSENING-CHECK 55c187907d99: finding: at W 200000 with a 1M model and active work, the branch holds a 250000-token offer that master allowed
LOOSENING-CHECK 4ceb81340488: finding: at W 200000 with a 1M model and active work, the branch holds a 250000-token offer that master allowed
LOOSENING-CHECK a5ea42990009: finding: after a 1M reply and a synthetic row, the branch can hold a 250000-token offer that master allowed at W 200000
LOOSENING-CHECK 40cbc1126a0d: finding: at W 200000 with a 1M model and active work, the branch raises the ceiling and holds a 250000-token offer that master allowed
LOOSENING-CHECK e6a991a5452f: finding: at W 200000 with a 1M model and active work, the branch holds a 250000-token offer that master allowed
VERDICT: NOT CONVERGED
