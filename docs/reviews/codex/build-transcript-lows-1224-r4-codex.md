<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — MINOR — A pass account can contradict its own count.**  
[scripts/transcript_browser.py:691](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-transcript-lows-1224/scripts/transcript_browser.py:691), `load_titles` and `pass_account`. With a malformed cache and two distinct fixture titles due, I ran `load_titles`, then `title_sections` with a zero call budget, then passed its report to `pass_account`. `report_ok` accepted the report, but the account said both **“2 titles not tried”** and **“every title is made again.”** The note should state the cache-read failure without claiming that every title was remade. This meets redesign stop condition 1 and carries a prediction under condition 2. **FIX-INDUCED: yes** for carrying the note into the new facts-only account, introduced by `af511d4fe`; the inaccurate note itself predates the redesign, from `b65564386`.

**CX-2 — MAJOR — The initial save can destroy a good unreadable cache before any call.**  
[scripts/transcript_browser.py:808](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-transcript-lows-1224/scripts/transcript_browser.py:808), `pass_main`. I created a valid one-entry fixture cache with mode `000` in a writable scratch directory. `load_titles` returned an empty cache and a `PermissionError` note; the new initial `save_titles` atomically replaced the valid file with an empty cache. If the pass is then stopped, the old titles are already lost. An unreadable cache should not be overwritten as though it were absent. **FIX-INDUCED: yes**, `a3cf16c49` moves this destructive replacement before the first call. The older code could also overwrite an unreadable cache at its final save.

**CX-3 — MINOR — A pass with nothing due now has an extra failure point.**  
[scripts/transcript_browser.py:808](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-transcript-lows-1224/scripts/transcript_browser.py:808), `pass_main`. On scratch copies of the base and current code, I ran an empty fixture pass with a stand-in writer that succeeds once and raises `OSError` on its second write. The base returned 0 after one write; the branch raised after two. A pass with no call to protect should not fail solely because it performs the redundant additional write. **FIX-INDUCED: yes**, `a3cf16c49`.

**CX-4 — MINOR — Case 4.21 can fail when the product honors its limit.**  
[scripts/transcript_browser.py:2570](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-transcript-lows-1224/scripts/transcript_browser.py:2570), case 4.21. With its one-second limit and fixture input, an unmodified scratch control returned `stop: deadline`; a scratch copy with a 1.2-second delay at the initial save returned `{"limit": true}`, with no fake-model marker. The parent correctly stopped the child, but the case’s expected report went red. A busy CI runner can produce the same result through scheduling or slow I/O. The full suite’s case passed at load 36. **FIX-INDUCED: yes, as a worsening**: the one-second race predates this branch (`b65564386`), while `a3cf16c49` adds work inside that same interval.

## Held

The required self-test ran with a temporary HOME: **152/152 passed**, including the jsdom cases. No real model or transcript was used, and no repository file was changed.

For redesign stop conditions:

1. I enumerated the producers in `report_ok` and `read_pass`: counted reports, `busy`, limit, nonzero or missing report, oversized report, unreadable exit, invalid shape, and the new read-exception report. The constructed counted report in CX-1 refutes the condition. `busy` is handled by the Refresh before `pass_account`.
2. I inspected the account and ran the report probe. The account’s fixed text gives no advice, but the carried cache note makes the prediction described in CX-1.
3. Suite case 4.31 ran a writable fixture and two presses with a directory at the cache path: the refused writes started no fake calls.
4. I executed the button’s actual error-handling expression with plain text, an object without `error`, numeric `error`, `null`, and a string containing a dash and markup. It displayed the appropriate text and re-enabled the button. Suite case 5.12 also passed under jsdom.
5. Suite case 4.32 injected a read exception after a child started and observed the rebuilt 200 response naming the failed pass. My separate stand-in child probe confirmed that `ValueError` became a failure report, while `KeyboardInterrupt` and `SystemExit` propagated; all three children were reaped and their stdout pipes closed.

For E, suite cases P3 and 4.26 passed: a second overlapping pass was busy without another fake call, and a Refresh presented with the held page lock was refused before its pass. The suite’s HTML escaping cases, including the hostile-title jsdom case, passed.

For H, the manifest contains **158** entries, matching the pin. All 20 new or changed entries’ edit anchors occur exactly once. The three subject-specific sweep rows total **936 seconds**, matching the net growth of 13 entries at 72 seconds each. This arithmetic does not establish that each mutant is killed by its named case.

## Not checked

- **A:** I did not exhaust every possible report value or every failure point after child start; the enumeration and probes above cover the reported shapes, with CX-1 refuting the universal claim.
- **B:** I did not test every cache shape or actual half-written filesystem state. CX-2 and CX-3 refute the stated guarantees.
- **C:** I did not inject failures in cleanup itself or exhaust every pipe/process failure path.
- **D:** I did not independently exercise every route by which text reaches HTML; the suite’s escaping and jsdom cases passed.
- **E:** I did not exhaust all possible simultaneous scheduling interleavings.
- **F:** I did not run two distinct scratch-copy breaks for every new or changed case. This remains a review gap.
- **H:** I did not execute every new or changed manifest mutant and verify that its named case, specifically, turned red. This remains a review gap.
- **I:** I did not validate every changed sentence for truth and readability. CX-1 identifies one false carried sentence.

## Loosening answers
LOOSENING-CHECK 241823418755: finding: a pass supplied a finite title-span can proceed without the title-end master required
LOOSENING-CHECK a085d7a44b1a: finding: a pass supplied a finite title-span can proceed without the title-end master required
LOOSENING-CHECK 12050da42a8d: finding: a pass supplied a finite title-span can proceed without the title-end master required
LOOSENING-CHECK 25e28ada3d22: finding: a slow child startup can allow a call after the parent-relative wall-clock cutoff master enforced
LOOSENING-CHECK c2e986b34e54: finding: a slow child startup can allow a call after the parent-relative wall-clock cutoff master enforced
LOOSENING-CHECK 3ae914a82c80: not a loosening
LOOSENING-CHECK 856ec688d4f4: not a loosening
LOOSENING-CHECK 7520cc5216ca: finding: a Refresh whose pass ran can wait for the page lock and succeed where master immediately returned 409
LOOSENING-CHECK e40a6db619cf: finding: a read exception after the child starts can now yield a rebuilt 200 response where master returned 500
LOOSENING-CHECK af7ee4d018ad: finding: a Refresh whose pass ran can wait for the page lock and succeed where master immediately returned 409
LOOSENING-CHECK 5088c969183f: finding: a Refresh whose pass ran can wait for the page lock and succeed where master immediately returned 409
LOOSENING-CHECK 122fff25041d: not a loosening
LOOSENING-CHECK 74f8dcfe2769: not a loosening
LOOSENING-CHECK e8e007fd1d9d: not a loosening
LOOSENING-CHECK d0bd8c928006: not a loosening
LOOSENING-CHECK 9f119d3b0ff1: finding: a pass supplied a finite title-span can proceed without the title-end master required
VERDICT: NOT CONVERGED
