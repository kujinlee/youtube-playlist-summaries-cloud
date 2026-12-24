<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**CX-1 — MEDIUM — [scripts/check-explain-waves.py:1495](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1016-t15-residuals/scripts/check-explain-waves.py:1495)**

`served()` attaches a teardown leftover to an in-flight `KeyboardInterrupt` or `SystemExit` as an exception note, but `accept_main()` prints only the exception class and `str(e)`. The note is lost at the command boundary. A reproduction with a `KeyboardInterrupt` carrying `the teardown: port 12345 still answers` printed only `CANNOT RUN: KeyboardInterrupt: interrupted`, rc 2. A user can therefore miss that a listener remains.

**Fix:** Include exception notes in the printable CANNOT RUN output, and test the outer acceptance handler with an interrupt carrying a teardown note.

Cause: round-1 fold — yes

## Verdict

The worktree and no-`.git` archive self-tests both passed **294/294**, rc 0. All five new mutations were killed by their named cases, with failures attributable to the mutations.

The read patch is restored in `finally` and compares real paths. The interrupt test closes its listener in `finally`; the same `BaseException` branch also covers `GeneratorExit`. The ordinary-exception test still produces `CannotRun`. The remaining issue is that the acceptance command discards the teardown note.

## Loosening answers
LOOSENING-CHECK e7bedd3b40e9: not a loosening
LOOSENING-CHECK 9200db5c42d0: not a loosening
LOOSENING-CHECK acc94faed2fb: not a loosening
LOOSENING-CHECK 1fee8bd65d34: not a loosening
LOOSENING-CHECK b4ccdffbcd58: not a loosening
LOOSENING-CHECK 8b7ae6ef3b55: not a loosening
LOOSENING-CHECK b5625f6d6a8f: not a loosening
LOOSENING-CHECK 9d22ff349489: not a loosening
LOOSENING-CHECK d51e44a3b949: not a loosening
LOOSENING-CHECK 7de58335b2b5: not a loosening
LOOSENING-CHECK 5c33609f8ab0: not a loosening
LOOSENING-CHECK c1b73e671309: not a loosening
LOOSENING-CHECK 157366719da6: not a loosening
LOOSENING-CHECK 10591c5e5d89: not a loosening
LOOSENING-CHECK 5b3a385b8621: not a loosening
LOOSENING-CHECK 89b5db0a2827: not a loosening
LOOSENING-CHECK 143410033ada: not a loosening
LOOSENING-CHECK 3f8f2cba3a70: not a loosening
LOOSENING-CHECK b001f9e0a566: not a loosening
LOOSENING-CHECK 1eb4a0d5b358: not a loosening
LOOSENING-CHECK 286927f071e0: not a loosening
LOOSENING-CHECK c288fadbf002: not a loosening
LOOSENING-CHECK 2bfa0140c60a: not a loosening
LOOSENING-CHECK 4140c14830f9: not a loosening
LOOSENING-CHECK bad43a3cc688: not a loosening
LOOSENING-CHECK c14f3056a72e: not a loosening
LOOSENING-CHECK 6b04a8389e53: not a loosening
LOOSENING-CHECK 991a64064885: not a loosening
LOOSENING-CHECK 6785b9231b39: not a loosening
LOOSENING-CHECK c4006cb89d61: not a loosening
LOOSENING-CHECK 4b2ead3055df: not a loosening
LOOSENING-CHECK 5c3ee8a4ff8a: not a loosening
LOOSENING-CHECK e54e7e6a1ba3: not a loosening
LOOSENING-CHECK 571c3a47af31: not a loosening
VERDICT: NOT CONVERGED
