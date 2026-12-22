<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**CX-1 — HIGH — A closed backlog row silently reads done when the ledger is unread.** [scripts/goal-tree.py:1707](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/goal-tree-true-status-s2/scripts/goal-tree.py:1707)

With `errors["ledger"] = "LEDGER WENT AWAY"`, an empty ledger, and backlog #12 marked closed, `derive_thread` returns `state="merged"` with the detail `backlog #12 ✅ in its Status cell · no merge subject names it as a row`. It says neither NOT READ nor the reason. A readable, live ledger entry naming that row would instead make the thread in flight. Both text and HTML consume this derived thread, so the ledger/row-thread pair still fails Task 7.

**Fold-caused:** The silent path existed before the fold, but the round-one fix excludes `merged` from its warning even when that state came from the ledger-dependent Status-cell path. The ruling that the ledger cannot change a merged thread is therefore too broad.

**Fix:** Include the Status-cell-derived merged state in the ledger warning, and exercise that case in both renderers.

**CX-2 — MEDIUM — The identity walk misses an indirect alias write.** [scripts/goal-tree.py:7738](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/goal-tree-true-status-s2/scripts/goal-tree.py:7738)

In a `git archive` copy, inserting the following into `collect` writes an unlisted error key without a function call:

```python
_e = (errors,)
_e[0]["newkey"] = "x"
```

The row-3 identity case remains green: `held(n.value)` does not recognize the tuple as an alias, and the later target is rooted at `_e`. Other self-tests fail from the downstream extra error, but the identity gate itself neither resolves nor refuses the write. The walk also does not inspect `del` targets.

**Fold-caused:** The gap predates the fold; the fold’s rewritten walk and ruling claim to refuse unresolved aliases and write shapes, but this second alias shape escapes it.

**Fix:** Track or conservatively refuse indirect references to the protected dictionaries and handle deletion targets. Add probes for these shapes to row 3.

## Verdict

**Not converged.** CX-1 reproduces the Task 7 failure condition and refutes the round-one CX-1/CL-4 ruling for a closed row. CX-2 refutes the claimed bound of the CX-3/CL-1 identity-walk fix. The other round-one rulings were not each independently established on a second input in this review.

The requested checks passed: self-test **954/954**, anchors **121 manifests / 9,772 entries**, and sweep growth **632.1 seconds against a 633-second allowance**. On a `git archive` copy, five isolated mutations—CX-1, both CX-2 variants, CL-2, and CL-3—each failed the case named in its `expect`. No full mutation sweep was run.

VERDICT: NOT CONVERGED
