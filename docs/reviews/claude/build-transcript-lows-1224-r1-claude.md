Reviewed head: 8d7cc391e901559089475e3b9fe5ed14e755f4fa

# Round 1, Claude half: transcript fixes (backlog #973, #974, #975)

Diff base `153bf780c`. Every probe used fake binaries, fixture transcripts and a temporary HOME; no model was called.

**Suite:** `python3 scripts/transcript_browser.py --self-test` in the worktree: 146/146 passed, rc 0, twice (the second
run started at a load average over 200). `check-plan-code.py --anchors .`: every anchor resolves exactly once.

## Findings

### CL-1 — MINOR — the new 409 says a pass ran and titles were saved when neither is so
- **Where:** `scripts/transcript_browser.py`, `pass_unshown`.
- **Input:** a Refresh whose rebuild cannot get the page within `BUILD_WAIT`, with one of these pass reports.
- **What happens** (probe: `refresh_response` driven with the lock taken during the pass, short `BUILD_WAIT`):

| The pass | Calls | Titles saved | The 409 says |
|---|---|---|---|
| `titles.on` removed between the test and the pass; the child refuses, exit 2 | 0 | 0 | "the title pass ran (how many it made is unknown: the title pass FAILED (exit 2)) and the titles it saved are kept … press Refresh again to show them" |
| every call fails | 3 | 0 | "0 new, 3 failed …" and "the titles it saved are kept … to show them" |
| nothing was due | 0 | 0 | "0 new …" and the same promise |
| the title cache is unreadable | 3 | 3 | true, but the report's `note` (every title is made again) is dropped; the next Refresh has an empty `note`, so it is never shown |

- **Should happen:** "the titles it saved are kept … to show them" only when `new` is above 0 or unknown; no "ran" for a
  child that refused to start; the `note` carried along.
- Also: "press Refresh again to show them" starts another pass. Sections that failed are called again (measured: 3 failed
  sections, 3 more calls on the second press). The sentence does not say so.
- **FIX-INDUCED:** no

### CL-2 — MINOR — a build that FAILS after the pass still hides what the pass spent
- **Where:** `refresh_response`, the `except` that returns 500 with `_failed(exc)`.
- **Input:** titling on, 3 sections due, the pass succeeds, then `build` raises `OSError(28)`.
- **What happens:** 500 with only `OSError: [Errno 28] No space left on device`. Three calls were spent and three titles
  saved; the answer mentions neither, and nothing else on the page does.
- **Should happen:** the same account the 409 now gives. This is the one order of events that refutes claim A.
- The behaviour predates this change; it is the same defect as #974 on the neighbouring path.
- **FIX-INDUCED:** no

### CL-3 — MINOR — a slow start now spends a call that is killed and lost, where the old code started none
- **Where:** `child_span`, `pass_main`; the docstring saying startup comes out of `TITLE_END_MARGIN`.
- **Input:** a child whose startup is delayed (a `sitecustomize` sleep), hanging fake binary, limit 19 s, call timeout 10 s.

| Startup delay | Old code | New code |
|---|---|---|
| 0 s | 1 call, `deadline`, 10.4 s | 1 call, `deadline`, 10.4 s |
| 4 s | 0 calls, `deadline`, 4.4 s | 1 call, `deadline`, 14.4 s |
| 9 s | 0 calls, `deadline` | 1 call, killed by the parent at the limit, report `limit`, 19.0 s |

  With a 9 s call that would have succeeded, 9.5 s of startup and limit 18.4 s: old 0 calls; new 1 call spent, 0 saved.
- **How likely:** the real slack is about 8 s (margin 3 s plus the unused `KILL_DRAIN` 5 s). Startup measured
  0.45 to 0.99 s over six runs at a load average near 113. So it is rare.
- **Should happen:** the docstring states what follows once startup exceeds the slack, or startup is counted. A monotonic
  start value passed by the parent would do it, since that clock is shared by processes on macOS and Linux (reasoned,
  not run). The parent still stops the pass at its limit, so this is not a BLOCKER.
- **FIX-INDUCED:** no

### CL-4 — MINOR — the button's promise of 140 s is no longer the longest wait
- **Where:** `BUSY_TITLES`, "Refreshing… (new titles can take up to 140 s)".
- **Input:** a build takes the page during the pass and holds it.
- **What happens:** the request can last up to `TITLE_PASS_BOUND` + `BUILD_WAIT` = 152 + 240 = 392 s, plus the rebuild. The
  text was not changed. The page's own script sets no time limit. If a browser or the reader ends the request first, the
  new 409 text is lost, because it is not stored anywhere (from reading the code; no real browser was timed).
- **Should happen:** the text allows for the wait, or the wait after a pass is shorter.
- **FIX-INDUCED:** no

## Held

- **A, other orders.** Lock held before the pass: 409, no call. Titling off: the old 409, no wait, no pass. Six Refreshes at
  once: one 200, five 409 "already running", 3 calls for 3 sections. A second press while the first waits for the page:
  409, 0 calls. A second pass over the same sections happens only for sections that failed or are still due.
- **B.** While a Refresh waited, a GET of the existing page answered 200 at once, and after release the Refresh returned
  200. `LOCK` was free after every probe, including the raising build. The wait holds no lock and there is no nested lock,
  so no deadlock was found. The first GET, with no page yet, keeps its own `BUILD_WAIT` and then 503.
- **D.** The parent ended every probed pass at its limit; no pass outlived it.
- **E.** Spans 0, tiny and negative: 0 calls, `deadline`. nan, inf, -inf: refused, rc 2. A span longer than the child's own
  deadline is clamped by `min`. Sleep: both processes use the same kind of clock, so both pause alike (reasoned, not run).
- **F.** The old names remain only in records: backlog row #975, review files, a decision-log line, an old growth row.
- **G.** Two breaks or more for each case, each run through the whole suite in a copy:

| Case | Breaks that turned it red |
|---|---|
| 2.11 | a timeout returns a value; the loop ends when the process exits though its output is still open |
| 4.23 | the no-token check removed; the token comparison removed |
| 4.25 | a missing span accepted; nan and inf accepted |
| 4.26 | no lock test before the pass; the pass run before the refusal |
| 4.27 | no wait after the pass; the report not handed to the build |
| 4.28 | the bare 409; "are shown"; "ran" removed; unknown counts given as "0 new"; the lock result ignored |
| P25 | wall-clock cut-off; the span built from the default limit |
| P28 | wall-clock cut-off; a constant span; the span ignored by the child |

  2.11 left no sleeper behind after any run. Its group is signalled while its own sleeper still holds the group id, so a
  foreign group is not hit (reasoned from the code).
- **H.** The five new entries each die by their named case (4.26, 4.27, 4.28, 4.28, P28). The wall-clock one also turns P25
  red, as the brief says. The pin of 150 matches 150 entries with distinct names; 5 x 72 s = 360 s matches the growth row.
- **I.** Changed sentences are true apart from CL-1, CL-3 and CL-4.

## Not checked

- No real browser, no Linux run, no machine sleep, no real model call.
- The full mutation sweep was not run (the brief forbids it); only the five new entries and the breaks above were.
- Timing under heavy load: with five suites at once (load average up to 341), 2.12 and 4.21 were red in every copy, whatever
  the break. Both were green in the two worktree runs and in the unmodified copy, so I attribute it to load and report no finding.
- One break (the 409 returned although the lock was taken) turned 4.11 red and then hung, because it never released the
  lock. I stopped it, so it is not counted above.

VERDICT: CONVERGED
