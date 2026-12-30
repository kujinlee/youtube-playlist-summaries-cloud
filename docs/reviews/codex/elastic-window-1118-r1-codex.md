<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — BLOCKER: A stale transcript model can hold compaction past the active model’s limit.**  
[scripts/check-compaction-boundary.py:508](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/elastic-window-1118/scripts/check-compaction-boundary.py:508)

Exact input: `autoCompactWindow=200000`; an active 200,000-token model after a model switch; a fresh parent transcript whose last assistant usage names `claude-opus-5-6`, reports `210000` input tokens, and contains an unfinished `Agent` call; no disabling variable or `agent_id`.

The scratch hook run printed one block decision with a 300,000-token ceiling. The active model in this reproduction is an assumed switched-to model: the payload and transcript do not identify it. The same input under the old ceiling allows compaction because its ceiling is 180,000. Thus the code cannot establish that the transcript model is the model receiving the next call, yet uses it to authorize a hold past 200,000.

There is a related stale-record path at [line 237](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/elastic-window-1118/scripts/check-compaction-boundary.py:237): a later assistant record with `<synthetic>` and no usage leaves the prior Opus model selected. I ran that transcript and got `block-agent` at 210,000 as well.

**Fix:** Only use the larger limit when the active model and its 1M eligibility can be established for the offered compaction. Otherwise retain the conservative ceiling. Treat a later assistant record without a reliable model as unknown rather than retaining an earlier model.

**CX-2 — MAJOR: The new tests do not protect general `[1m]` suffix handling.**  
[scripts/check-compaction-boundary.py:367](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/elastic-window-1118/scripts/check-compaction-boundary.py:367)

I changed this line in a scratch copy from the full suffix match to:

```python
if model == "claude-sonnet-4-5[1m]":
```

All **115/115** self-test cases still passed. With that change, the exact input `claude-opus-4-6[1m]` returns no native limit, although the stated rule gives it 1M. At W=200,000, the hook would allow an offer during work instead of holding it.

**Fix:** Add a case for another suffix-bearing ID whose unsuffixed form is not independently recognized as native 1M, and assert its resulting hold through the hook.

## Held

1. **Model identification:** A cloud-provider spelling and `claude-opus-4-20250514` retained the older limit; a dated eligible Opus ID and `claude-opus-4-6[1m]` received 1M. Setting `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` selected 200,000. A transcript with its only assistant usage cut out of the 8 MB tail failed open. The stale-model counterexample is CX-1.

2. **Errors and bounds:** The required self-test passed **115/115**. A malformed payload and a cut-off transcript allowed compaction; an open stdin returned after about 2.32 seconds with exit 0. The block path printed one decision. On allow paths, the wrapper instead passes through snapshot output, so “prints exactly one decision” is not literally true.

3. **Decisions and grid:** With a known 1M model, active work blocked at 299,999 and allowed at 300,000; idle and no-signal inputs allowed. I compared old and new `ceiling` and `decide` at W=100,000, 180,000, 200,000, 300,000, 900,000 and 1,000,000, using known and unknown models and context values around the ceilings. With no disabling variable, the only ceiling differences were for the known 1M model:
   - W=180,000: 180,000 → 270,000; active offers below 270,000 can now be held.
   - W=200,000: 180,000 → 300,000; active offers below 300,000 can now be held.
   
   At W=100,000 the assumed limit changes but the 150,000 ceiling does not. At W=300,000 and above, both versions choose the same limit and ceiling. Unknown models retain the old values. With the disabling variable set, W=300,000, 900,000 and 1,000,000 instead use a 180,000 ceiling and allow earlier than before.

4. **Subagents:** A scratch offer with `agent_id="aq1"`, W=200,000 and a parent Opus transcript allowed at 210,000 under the older rule. `compaction-state.py` records observed subagent PreCompact payloads carrying `agent_id` and the parent transcript path. It also explicitly says the main agent’s own PreCompact payload was **not observed**; that evidence does not establish that no main-session offer ever carries `agent_id`.

5. **Mutations:** All 15 new listed mutations were applied separately in a scratch copy. Each exited red through its listed expected case name. CX-2 is an additional change that no case noticed. Changing the Fable threshold from `(0, 0)` to `(5, 2)` also left all 115 cases green.

6. **Documentation:** The W=200,000 and no-headroom calculations match the tested decisions when the selected limit is reliable. The assertion that the ceiling is bounded by the real model’s limit does not hold for CX-1. The changed optimization-register row’s “nor 90% of the model’s limit” has the same limitation. The documented model list and the owner’s chosen thresholds were treated as decided, as requested.

## Not checked

1. I simulated the switched-model state; I did not run a live Claude Code model switch. The hook input itself contains no active-model field in that reproduction.
2. The tests do not prove fail-open behavior or timing for **every** possible error or blocking filesystem operation.
3. The grid samples the requested settings and boundary contexts; it is not an exhaustive test of every integer input.
4. Main-agent PreCompact payloads were not measured during this review.
5. The mutation runs checked each listed expected case name, not every conceivable mutation.
6. Historical measurement counts and vendor documentation were not independently remeasured or fetched; network access was prohibited.

The scratch folder was deleted and no tracked file was changed.

## Loosening answers
LOOSENING-CHECK 55c187907d99: finding: the branch permits a hold using a stale 1M transcript model where master applied the 200,000 limit
LOOSENING-CHECK 4ceb81340488: finding: the branch permits a hold using a stale 1M transcript model where master applied the 200,000 limit
LOOSENING-CHECK 40cbc1126a0d: not a loosening
LOOSENING-CHECK e6a991a5452f: finding: the branch can block an active offer below 300,000 that master allowed under its 180,000 ceiling
VERDICT: NOT CONVERGED
