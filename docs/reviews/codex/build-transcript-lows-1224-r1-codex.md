<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — MAJOR — [refresh_response](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-transcript-lows-1224/scripts/transcript_browser.py:1361).** With titling on, a pass that returns `{"new": 1, "failed": 0, "pending": 0}`, followed by a build that raises, returns only `500 {"error": "RuntimeError: fixture build failed"}`. The response hides the pass’s result even though a title was saved. It should also report that the pass ran and what it made, so the user can distinguish a failed rebuild from a Refresh that spent no calls. I ran this with a controlled pass report and a raising build; no model was called.

**CX-2 — MINOR — [pass_unshown](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-transcript-lows-1224/scripts/transcript_browser.py:1326).** With a child that exits 2 before calling the model—for example, because titling was switched off after the initial check—and a build lock held past the wait, the response says “the title pass ran” and “the titles it saved are kept.” No title was necessarily attempted or saved. The message should distinguish a failed or refused child from a completed pass and avoid asserting saves whose existence is unknown. I ran `refresh_response` with `{"broken": 2}` and a controlled held lock; it produced that wording. The same probe with a zero-call report also says “the titles it saved,” despite reporting zero new titles.

The required self-test **ran: 145/146 passed**. Case 4.21 returned a limit report instead of its expected deadline report under load. An isolated rerun with the suite’s three-section fixture shape and a harmless fake passed in 0.51 seconds, with no fake call started. All changed cases passed in the full run.

## Held

- With titling off and the lock held, the controlled request returned the original bare 409 without starting a pass. A controlled pass exception returned 500; a `busy` report returned the title-pass 409.
- The page script has no explicit fetch timeout. It disables the button until the response or a fetch error, so the same button cannot issue a second press meanwhile. The server uses `ThreadingHTTPServer`; other requests can proceed, while a first GET without a page can independently wait up to `BUILD_WAIT`.
- Five measured Python interpreter startups took 0.088–0.112 seconds on this machine, below the three-second margin. That measurement does not establish a worst-case startup bound.
- The repository search found old names in historical review and plan records, the historical sweep-growth row, and the still-open backlog row.

## Not checked

- I did not complete the requested two independent breaks for each named case, run the five mutation entries, or verify the mutation pin and sweep price experimentally.
- I did not run all concurrent Refresh, client-disconnect, sleep-clock, span-boundary, or delayed-start comparisons. In particular, I cannot establish from this review whether every ordering avoids duplicate passes or whether case 2.11’s cleanup is safe against PID reuse.
- The full suite was not green on its first run; the isolated rerun above narrows the timing failure but is not a second full-suite pass.

## Loosening answers
LOOSENING-CHECK 241823418755: not a loosening
LOOSENING-CHECK a085d7a44b1a: not a loosening
LOOSENING-CHECK 12050da42a8d: not a loosening
LOOSENING-CHECK 25e28ada3d22: finding: child startup time no longer reduces the cutoff, so a call can start after the former absolute cutoff
LOOSENING-CHECK c2e986b34e54: not a loosening
LOOSENING-CHECK 3ae914a82c80: not a loosening
LOOSENING-CHECK 7520cc5216ca: not a loosening
LOOSENING-CHECK af7ee4d018ad: finding: a build holding the lock after the pass can release it during the wait and let the Refresh build, where master immediately refused it
LOOSENING-CHECK 5088c969183f: finding: a build holding the lock after the pass can release it during the wait and let the Refresh build, where master immediately refused it
LOOSENING-CHECK 74f8dcfe2769: not a loosening
LOOSENING-CHECK e8e007fd1d9d: not a loosening
LOOSENING-CHECK 9f119d3b0ff1: not a loosening

VERDICT: NOT CONVERGED
