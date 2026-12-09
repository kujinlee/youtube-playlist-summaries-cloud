<!-- codex-review: model=gpt-6.1-terra -->

**HIGH — The history exception still clears an unreviewed revert.** [scripts/check-review-recorded.py:1636](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-883-restored-bytes/scripts/check-review-recorded.py:1636) clears a charged path if the round’s history ever held master’s current entry. A real scratch Git repository demonstrates: base has `base`; the branch commits `master`, then commits `round` and reviews it; master independently commits `master`; the branch merges master and resolves to `round`. HEAD therefore undoes master, but `round_tails` returns `{'r.verdict.json': []}`. Run `python3 /tmp/review883-repro.py` to reproduce. The stated bound describes this failure accurately, but is not sufficient to ensure a revert is reviewed.

**MEDIUM — The verdict can still misstate which rounds saw later commits.** [scripts/check-review-recorded.py:1171](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-883-restored-bytes/scripts/check-review-recorded.py:1171) says guarded code was committed after *every* round whenever the closest tail contains an ordinary path. Another round can have only a `MasterMoved` charge, so that assertion is false. Demonstrate with `python3 -c 'import runpy; m=runpy.run_path("scripts/check-review-recorded.py"); print(m["tail_verdict"]({"a":["x"],"b":[m["MasterMoved"]("y")]})[1])'`.

For the remaining checks:

- I found no production caller that silently clears an unknown `onto`: `_master_moved` raises before candidate selection.
- Both requested self-tests passed **363/363**. Sweep growth, reference namespace, docs, and ratchet contract passed. All **144 mutation edit anchors** occur exactly once.
- In a scratch copy, mutations 129, 130 and 139 each failed their named case. The add-then-delete and rename-back fixtures passed in both self-test runs.

## Loosening answers
LOOSENING-CHECK aaf31c45917d: not a loosening
LOOSENING-CHECK 310f0d015957: not a loosening
LOOSENING-CHECK 086521c531df: not a loosening
LOOSENING-CHECK c07b04ed90c7: not a loosening
LOOSENING-CHECK 8b576bac2ab2: not a loosening
LOOSENING-CHECK f128ce9f17be: not a loosening
LOOSENING-CHECK d0aabb5c01b7: not a loosening
LOOSENING-CHECK ed66651ee1c8: not a loosening
LOOSENING-CHECK bf03d82db5f0: not a loosening
LOOSENING-CHECK 41f5df146e3d: not a loosening
LOOSENING-CHECK 0f42de057223: not a loosening
LOOSENING-CHECK 37c10fd441c2: not a loosening
LOOSENING-CHECK 91efcf007363: not a loosening
LOOSENING-CHECK b64b7c1c6f0a: not a loosening
LOOSENING-CHECK 1b0ee63dc27e: not a loosening
LOOSENING-CHECK c699425e03de: not a loosening
LOOSENING-CHECK 0fb250c27424: not a loosening
LOOSENING-CHECK 33dc264f2c90: not a loosening
LOOSENING-CHECK dc1aae130f8d: not a loosening
LOOSENING-CHECK 817c64551d3b: not a loosening
LOOSENING-CHECK 8215ba5b60e7: not a loosening
LOOSENING-CHECK b1d917b48070: not a loosening
LOOSENING-CHECK a5a8bd115fd1: not a loosening
LOOSENING-CHECK 8121e685925e: not a loosening
VERDICT: NOT CONVERGED
