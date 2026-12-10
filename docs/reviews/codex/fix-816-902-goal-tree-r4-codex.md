<!-- codex-review: model=gpt-6.1-terra -->

### X4-M1 — A prerequisite disappears when a shared PR becomes Running

**Severity:** Medium  
**BLOCKER:** yes — a concrete input loses a reason from the page, and the rendering has a local fix.  
**Caused by this branch:** yes. The base, `5ff9c7ac`, displays the reason.  
**Location:** [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-816-902-goal-tree/scripts/goal-tree.py:3241)

I ran `parse_threads` and `derive` with these threads:

```text
- fix · PR #30 · running
- fix · backlog #11 · waiting · waits on the owner
```

PR #30 is open and its title resolves `backlog #11` to that PR. A ledger entry naming PR #30 declares `after: ["PR #88"]`; PR #88’s state is unread.

At HEAD, the complete page puts PR #30 under Running, names the waiting thread and its owner wait, but contains neither `PR #88` nor `state not read`. At `5ff9c7ac`, the Owed line displays `PR #88 (state not read)`. The terminal omits the prerequisite at both revisions.

The folded item retains the blocker, but the Running renderer draws reasons only from `held` parts, which contains parts with a recorded `waits` value. **Fix:** render the prerequisites and alarms carried by all folded parts on the Running line, including parts without a prose wait, while preserving each waiting thread’s identity.

### Commands run

- `git status --short`, the requested `git diff` commands, and reads of backlog rows 816, 902, 935, 936 and the round 2 coordinator review: inspected; working tree clean.
- `python3 scripts/goal-tree.py --self-test`: **782/782 passed**.
- Python in-memory mutation harness over the 16 manifest entries added or re-bound since the base: all 16 exited red and printed their named failing case. This includes the QUIET-above-goals mutation.
- Python base-versus-HEAD probes using both constructed snapshot data and parsed threads passed through `derive`: reproduced X4-M1; the complete-page probe confirmed the prerequisite is absent at HEAD and present at the base.
- Python `needs_groups` probe over 20 combinations of empty, missing or malformed needs lists and unread sources: affected unread groups were marked `NOT READ`, never quiet.
- `git show 8af3980d2 -- scripts/goal-tree.py` and surrounding fixture reads: the flagged exception still raises; the changed message adds markup for an escaping assertion.
- `ps` inspection of the mutation processes: no matching process was printed.

## Loosening answers
LOOSENING-CHECK 899175edf2d9: not a loosening

VERDICT: NOT CONVERGED
