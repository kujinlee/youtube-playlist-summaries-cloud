Reviewed head: 7cb4f82f93b7c545374defebdfdbbedafc2674d8

# Round 3, Claude half: transcript fixes (backlog #973, #974, #975)

Every probe used fake binaries, fixture transcripts and a temporary folder. No model was called.

**Suite:** `python3 scripts/transcript_browser.py --self-test` in the worktree with a temporary HOME: 149/149 passed,
rc 0. `check-plan-code.py --anchors .`: every anchor resolves exactly once.

## Findings

### CL-1 — MINOR — the account says "0 still due" and then that the failed ones are still due
- **Where:** `scripts/transcript_browser.py`, `pass_account`.
- **Input:** a pass in which two calls fail and nothing else is due, followed by a rebuild that fails.
- **What happens** (real child, fake binary that exits 3): "the title pass ran (0 new, 2 failed, 0 still due) — press
  Refresh again to rebuild the page (the failed ones are still due too, and a later pass may call the model again for them)".
  The number says none are due, the words in brackets say two are. `pending` counts only the sections never tried.
- **Should happen:** one meaning for "due" in the sentence, for example "2 failed, 0 not tried yet … the failed ones are
  not titled yet; a later pass may call the model again for them". Cases 4.29 and 4.30 pin the present words.
- **FIX-INDUCED:** yes. The words "are still due too" came with 7cb4f82f9.

### CL-2 — MINOR — "press Refresh again" does not work in two states, and in one it spends calls again
- **Where:** `pass_account`, the branch for a pass that gave no counts.
- **Input 1:** the title cache cannot be saved, and the page cannot be rebuilt (a full disk). Probe: the cache path is a
  directory, `build` raises `OSError(28)`, three sections due, Refresh pressed three times.
- **What happens:** each press spends 3 more calls, saves none, and gives the same 500: "… the title pass FAILED (exit 1);
  how many titles it made is unknown (perhaps none), and any it saved are kept — press Refresh again to show them". With
  60 or more sections due, a press can spend up to 60 calls. The advice leads the reader to repeat the loss.
- **Input 2:** `{"broken": None}`, a child that did not exit when killed. The module header says it still holds the cache's
  lock. Probe: the lock held by another descriptor, then a Refresh. It answers 409 "a title pass is already running", so
  the press shows no titles until that child exits.
- **Should happen:** for a failed pass, say that the cause has to be fixed first and that another press may spend more
  calls; for a child that did not exit, say that a Refresh works only once it has.
- **FIX-INDUCED:** no. The advice came with 08fb42139; 7cb4f82f9 left it.

### CL-3 — MINOR — the reader who pressed Refresh sees the account as raw JSON, with codes in place of dashes
- **Where:** `BAR`, `m.textContent='REFRESH FAILED: '+(await r.text())`, with `json.dumps` in `refresh_response`.
- **Input:** any 409 or 500. Probe: the served page run in jsdom, its button clicked, the real 500 body as the answer.
- **What happens:** the bar shows `REFRESH FAILED: {"ok": false, "error": "OSError: … \u2014 the title pass ran (1 new, 1
  failed, 0 still due); the titles it saved are kept \u2014 press Refresh again … \u00b7 \u26a0 note …"}`. The 409 is seen
  only this way: it is not kept for the red bar.
- **Should happen:** the script shows the `error` field of the answer, and the raw text only when it is not JSON.
- **FIX-INDUCED:** no. It is older than this branch, but the account written here is what it garbles.

### CL-4 — MINOR — an exception while the pass is being read gives a 500 with no account
- **Where:** `refresh_response`, the `except` around `run_pass`, whose comment says "a pass that could not start".
- **Input:** `read_pass` raises after the child has started. Probe: 1,100 open files in the server, so `select` refuses the
  child's pipe.
- **What happens:** 500, "ValueError: filedescriptor out of range in select()". Nothing says that a pass was started and
  ended, or that its calls and titles are unknown. The child is ended and the lock is free.
- **Should happen:** the same "how many titles it made is unknown" words when the child had started. Very rare in use.
- **FIX-INDUCED:** no

## Held

- **A, the account is true.** Real passes, each followed by a rebuild made to fail: all titled, nothing due, all fail, the
  failure stop (14 sections: 10 failed, 4 not tried), two and two, the call budget reached, a deadline of 0, an unreadable
  cache (its note is carried), a pass ended at its limit, the switch removed between the test and the child, the cache not
  savable. The counts equal the calls the fake binary logged and the titles on disk. CL-1 is about words, not numbers.
  A pass that exits 0 with no report would read "FAILED (exit 0)". That is true but odd, and `pass_main` does not do it.
  A report without its keys would raise `KeyError`, but `report_ok` refuses such a report first (in the r2 review already).
- **B, the ordinary states.** After the 409 and after the 500, one more press with a working build shows the titles.
- **C, after success.** The page header names the failed or ended pass and says "any titles it saved are shown". True in
  each state tried, also when nothing was saved.
- **D, escaping.** Markup in the build error and in the note, shown in jsdom by the red bar and by the button's script:
  no child element was made and no script ran.
- **E, #974.** The page lock held before the press: 409, 0 calls. Bad `days`: 400, 0 calls. Two presses at once, then six:
  one 200, the others 409, 3 calls for 3 sections. Both locks are free after every probe.
- **F, #975.** `--title-span` 0, -5, -43 and -1e-05: 0 calls, stop "deadline". nan, inf, -inf and missing: refused, exit 2,
  0 calls. 1e300: held to the child's own deadline. Slow start with a hanging binary (limit 19 s, call timeout 10 s, slack
  8 s): starts late by 0, 4 and 7 s still gave a report; 9.5 s late was ended by the parent at 19.0 s. So the "about 8 s"
  is right, and the limit held.
- **G, breaks on scratch copies.** The copies have no `node_modules`, so 9 jsdom cases are red in the control as well; the
  cases below are red in addition to those.

  | Case | Breaks that turned it red |
  |---|---|
  | 4.29 | the old promise about failed ones restored; "unknown (perhaps none)" dropped; a wrong still-due count |
  | 4.30 | the 500 loses its own error; the page's bar loses the account |
  | 5.11 | the 140 s dropped; the plain label with titling on |
  | P7 | "the titles it saved" restored; the limit reported as a broken child |
  | P25 | mutation 138; the span taken from the default limit |
  | P28 | mutation 150; the child ignores the span |
  | 4.25 | mutation 140; nan and inf accepted |
  | 4.23 | mutations 126 and 127, with a valid span supplied (the hole in #975 is closed) |
  | 4.27 | mutation 147; the report not handed to `build` |
  | 2.11 (#973) | the sleeper does not hold the output; no sleeper at all |

- **H, mutations 146 to 156.** Each was run with the whole suite and turned the case it names red. Some also turn a
  neighbour red (for example 152 to 155: 4.30 as well as 4.29), since the two cases share `pass_account`; the named case
  is red in each. 156 entries, 156 distinct names, pin 156. Growth rows: 5 × 72 = 360 s and 6 × 72 = 432 s, both right.
- **I, sentences.** Module header, `child_span`, `run_pass` and the button label agree with the probes. Exceptions: CL-1 to
  CL-3.

## Not checked

- A real browser and a real broken connection; jsdom and direct calls were used.
- Linux, and a machine that sleeps during a pass; only macOS was available.
- A real model call, and the full mutation sweep; both are forbidden here.
- Cases 4.26 and 4.28 were broken only by their manifest mutations (146; 148 and 149), not by breaks of my own.
- The command line's own header after a failed pass is outside this diff.
- `docs/backlog.md` still marks #973, #974 and #975 as open at this head. I did not judge when the PR is to tick them.

VERDICT: CONVERGED
