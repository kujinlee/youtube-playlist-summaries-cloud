<!-- codex-review: model=gpt-6.1-terra effort=high -->

Reviewed head: 9ac9c01031fef8cd8b1188f2834e6d1a57a24f34

## Findings

**CX2-1 — MAJOR — [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compact-warn/scripts/compaction-state.py:768), `sweep` and `take_mark`.** Cleanup can hide a fresh mark from its owner. In a temporary directory, I interleaved an automatic compaction’s fresh mark after `sweep` read an old mark as stale but before it claimed that name. An owner call while `sweep` held the claim returned `(None, None)`; only after the give-back did a subsequent call receive the warning. If the switch follows that owner call, the warning never reaches the agent. I also interrupted cleanup after the claim: the fresh mark remained under a dot name and the owner still found no mark.

Fix: coordinate cleanup and owner claims so cleanup cannot temporarily make a live replacement invisible, and recover a live claim if its cleanup process dies. Add tests for an owner call and an interruption between cleanup’s claim and give-back. **Caused by the fold: yes.**

**CX2-2 — MINOR — [compaction-warn.sh](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compact-warn/.claude/hooks/compaction-warn.sh:42), shell input filter.** `read -d ''` stops at a NUL, so Python can receive a changed payload. In a disposable local clone, `{"session_id":"S"}\0garbage` produced a warning and consumed S’s mark, although the complete input is invalid JSON. This also contradicts the comment that the payload reaches Python unchanged.

Fix: preserve the complete bounded byte stream for Python, or detect NUL and refuse to consume the mark; add a byte-level regression case. **Caused by the fold: yes.**

## Held

`compaction-state.py --self-test` passed **191/191**, and `check-run-hook.py --self-test` passed **282/282**. The anchor check passed for 126 manifests and 11,244 entries; `check-hook-commands.py` and `check-sweep-growth.py --base origin/master` also passed. No mutation sweep was run.

The new tests exercise the round 1 replacement race, interrupted capture publication, both failure-write paths, the dangling-first-glob case, warning-mode exception output, stale cleanup, and the older-worktree launcher path. Those passing cases do not cover CX2-1’s owner call during cleanup’s give-back interval.

The NUL hook probe ran in a local temporary clone, which was deleted. I inadvertently created an ignored Python bytecode file in the repository while importing the module for a probe; I removed it. `git status --short` was clean afterward.

## Not checked

I did not independently reproduce every round 1 finding, verify every new or changed mutation’s named failure, or establish that every new case can go red. The anchor check does not establish mutation kills.

I did not exhaustively test macOS Bash 3.2, slow and oversized payloads, invalid UTF-8, locales, all launcher layouts, all capture interleavings, machine-load sensitivity, or every changed documentation sentence. I therefore cannot establish that the documented concurrent-capture bound is the only remaining capture-loss bound.

## Loosening answers
LOOSENING-CHECK 77ca75160044: not a loosening
LOOSENING-CHECK 832446ea4226: not a loosening
LOOSENING-CHECK bca085434491: not a loosening
LOOSENING-CHECK b94adf4be057: not a loosening
LOOSENING-CHECK 222a1486e685: not a loosening
LOOSENING-CHECK fc4650763c08: not a loosening
LOOSENING-CHECK c9aa6f55f14d: not a loosening
LOOSENING-CHECK 9fe4cc7cc438: not a loosening
LOOSENING-CHECK 69bb9b43288f: not a loosening
LOOSENING-CHECK d8b1d0da6a69: not a loosening
LOOSENING-CHECK 060b3c7155ec: not a loosening
LOOSENING-CHECK 5d21e41be14b: finding: an earlier whole capture can be shown without matching the current receipt’s nonce
LOOSENING-CHECK a0a2e96636bf: not a loosening
LOOSENING-CHECK 6327afb197dc: not a loosening
LOOSENING-CHECK 10edeca3ff16: not a loosening
LOOSENING-CHECK ae3cc216ed01: not a loosening
LOOSENING-CHECK 07ae49352b79: not a loosening
LOOSENING-CHECK 558aa643978d: not a loosening
LOOSENING-CHECK 273fc6277072: not a loosening
LOOSENING-CHECK 973de92271a9: not a loosening
LOOSENING-CHECK e4382b2b5dd5: not a loosening
LOOSENING-CHECK 588e4ca11d7d: not a loosening
LOOSENING-CHECK 620dba0e241b: not a loosening
VERDICT: NOT CONVERGED
