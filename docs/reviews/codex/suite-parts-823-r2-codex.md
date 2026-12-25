<!-- codex-review: model=gpt-6.1-terra effort=high -->

**The fixes are not ready to merge.** I found two regressions in the changed caller. The four required suites passed, but this review did not complete every requested probe or every merge-gate answer; the unanswered flags remain on HOLD.

**CX-1 — MAJOR — [ci-capacity.py, `_self_test_parts`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/ci-capacity.py:4124)**

Input: a stand-in part writes one green case, then `["end", null, 1, 1, 10**100]`, and exits 4. The runner accepts the summary. The caller then invokes `fixture_git.not_run` once for every reported case, outside the runner’s deadline. It kept printing and accumulating entries until I terminated the scratch caller; it had printed over four million lines.

The caller should account for the count in bounded time or reject an unusable count, and return a non-green result. Evidence: the actual `_self_test()` caller in `/tmp/suite-review.SgfN1x/huge.py`, with a marker-writing stand-in child. This demonstrates a hang for the specified input, not that an ordinary CI run currently encounters it.

**CX-2 — MAJOR — [ci-capacity.py, `_self_test.body`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/ci-capacity.py:4084)**

Input: a part records a failed case named `chosen` through `_record_case`, with a `suite_stop` request targeting that case. `State.record` raises `Stopped`, but the new `except BaseException` relays it as another red case, `part t6: its suite ended early`. The parent receives two failures while the child’s summary counts one, and reports a summary mismatch. A `suite_stop.Stopped` should reach `suite_stop` without becoming a synthetic exception case.

Evidence: `/tmp/suite-review.SgfN1x/stop.py` produced the original `chosen` record, the extra `RAISED Stopped` record, and `CANNOT RUN ... summary says 0/1 ... records say 0/2`.

## Held

With a temporary HOME, the required suites exited 0: `suite_parts.py` **51/51**, `ci-capacity.py` **1120/1120**, `check-selftest-counts.py` **129/129**, and `check-fixture-variation.py` **87/87**. The runner suite also passed **51/51** with three scratch CPU workers active.

Targeted child-process probes rejected the two round 1 malformed inputs, each negative summary position, a blank line, an oversized JSON integer, a float, a boolean count, and a second summary. Late red and green records were relayed and made the part a problem. A deadline probe relayed an earlier red record and reported the cut part.

In the real ci-capacity caller, ignored SIGCHLD and missing `os.waitid` each started nothing, printed CANNOT RUN, and exited 2. A pre-existing SIGCHLD handler that reaps did start a part and yielded a problem; the module explicitly states that another reaper can lose the status.

## Not checked

I did **not** complete claims A–H. In particular, I did not test SA_NOCLDWAIT, late bytes after observed leader exit, every start/interruption boundary, all deadline interleavings, or every changed comment. I did not run or time the mutation sweep and cannot validate its prices or growth row.

I ran the unmutated ci-capacity script from a scratch directory without a Git repository, but my copy lacked other project files. It produced multiple T5 failures and missing-file errors, so that run does **not** establish whether the builder’s same six failures occur in an equivalent copy.

I did not review most flagged lines against master. Their omitted answers are intentionally unresolved rather than guesses.

## Loosening answers
LOOSENING-CHECK 7b27c74df403: not a loosening
VERDICT: NOT CONVERGED
