<!-- codex-review: model=gpt-6.1-terra -->

## Findings

### R6-1 — BLOCKER — recovery silently erases edits to the named row

[scripts/backlog_status.py:785](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/status-s2a-ask/scripts/backlog_status.py:785)

I ran a synthetic case where ask A applied `done` to pending row 14, someone changed its Item from `**T**` to `**important edit**`, and A then received a corrected `open` answer. The gate named row 14 and prescribed recovery. Following it replaced the entire row with its base line; after reapplying A, the row read `open BUILT d`, the Item edit was gone, and the gate returned no errors.

The fold caused this recovery instruction. Restricting the restore to named rows preserves edits elsewhere but still loses independent edits on a named row.

### R6-2 — BLOCKER — recovery can silently undo a decision when two asks list the row

[scripts/backlog_status.py:1108](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/status-s2a-ask/scripts/backlog_status.py:1108)

I ran a synthetic case where A decided row 14 as `done`, then a later registered ask B listed the same row. The gate named A in its recovery command. After restoring row 14 and applying A as instructed, A skipped it because B superseded it. The row was back to its undecided base line, its record entry was pending, and the gate returned no errors. The previously applied decision was lost.

The fold caused the prescribed recovery; the gate’s choice of the old deciding ask predates it.

### R6-3 — HIGH — parser and apply refusals were relaxed

[scripts/backlog_status.py:955](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/status-s2a-ask/scripts/backlog_status.py:955)

I ran synthetic answers against `apply`: an invalid `nope` returned a warning instead of raising; duplicate `done` then `open` wrote `open`; and `done; item 🟡` on a row that did not need an Item answer wrote `done` with a warning. Master refused each input. The change reports these cases, but callers that relied on refusal can now proceed.

This behavior predates the round-5 fold. It is **not a BLOCKER** under the stated round cap.

Both requested self-tests passed: `backlog_status.py` 77/77 and `gen-status-ask-page.py` 28/28.

## Loosening answers
LOOSENING-CHECK 7936cb2e2728: not a loosening
LOOSENING-CHECK 66f81441f139: finding: malformed answer lines are reported instead of refusing the apply
LOOSENING-CHECK 8aec231563ea: finding: additional answer shapes are accepted
LOOSENING-CHECK 4a0fa7c40440: finding: invalid status values are reported instead of refusing the apply
LOOSENING-CHECK 4eb6d9e62c67: finding: invalid status values are reported instead of refusing the apply
LOOSENING-CHECK f28edde34cec: finding: invalid item values are reported instead of refusing the apply
LOOSENING-CHECK 8f568d2d7f47: finding: duplicate answers are accepted with the later value winning
LOOSENING-CHECK cc1193171924: finding: duplicate answers are accepted with the later value winning
LOOSENING-CHECK 06cbab16cd7d: finding: duplicate answers are accepted with the later value winning
LOOSENING-CHECK a141e652ed63: finding: item-only answer lines are accepted
LOOSENING-CHECK e80eeefd08ad: finding: item-only answer lines are accepted
LOOSENING-CHECK ce618bdfa61f: finding: invalid and duplicate answer lines no longer make the parser raise
LOOSENING-CHECK d091e9b162ed: not a loosening
LOOSENING-CHECK f2131e7c7636: not a loosening
LOOSENING-CHECK 18c772059adb: not a loosening
LOOSENING-CHECK ebd664f57a1d: not a loosening
LOOSENING-CHECK 377fb5bf8e65: not a loosening
LOOSENING-CHECK 8e06e2094ed9: not a loosening
LOOSENING-CHECK 4dc0684f8461: not a loosening
LOOSENING-CHECK ccf145f87b63: not a loosening
LOOSENING-CHECK beb9b379f19f: not a loosening
LOOSENING-CHECK 8214f3a9da6e: not a loosening
LOOSENING-CHECK fbec6e020e28: finding: an unnecessary item answer no longer causes refusal
LOOSENING-CHECK c448eaac1a1c: finding: an unnecessary item answer no longer causes refusal
LOOSENING-CHECK 9f7f8efcd099: finding: an unnecessary item answer no longer causes refusal
LOOSENING-CHECK 1c33b335dc54: finding: an unnecessary item answer no longer causes refusal
LOOSENING-CHECK 493472d35e6e: finding: a row with an unnecessary item answer can now be written
LOOSENING-CHECK c5c67aa1375f: finding: a row with an unnecessary item answer can now leave pending
LOOSENING-CHECK 1c65cb07b5f3: finding: a row with an unnecessary item answer can now be recorded as decided
LOOSENING-CHECK 4e12d67d6e6d: finding: a row with an unnecessary item answer can now be applied
LOOSENING-CHECK 3a68c7b3099a: not a loosening
LOOSENING-CHECK 4c98b3f0a14b: not a loosening
LOOSENING-CHECK 62bc8c1c158e: not a loosening
VERDICT: NOT CONVERGED
