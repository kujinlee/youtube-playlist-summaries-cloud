<!-- codex-review: model=gpt-6.1-terra -->

The required full self-test passed: **311/311 cases, exit 0**, with `HOME` and `TMPDIR` under the review’s temporary folder. Two lifeline failures remain.

**CX-1 — MAJOR — `Lifeline.keep` ends existing servers when `select()` rejects a descriptor.** In [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1023-daemon-leak/scripts/check-explain-waves.py:3751), start a lifeline, connect one holder, open 1,050 files, then connect another holder. I ran that input against the imported module. The `take` thread raised `ValueError: filedescriptor out of range in select()`, and the existing holder received `b''` while the suite process was still alive. A stand-in watching that connection exits early. The listener should continue serving existing holders and taking connections while the suite lives.

**CX-2 — MAJOR — `suite_lifeline` is shared across a fork.** In [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1023-daemon-leak/scripts/check-explain-waves.py:2777), call `suite_lifeline()`, connect a holder, then fork. I ran this input: the child returned the parent’s cached port, killed the parent with SIGKILL, and observed a timeout rather than EOF on the connection. The forked child retained the listener and accepted connection; its copy has no running `take` thread. A child suite needs its own lifeline, and the parent’s holders need to lose the parent’s lifeline when it dies.

## Held

- The full, unmodified self-test passed as described above.
- By reading the changed paths, wave 1’s port and world refusals are now called through `world_refusal`; the tray-driver file check remains in `fetch_tray`.
- The reviewed worktree remained clean.

## Not checked

- I did not kill full suites at several different server starts, or exercise all four requested signals.
- I did not run each new mutation against a scratch copy’s full self-test, verify the new SIGKILL case’s cleanup when red, or independently verify the reported source line numbers.
- I did not exhaustively test concurrent connections, reset handling, descriptor-exhaustion recovery, every changed behavioral comment, or repository litter under every refusal mutant. The two findings above therefore do not establish the behavior of those remaining paths.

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
LOOSENING-CHECK 6a9a7b835c10: not a loosening
LOOSENING-CHECK 8c17d8af480c: not a loosening
LOOSENING-CHECK 9f2ab16fe162: not a loosening
VERDICT: NOT CONVERGED
