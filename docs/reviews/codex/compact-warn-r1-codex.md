<!-- codex-review: model=gpt-6.1-terra effort=high -->

Reviewed head: fe9c1a649d22e2b4b01641a9f96ebfc7ce2c51d8

## Findings

**CX-1 — MAJOR — [compaction-state.py:731](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compact-warn/scripts/compaction-state.py:731), `take_mark`**  
A warning call can remove a newer compaction’s mark. In a temporary directory, I interleaved a second `leave_mark` after `take_mark` read the first mark but before it unlinked the filename. The first call reported the old timestamp; the next call found no mark. The second compaction therefore receives no warning. Serialize replacement and claiming per agent, or use uniquely named marks and atomically claim the particular mark read. Add an interleaving case for a second compaction.

**CX-2 — MINOR — [compaction-state.py:695](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compact-warn/scripts/compaction-state.py:695), `new_receipt`**  
A kill after the new receipt is written but before the old snapshot is moved makes the good capture unavailable to restore. I reproduced that sequence in a temporary directory: restore reported a nonce mismatch and did not show the good capture; after the move, it did show it as earlier. The capture remains on disk, so this is not classified as a Blocker. Preserve or recover the old whole snapshot across that interruption, and test both sides of the receipt/move boundary.

**CX-3 — MINOR — [compaction-warn.sh:23](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compact-warn/.claude/hooks/compaction-warn.sh:23), shell filter**  
The filter checks only the first glob result. In a disposable local clone, a dangling symlink named `A` before a live mark `S` caused the hook to exit 0 with no output and leave `S` untouched. Check all glob results, including symlinks, or treat an ambiguous entry as a reason to start Python. Add this case to the shell tests.

**CX-4 — MINOR — [compaction-state.py:1171](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compact-warn/scripts/compaction-state.py:1171), `main` exception handler**  
An unexpected `--warn` failure prints plain text to stdout rather than JSON or an empty response. I injected a `PermissionError` from `os.listdir`: the call returned 0 and printed `compaction-state: NOT CAPTURED — CANNOT RUN — PermissionError: denied`, which failed JSON parsing. Route warning-mode exceptions to stderr and leave stdout empty; test an unreadable marks directory.

**CX-5 — MINOR — [compaction-state.py:163](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compact-warn/scripts/compaction-state.py:163), mark expiry**  
A mark from an agent that ends without another call can make every agent start Python for up to **30 minutes**, until another call removes it at expiry. The shell currently filters only on the existence of any mark. Use an exact per-agent lookup where the payload can be parsed cheaply, while retaining a bounded cleanup mechanism for abandoned marks; measure the resulting common path.

## Held

The self-test passed **172/172** cases. `check-plan-code.py --anchors .`, `check-hook-commands.py`, and `check-sweep-growth.py --base origin/master` passed. The disposable-clone hook test was removed with its temporary directory.

The self-test covers the ordinary linked-worktree capture and restore, refusal when Git cannot name the main checkout, agent separation, stale marks, and both registered tool-event types. The anchor check confirms that the mutation anchors resolve and counts match their pins; it does not prove that the mutations are killed.

## Not checked

I did not run `--mutate`, as requested, and cannot attest that all 17 new mutations are honest or that every new case can go red for its stated reason. The second-mark replacement race and the interruption between receipt publication and snapshot move have neither a case nor a mutation in the new coverage.

I did not exhaustively test macOS Bash 3.2, every unusual Git layout, concurrent captures, descendant processes, or every documentation sentence. I did not establish whether every pre-existing self-test path avoids real checkout `.remember/` and `.claude/` directories.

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
LOOSENING-CHECK 5d21e41be14b: finding: an earlier whole capture can now be shown without matching the current receipt’s nonce, where the previous behavior withheld an unmatched capture
LOOSENING-CHECK a0a2e96636bf: not a loosening
LOOSENING-CHECK 10edeca3ff16: not a loosening
LOOSENING-CHECK 273fc6277072: not a loosening
LOOSENING-CHECK 973de92271a9: finding: the deadline test no longer exercises a hanging gh process and its descendant
LOOSENING-CHECK e4382b2b5dd5: not a loosening
LOOSENING-CHECK 588e4ca11d7d: not a loosening
LOOSENING-CHECK 620dba0e241b: not a loosening
VERDICT: NOT CONVERGED
