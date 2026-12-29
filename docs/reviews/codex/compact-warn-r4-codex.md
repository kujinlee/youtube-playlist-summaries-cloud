<!-- codex-review: model=gpt-6.1-terra effort=high -->

Reviewed head: 7dbe58e1a9f2697992bae5188ba1793cecc77a04

## Findings

**CX4-1 — MINOR — [compaction-warn.sh:38](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compact-warn/.claude/hooks/compaction-warn.sh:38), mark cleanup.** Dead marks can remain indefinitely when subsequent calls belong to unrelated sessions: the shell filters them out without starting the cleanup. In a temporary clone, an expired mark remained after another session’s hook call. With 2,000 expired unrelated marks, three calls took 8.755, 7.358 and 7.105 seconds; all marks remained. **Fix:** arrange bounded periodic cleanup of expired marks even when the caller is unrelated, while preserving the unique-name race protection. Caused by the fold: **yes**, by removing cleanup from `leave_mark`.

**CX4-2 — MINOR — [compaction-state.py:1243](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compact-warn/scripts/compaction-state.py:1243), `put_snapshot`.** An older automatic capture can lose its failure note when a later manual capture completes first. In a temporary clone, I injected a failed `leave_mark`, started the manual capture during the automatic capture, and let the automatic capture finish last. Its hook reported that it was not written; the manual snapshot on disk contained no warning that the automatic mark had failed. This requires overlapping captures, so it is Minor under the requested scale. **Fix:** retain and surface the automatic capture’s mark failure even when its snapshot yields to a later whole capture; add an overlap case that checks the failure reaches the restore. Caused by the fold: **yes**.

## Held

- `compaction-state.py --self-test`: **198/198**.
- `check-plan-code.py --anchors .`: all anchors and manifest counts resolved.
- `check-sweep-growth.py --base origin/master`: covered, with **0.1 seconds** remaining.
- In a temporary clone, the three new mutations and the two re-bound mutations each made their named case red. No mutation sweep was run.
- The inspected merge resolutions retain both branches’ backlog, sweep allowance, decision-log and mutation-count changes. PR #820 was treated as the supplied expected number.
- The requested temporary-clone probes were removed when they completed.

## Not checked

- A real harness compaction, CI, Linux, and file systems other than the local one.
- Every possible capture kill point, receipt-damage interleaving, or changed sentence.
- The full mutation sweep and the waves self-test; neither was run.
- Backlog #1113 was not reassessed beyond the flagged failure-publication path below.

## Loosening answers
LOOSENING-CHECK 78c8ea4d682f: not a loosening
LOOSENING-CHECK 2386e4281be6: not a loosening
LOOSENING-CHECK 9155f5677691: not a loosening
LOOSENING-CHECK fc4d12927be4: not a loosening
LOOSENING-CHECK 29074699ece6: not a loosening
LOOSENING-CHECK 7c21c82fc415: not a loosening
LOOSENING-CHECK 10bb70debaac: not a loosening
LOOSENING-CHECK e6e8b8b767be: not a loosening
LOOSENING-CHECK af5586c4342c: not a loosening
LOOSENING-CHECK 748205038cba: not a loosening
LOOSENING-CHECK 795cf8e35deb: not a loosening
LOOSENING-CHECK 9e16dd60b63f: not a loosening
LOOSENING-CHECK 5a9a27b48402: not a loosening
LOOSENING-CHECK 1e85d8d70c6d: not a loosening
LOOSENING-CHECK b26c04dcf3a2: not a loosening
LOOSENING-CHECK 48a3186d1e5a: not a loosening
LOOSENING-CHECK b5b35c0a3999: not a loosening
LOOSENING-CHECK c6fec0f910f8: not a loosening
LOOSENING-CHECK ee089bcf7500: not a loosening
LOOSENING-CHECK 12dbf75491bb: not a loosening
LOOSENING-CHECK 0964f6d002ba: not a loosening
LOOSENING-CHECK bb01390fd889: not a loosening
LOOSENING-CHECK eccde6266386: not a loosening
LOOSENING-CHECK 81c47b69a7d4: not a loosening
LOOSENING-CHECK ede26df7f58b: not a loosening
LOOSENING-CHECK 07160b85d5aa: not a loosening
LOOSENING-CHECK 748fc131db87: finding: The acceptance cases can pass a server that fails when run from its own source file because they now run a precompiled launcher.
LOOSENING-CHECK 5d21e41be14b: finding: An earlier whole capture can be shown without matching the current receipt.
LOOSENING-CHECK a0a2e96636bf: not a loosening
LOOSENING-CHECK 6327afb197dc: finding: An unreplaceable whole.md can prevent publication of a new snapshot that master would write.
LOOSENING-CHECK 10edeca3ff16: not a loosening
LOOSENING-CHECK ae3cc216ed01: not a loosening
LOOSENING-CHECK 07ae49352b79: finding: An unreplaceable whole.md can prevent writing the CANNOT RUN snapshot that master would write.
LOOSENING-CHECK 558aa643978d: not a loosening
LOOSENING-CHECK 273fc6277072: not a loosening
LOOSENING-CHECK 973de92271a9: not a loosening

VERDICT: CONVERGED
