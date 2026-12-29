<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — MAJOR — Raw path removal can turn invalid output into an accepted result and undercount a killed run.**  
[scripts/ask_answerer.py:497](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:497)

Input, with copy `/tmp/ask-copy-123-abc`: stdout consisting of that path followed by `/` and a valid result object, for example `/tmp/ask-copy-123-abc/{"type":"result","subtype":"success","result":"KIND: question\n\nOK","usage":{"input_tokens":1}}`. This is **not** a JSON document. The new substitution deletes its prefix, after which `parse_result` accepts it as a successful, measured result. If the stand-in prints the same output and is killed on timeout, the returned failure reports one token and `unmeasured=False`; the unmodified parser rejects the raw output and reports it unmeasured.

I ran both cases with a marker-writing stand-in. The timeout case can charge one token instead of the 250,000-token unmeasured allowance. Validate and parse the original stdout first, then sanitize decoded fields **before truncating them**. For invalid JSON, sanitize the raw diagnostic without attempting to parse the sanitized version. Add success and timeout cases for this input.

An ordinary run can reach this if the CLI emits malformed or partial output in this shape; I did not observe the real CLI do so.

**CX-2 — MAJOR — Valid JSON escaping bypasses path removal, and startup failures bypass it entirely.**  
[scripts/ask_answerer.py:480](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:480) and [line 497](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:497)

For the same copy, a valid result containing `\/tmp\/ask-copy-123-abc\/file` parses to `/tmp/ask-copy-123-abc/file`. The stand-in returned that full path in `Run.text`, which `answer_one` passes to the page and answered ledger record. A valid error result can leak it through its decoded reason as well. Separately, `binary=copy + "/missing"` returns a startup failure containing the full copy path because the `OSError` return precedes sanitization.

The path should be removed from decoded result and error fields before they are cut or recorded, and from the startup error. Test slash escapes, Unicode escapes, the three copy spellings, and the startup failure. My stand-in reproduced the successful-result and startup cases; I did not run the real CLI. An ordinary result using escaped slashes could reach the first case; the startup example requires a binary path under the newly created copy, which is not the ordinary configuration.

**CX-3 — MAJOR — The boundary rule still changes other filenames, including through a JSON escape.**  
[scripts/ask_answerer.py:728](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:728)

`without_copy("/tmp/ask-copy-123-abc~other/file", "/tmp/ask-copy-123-abc", "/tmp")` returns `the repository~other/file`; `:other/file` behaves the same way. Both are longer POSIX filename components. Also, raw JSON containing `/tmp/ask-copy-123-abc\u0032/file` becomes the decoded answer `the repository2/file`, although the decoded filename starts with the copy path and continues with `2`.

I ran all three inputs. Preserve longer components, including `~` and `:`, and apply the boundary decision to decoded text so JSON escapes cannot hide the following character. Add negative cases for those names and the escaped digit. A model can mention such a filename in an ordinary answer, though a name sharing the generated copy prefix is unusual.

**CX-4 — MAJOR — The FIFO mutation can pass its named case because the writer records its arrival too late.**  
[scripts/ask_answerer.py:2731](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:2731)

The timer opens the FIFO and only then appends the descriptor to `late`. The blocked reader can resume and compare `late` with `[]` before the timer thread gets scheduled to append. I removed `O_NONBLOCK` in a scratch script and delayed the timer thread after its successful `open`; the FIFO case stayed green, even though the copy had waited ten seconds. The same mutation without that delay produced its named failure.

Set a synchronization flag **before** opening the FIFO, and assert that it was not set when the copy returned; retain a bounded release and cleanup. This is a scheduler-dependent test defect on both macOS and Linux. The production code currently has `O_NONBLOCK`; the ordinary risk is a false-green regression test.

**CX-5 — MAJOR — The revised K8 case can pass after both case variants are lost.**  
[scripts/ask_answerer.py:2551](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:2551)

I changed `_write_new` on a scratch copy to return `False` for both `Same.txt` and `same.txt`. K8 stayed green: the empty set passes the subset test, and the arithmetic accepts both missing files as counted omissions. The previous assertion required at least one variant to exist. The scratch suite had two unrelated fixture failures because it ran outside the repository, but no K8 failure.

Probe whether the filesystem distinguishes the two names, then assert the exact expected surviving names and bytes, as well as the omission count. This is a regression in the case’s protection; the ordinary implementation currently copies the files.

## Held

- The required `python3 scripts/ask_answerer.py --self-test` ran on macOS and passed **190/190**. The tracked worktree remained unchanged.
- Scratch mutations made the named cases fail for the linked `.claude` parent, capitalized `.Claude`, the normal FIFO mutation, path boundaries, the stamp, stdout and stderr path removal, and killed-run usage. The changed older mutation expectations I exercised produced their named failures, apart from two unrelated fixture failures caused by running the scratch scripts outside the repository.
- The corrected documentation describes the served-folder and in-flight-ledger exceptions, the copy deadline bounds, PID-based cleanup bounds, and the table-priced growth figure. The declined round-one findings remain settled for this review.
- Normal timeout tests in the suite passed. The raw-output counterexample in CX-1 is the budget exception found in this round.

## Not checked

- I did not run the real Claude CLI, use the network, connect to port 7391, inspect real secrets, or run a watcher against real folders. The coordinator’s CLI observation remains its evidence, not an independent run here.
- Linux and a case-sensitive filesystem were unavailable. I did not establish the non-UTF-8 case’s Linux behavior or exercise a socket at the ledger.
- I did not take out every individual prose correction or establish the exact failure set of every mutation in a fully populated scratch checkout. One scratch mutation driver stopped after a duplicate scratch-directory name; its remaining results were not reported.
- I did not exhaustively test all JSON field splits, partial-output forms, filesystem races, or process-stop interleavings. A 10 MB unrelated string took about 0.006 seconds in the local path-removal probe; that is not a general performance bound.

## Loosening answers
LOOSENING-CHECK 8adb31a1da91: not a loosening
LOOSENING-CHECK bb38527b09a1: not a loosening
LOOSENING-CHECK 6e53692c3a47: finding: malformed timeout output containing a copy path before a result object is treated as measured usage instead of unmeasured
LOOSENING-CHECK a519da72b41b: finding: malformed timeout output can contribute a small measured token count instead of the unmeasured allowance
LOOSENING-CHECK 74fb99d99ff1: finding: malformed stdout prefixed by the copy path can become an accepted success after path removal
LOOSENING-CHECK be2fb7a704a7: not a loosening
LOOSENING-CHECK f343f2ab15e7: not a loosening
LOOSENING-CHECK 5aa7143e0c76: not a loosening
LOOSENING-CHECK b7459e2a4dd0: not a loosening
LOOSENING-CHECK 22d66b7ca2dc: not a loosening
LOOSENING-CHECK 1efb122a59e7: not a loosening
LOOSENING-CHECK b97b8ed86a7c: not a loosening
LOOSENING-CHECK 333f918bbaac: not a loosening
VERDICT: NOT CONVERGED
