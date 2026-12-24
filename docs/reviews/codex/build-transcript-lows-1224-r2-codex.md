<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — MINOR — `scripts/transcript_browser.py`, `pass_account` — FIX-INDUCED: yes.** For a valid report with 59 new titles and one failed title, the account says another Refresh “calls the model again for the 1 that failed.” If 60 newer eligible sections arrive before that Refresh, the next pass can spend its 60-call budget on them and never retry the failed section. The message should describe a possible retry, rather than promise one. I ran `title_sections` twice with synthetic sections and fake in-process calls: the first pass made 59 titles and failed one; the second made 60 calls and left that failed key pending.

**CX-2 — MINOR — `scripts/transcript_browser.py`, `refresh_response` — FIX-INDUCED: no.** If a pass returns a valid report with one new title, then another build holds `LOCK` past `BUILD_WAIT`, the 409 contains the account but does not save it in `STATE`. A reader who disconnects before receiving that response and later loads the old page sees no account of the spent pass. The account should remain available on the subsequently served page. I ran a scratch probe with a synthetic report and a 0.01-second wait: it returned 409 with the account, left `STATE["error"]` as `None`, and served the old fixture page without the account.

## Held

The required suite ran with a temporary HOME and passed **149/149**. Its output includes passing cases 4.29, 4.30, 5.11, the finite-span refusals, single-flight behavior, and process termination checks.

A scratch probe put `<script>` in a build error and `<img>` markup in a pass note. The 500 page bar escaped both; the browser script assigns the response to `textContent`. A synthetic malformed report `{"new": 1}` raises `KeyError` in `pass_account`, but `read_pass` validates child reports before returning them, so I did not establish that this report can reach that function through the real pass path.

`pass_note({"broken": 2})` says “the titles it saved are shown.” This wording does not explicitly claim that any title was saved, although it could be clearer when the child refused before saving. The mutation file contains 156 entries, matching the pin; six additions at the configured 72 seconds each give 432 seconds.

## Not checked

- **A:** I did not run every report shape independently from the report-producing code or establish the status for every odd field. The suite’s report-shape cases passed; the malformed-report probe above was synthetic.
- **B:** I demonstrated one false retry promise, but did not test every circumstance in which Refresh is advised.
- **C:** I simulated loss of the 409 response; I did not run an actual disconnected browser or test an oversized page. I did not exercise every exception after a pass.
- **D:** I tested the page bar with markup and inspected the browser’s `textContent` assignment; I did not execute an injected response in a browser.
- **E:** The suite’s relevant cases passed, but I did not independently exercise every lock-release path or every simultaneous-press interleaving.
- **F:** The suite covered missing, `nan`, and `inf` spans and the duration behavior. I did not independently run zero, negative, huge, or deliberately slow-starting children, or measure the stated slack.
- **G:** I did not break each named case twice on scratch copies, including the older cases they replaced.
- **H:** I checked the count and arithmetic, but did not execute mutations 150–156 individually against their named cases.
- **I:** I did not validate every changed sentence against a running scenario.

## Loosening answers
LOOSENING-CHECK 241823418755: not a loosening
LOOSENING-CHECK a085d7a44b1a: not a loosening
LOOSENING-CHECK 12050da42a8d: not a loosening
LOOSENING-CHECK 25e28ada3d22: finding: a child delayed in startup can begin a call after the old parent-computed wall-clock cutoff
LOOSENING-CHECK c2e986b34e54: not a loosening
LOOSENING-CHECK 3ae914a82c80: not a loosening
LOOSENING-CHECK 856ec688d4f4: not a loosening
LOOSENING-CHECK 7520cc5216ca: not a loosening
LOOSENING-CHECK af7ee4d018ad: finding: a build holding the lock after the pass can release it during the wait, allowing the Refresh to rebuild where master immediately refused
LOOSENING-CHECK 5088c969183f: finding: a build holding the lock after the pass can release it during the wait, allowing the Refresh to rebuild where master immediately refused
LOOSENING-CHECK 122fff25041d: not a loosening
LOOSENING-CHECK 74f8dcfe2769: not a loosening
LOOSENING-CHECK e8e007fd1d9d: not a loosening
LOOSENING-CHECK 9f119d3b0ff1: not a loosening

VERDICT: NOT CONVERGED
