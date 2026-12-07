<!-- codex-review: model=gpt-6.1-terra -->

Verdict: NOT CONVERGED

## Findings

**R1-1 — BLOCKER — A start can claim and kill another process.** [scripts/explainer-serve.py:1769](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-863-r1cx/scripts/explainer-serve.py:1769) discovers a session leader from the pid record or port *after* launch and treats a substring match in its command as proof that this run started it. In a controlled probe, I started a separate session myself, put its PID in the record, and wrapped a launch that did nothing. Discovery returned that PID and teardown killed it. Its filename was `branch.py.foreign`, which matched `branch.py`. Two runs using the same script path also satisfy the test; a start refused because another session owns the port can therefore claim that listener. A start-time stamp protects against some PID reuse, but does not establish ownership. **Fix:** capture the actual child identity as part of the start protocol and track only that identity; do not infer creation from a record, listener, or command text.

**R1-2 — HIGH — An unstamped server disappears from cleanup and the leak check.** [scripts/explainer-serve.py:1755](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-863-r1cx/scripts/explainer-serve.py:1755) silently returns `None` when `ps` fails, times out, or gives no stamp. A controlled probe simulated that failure for a process I started, then raised inside `suite_servers()`: the process remained alive and `leaked_servers(_SUITE_SERVERS)` returned `[]`. I killed and reaped the probe process afterward. **Fix:** make failure to establish identity an explicit failure, retain an ownership-safe handle or identity from creation, and ensure teardown still runs.

**R1-3 — HIGH — The final check can pass without reading evidence.** [scripts/explainer-serve.py:5795](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-863-r1cx/scripts/explainer-serve.py:5795) suppresses ledger read errors and malformed JSON lines; ledger writes are also suppressed at line 1763. Calling `_leak_check` on a nonexistent ledger returned `(1, 1)`. An empty ledger also passes, so a missing environment value, failed writes, or lost records can produce a green last case despite a leak. The tested sharded path did pass the ledger through fixture isolation, and each run creates its own ledger. **Fix:** treat missing, unreadable, malformed, or unexpectedly empty evidence as a failed check, and make shard registration and ledger-write failures visible to the parent.

**R1-4 — MEDIUM — The non-sharded last case detects but does not reap a leak.** [scripts/explainer-serve.py:9204](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-863-r1cx/scripts/explainer-serve.py:9204) only evaluates `not leaked_servers(_SUITE_SERVERS)`. Unlike the sharded parent’s `_leak_check`, it does not call `end_tracked` for survivors. Thus, with `SELF_TEST_SHARDS = 1`, a tracked leak makes the case red but remains alive after the suite returns. This path was inspected, not run as a separate full suite. **Fix:** use a common final check and cleanup routine for both modes.

**R1-5 — MEDIUM — Stand-in startup has a raise window before cleanup owns the process.** [scripts/explainer-serve.py:8090](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-863-r1cx/scripts/explainer-serve.py:8090) and line 8111 call `Popen` and then `stdout.readline()` before returning the handle to their callers’ `finally` blocks. If the read raises, the caller never receives the handle and cannot stop the stand-in. These sites are outside `suite_servers()`. **Fix:** protect the post-`Popen` read with a local exception handler that kills and waits for the process before re-raising.

The unmodified branch passed 479/479. An injected exception immediately after a real start produced the expected case failure and no leak-case failure. A one-site teardown break made the last leak case fail and the parent reap the reported PID. The wrong-token fallback is exercised by the suite’s passing #863 case; I did not independently exercise a stalled server. The four applied mutations each failed their named case. The manifest has 233 rows, matching the pin.

The timing runs were contaminated by concurrent review runs: branch was **85.11 s**, and the corrected master copy was **111.28 s**. They do not establish a performance improvement or regression. The new five-second wait is conditional on a signed stop being acknowledged while the process remains alive; process-stamp checks also add subprocess calls.

Commands and results, with all edits confined to `/tmp/review863`:

- Repository diff, lifecycle searches, backlog and source inspection, manifest count, and final `git status --short`: **rc 0**; repository remained unchanged.
- `python3 scripts/explainer-serve.py --self-test`: **rc 0**, 479/479.
- Temporary master copy `--self-test`: first run **rc 1**, invalid because companion files were missing; corrected run **rc 0**, 476/476.
- Temporary ownership and missing-ledger probe: **rc 0**; foreign test process discovered and killed, missing ledger passed.
- Temporary unstamped-process probe: **rc 0**; survivor observed and then explicitly reaped.
- Temporary injected-raise suite: **rc 1**, injected case failed; leak case did not fail.
- Four temporary mutation suites: each **rc 1**, with its named #863 case failing.
- Temporary one-site leak suite: **rc 1**, last #863 leak case failed.

## Loosening answers
LOOSENING-CHECK 0703f860a84e: not a loosening
LOOSENING-CHECK 6d0eae42ae48: not a loosening
LOOSENING-CHECK f058ad5d8946: not a loosening
LOOSENING-CHECK 4f14a5ac3450: not a loosening

VERDICT: NOT CONVERGED
