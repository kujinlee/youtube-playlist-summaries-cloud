<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**CX-1 — MAJOR — [scripts/goal-tree.py:5736](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-997-agenda-expiry/scripts/goal-tree.py:5736)**  
Input: an agenda ending `2026-12-18 02:00`, with the page built at `2026-12-18 01:59:59` and viewed after `02:00`. The generated page contains `the current plan · … until 2026-12-18 02:00` and no expiry clause. Its HTML does not update when the deadline passes, so it remains reassuring until rebuilt. The plan specifies judging at build time, but that leaves the requested post-deadline viewing scenario unhandled. Rejudge expiry when the page is viewed, or visibly mark the page’s expiry state as requiring a refresh at the deadline.

**CX-2 — MINOR — [scripts/goal-tree.py:2156](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-997-agenda-expiry/scripts/goal-tree.py:2156)**  
Input: two valid snapshots of agenda `id: 1`, `at: 2026-12-17 20:00`, differing only in `until`, from `2026-12-18 02:00` to `2026-12-17 21:00`. `changes(old, new)` returns `no change a reader would see (the stored tree differs only in wording)`, although the deadline and potentially the expiry status changed. The snapshot fingerprint does detect and log the change; the timeline explanation is false. Compare declared ends in `changes()` and report their addition, removal, or change.

## Held

- In a temporary copy, the clean self-test passed **1010/1010** on rerun. The first run passed 1009/1010, with an unrelated deadline-sensitive `git cat-file` test failing. Anchor checking passed.
- At `01:59:59`, `02:00:00`, and `02:00:01` for a `02:00` end, expiry was current, expired, and expired respectively. The year-end boundary also held.
- Stored `until` values `12`, `null`, and `"soon"` were refused as malformed; a valid record retained an unknown field. The plan expressly bounds timestamps to local wall time without a zone.
- A page-call-site mutation that used the snapshot clock caused four existing self-tests to fail. I did not run the full mutation suite, so I cannot establish that every new or re-bound mutation has exactly one failing case.

## Loosening answers
LOOSENING-CHECK 48bac9ada42e: not a loosening
LOOSENING-CHECK 45cea1cdaaf2: not a loosening
VERDICT: NOT CONVERGED
