# Architecture review — `refresh-answers`: what a Refresh says after a title pass whose page was not rebuilt (2026-12-24)

**Armed by thrashing**, not by a count: round 2's finding (the account promised what the next Refresh does) came from
round 1's fold, and round 3's first finding ("0 still due", then "the failed ones are still due too") came from round
2's. Subject: `scripts/transcript_browser.py` at `8a4bd5d34` (branch `build-transcript-lows-1224`): `pass_account`,
`pass_note`, `_failed`, `refresh_response`, `run_pass` and the button's script in `BAR`. Backlog #973 and backlog
#975 held in every round and are not reopened.

## Summary

**Verdict: REDESIGN, and a small one. The account states facts the report holds and advises nothing.** Four changes,
each in one place: (1) `pass_account` gives the counts, each under one word, the note, and that the page was not
rebuilt; (2) the pass child writes the cache once before its first call, so a cache that cannot be written costs no
call; (3) the button's script shows the answer's `error` field; (4) `run_pass` returns a report when the read raises
after the child started. The build list has 6 steps. Every number below came from a probe with a fake binary,
fixture transcripts and a temporary HOME; no model was called.

**"Can a redesign remove it?" Yes.** Rounds 1 to 3 found six untrue sentences. Five of them are a prediction or an
instruction; the sixth is one word used with two meanings. A sentence about the next press depends on the disk, the
cache lock, the call budget and newer sections, and the account is given only the report. A sentence about what the
report holds depends on nothing else. That is a mechanism defect in the sense of `docs/review-method.md` → *The stop
condition*, so another fold of the words is not owed.

## Evidence

### 1. Which sentences state a fact, and which predict or advise

`pass_account` at `scripts/transcript_browser.py:1334-1349`, sentence by sentence:

| Sentence (line) | Kind | Does the report hold it? |
|---|---|---|
| "the title pass ran (N new, N failed, …)" (1344) | fact | yes: `report_ok` admits only counts a pass can produce, and the child prints them after its last save (818-819) |
| "N still due" (1344) | fact, wrong word | the number is `pending`, the sections never tried; the failed ones are due as well (round 3, first finding) |
| "the titles it saved are kept" (1345) | fact | yes when `new` > 0 |
| "press Refresh again to show them" (1342, 1345) | advice | no: untrue while a child that did not exit holds the cache lock (409), and harmful when the save keeps failing |
| "press Refresh again to rebuild the page" (1346) | advice | no: the same two states |
| "the failed ones are still due too, and a later pass may call the model again for them" (1347) | prediction | no: this is the sentence rounds 1, 2 and 3 each rewrote |
| "how many titles it made is unknown (perhaps none), and any it saved are kept" (1341) | fact | yes |
| "· ⚠ note" (1349) | fact | yes, carried from the report |

The history agrees. Round 1 added "another press calls them again"; round 2 found it false under a full call budget
and replaced it with "are still due too"; round 3 found that contradicts the count beside it. Each rewrite was of an
advice or prediction sentence. No round found a count wrong (round 3 Claude, *Held* A: the counts equal the fake
binary's calls and the titles on disk in eleven states).

**The facts-only account, run over twelve report shapes** (prototype in a scratch file, since removed):

```
the title pass ran (2 new titles saved, 0 calls failed, 3 sections not tried); the page was not rebuilt
the title pass ran (0 new titles saved, 2 calls failed, 0 sections not tried); the page was not rebuilt
the title pass ran (2 new titles saved, 0 calls failed, 0 sections not tried) · ⚠ fixture note; the page was not rebuilt
the title pass ran past its 140 s limit and was ended; how many titles it saved is unknown; the page was not rebuilt
the title pass FAILED (it did not exit when killed); how many titles it saved is unknown; the page was not rebuilt
the title pass FAILED (its report could not be read: ValueError); how many titles it saved is unknown; the page was not rebuilt
```

Every clause is true in each state the three rounds named: the full call budget, two failed and none left, the cache
that cannot be saved, the child that holds the lock. There is no conditional left in the counted branch.

**What a reader loses.** The instruction to press Refresh again. The button is beside the message and is named
Refresh, and after a 500 the bar already says "the page below is from <time>, NOT fresh"
(`page_response`). The reader also loses the hint that failed titles may be asked for again; the rebuilt page's own
header says "N FAILED" and "N not yet titled — Refresh titles up to 60 more" (`titles_line`), where it is true.

**A better shape, compared.** An account that advises correctly would need the disk state, the cache lock and the
queue of the next pass. That is a second input, read at a different time from the report, and it can change before the
reader acts. It is longer and still a prediction. Not recommended.

### 2. A save that keeps failing: words, or a refusal to call?

Probe: the cache path is a directory, one section due, Refresh pressed three times, then once with a failing build.

| | Answer | Calls per press |
|---|---|---|
| Today | 200, the header says "the title pass FAILED (exit 1) — any titles it saved are shown" | **1 each press** (up to 60 with 60 due) |
| Today, build fails too | 500 with the account | 1 |
| With one `save_titles` before the first call (`pass_main`, before line 813) | the same answers | **0 each press** |

**This is wider than round 3 stated.** The loss does not need a failing build: with a working build the answer is 200
and each press still spends the calls and keeps none. Words cannot fix that, because the reader is not told to stop
and should not have to be. **The code should refuse**: one write of the cache as loaded, under the pass's lock, before
`title_sections`. It is the write the pass already does at its end, so it changes nothing on disk that the end would
not.

- **Cost of words only:** up to 60 calls and 140 s on every press, for as long as the cause lasts.
- **Cost of the write test:** one line and one atomic write per pass. It does not catch a disk that fills during the
  pass; there the first failed save ends the pass, so the loss is bounded by `TITLE_SAVE_EVERY` (5) plus the calls
  in flight.

### 3. The button shows raw JSON

`BAR` line 1245: `m.textContent='REFRESH FAILED: '+(await r.text())`, and the body is `json.dumps(...)`, so a dash
arrives as `\u2014`. **There is one place: this line.** It is the only reader of the answer; `explainer-serve.py:4137`
passes the body through. Probe (node): take the text, try `JSON.parse`, use `.error` when it is a string, else the
text. A real 500 body shows as "REFRESH FAILED: OSError: x — the title pass … · ⚠ note <b>"; the server's plain-text
400 ("expected a JSON object"), an HTML body, `{"ok":false}`, `"x"` and `null` each show as the raw text.
`textContent` is kept, so markup in a note stays text.

### 4. An exception while the pass is read

Probe: `select.select` raises `ValueError` after the child has started.

| | Answer |
|---|---|
| Today (`refresh_response` line 1370, the `except` whose comment says "could not start") | 500 "ValueError: filedescriptor out of range in select()", no word about the pass |
| `run_pass` catches around `read_pass` only and returns `{"broken": rc, "raised": "ValueError"}` | 200, the page is rebuilt, the header says the pass FAILED; the next press titles normally |

**Yes, `run_pass` can return it.** `read_pass` already ends the child in its `finally`, so when it raises the child is
gone and `p.returncode` is set (probe: the cache lock and the page lock were both free). `start_pass` raising stays an
exception: no child was started, so "could not start" is then true of the `except` that keeps it. The account has one
input, the report. `pass_note` gains one clause for `raised`.

## Recommended shape and ordered build list

`pass_account(report)` is pure and has two returns: for a report with counts, "the title pass ran (N new titles saved,
N calls failed, N sections not tried)", the note if any, "; the page was not rebuilt"; for any other report, the first
half of `pass_note`, "; how many titles it saved is unknown; the page was not rebuilt". The 409's own prefix shortens
to "another build has held the page for over N s — ", so "not rebuilt" is said once.

**Size.** `pass_account` goes from 18 lines to about 9. `run_pass` gains 4, `pass_main` 1, `pass_note` 2, `BAR` 1;
the 409 loses 1. Net about 2 lines shorter in code, and the docstring that lists four conditions goes.

**What it misses.** It does not tell the reader what to do. It does not say why a pass failed beyond its exit code
(the child's stderr is discarded). A reader who leaves before the 409 arrives still sees nothing (round 2's declined
finding; unchanged). A real browser was not run.

**Cases and mutations.** Case 4.29 and case 4.30 keep their shape and get new expected strings, plus one report
(`raised`). Case 4.28's substrings still hold. Mutation entries: the one that says kept titles for a pass that made
none, and the one that drops "the failed ones are still due", are **retired with the code they bound**. The entries
for "a failed pass is said to have run", "the note is dropped" and the 409 after a pass are re-bound to the new text.
Four are added (below). 156 becomes 158; the growth log gains 2 × 72 s = 144 s.

**Build list, test-first, each step red before green:**

1. **The account.** Change case 4.29's and case 4.30's expected strings to the facts-only sentences; rewrite
   `pass_account`; shorten the 409 prefix. Add a mutation: the account drops "the page was not rebuilt".
2. **The write test.** New case, a real child and a fake binary, two inputs in one case: a cache that can be written
   (calls > 0, titles on disk) and a cache path that is a directory (0 calls on each of two presses). Then the one
   line in `pass_main`. Mutation: the line removed.
3. **The read that raises.** New case: `read_pass` made to raise after a real child started; `run_pass` returns
   `{"broken": …, "raised": …}`, the child is gone, both locks are free, and the note names it. Then the `try` in
   `run_pass` and the clause in `pass_note`; correct the comment at line 1371. Mutation: the exception re-raised.
4. **The button.** New jsdom case on the served page: a JSON answer shows its `error` with real dashes; a plain-text
   answer shows as it is. Then the line in `BAR`. Mutation: back to `r.text()` alone.
5. **The books.** Retire the two entries, re-bind three, pin 158 in `expected_mutations.py`, append the growth row,
   update the suite's stated case count, run `check-plan-code.py --anchors .`.
6. **Docstrings.** `pass_account`, `refresh_response`, `pass_main` and `run_pass` say the four decisions of the last
   section. No sentence in them describes a later press.

## What is not decided

| Question | Recommendation |
|---|---|
| Should the account carry "the page was not rebuilt", or each caller? | The account. One place, and the button's message after a 500 has no other source for it. |
| After a read that raised, should the Refresh go on to rebuild (200) or answer 500? | Rebuild. It is what every other failed pass does, and the header names the failure. |
| Should the child say WHY it could not save, in place of "exit 1"? | Not in this redesign. File a backlog row: it needs a new report shape, and the exit code is true. |
| 144 s more in the mutation sweep | Accept: four behaviours, each with one entry; two entries go. |
| Keep the 409's account for the next page view (round 2, declined) | Stay declined, for the reason the round 2 ruling gives. |

**Decided in this component and not written down until now:**

- `pending` means "never tried"; a failed section is not in it. The page's header and the account must use one word
  for it. The code comment at line 1106 still says "still due".
- A pass that cannot save does not stop the Refresh: the page is rebuilt and answers 200 (measured above).
- Only a 500 is kept for the red bar (`STATE["error"]`); a 409 is seen once, by the button.
- The account never says what a later press will do. This is the rule the redesign rests on, and it belongs in
  `pass_account`'s docstring.

## Stop condition for the redesign's own review

The redesign has failed, and the review stops folding and reports, if a reviewer shows any of these:

1. A report shape `report_ok` or `read_pass` can produce for which a clause of the account is untrue.
2. A sentence in `pass_account`, `_failed` or the 409 that tells the reader what to do or says what a later press
   does. A finding that asks for such a sentence back is answered by this document, not by a fold.
3. A press that starts a model call while the cache cannot be written at the start of the pass.
4. An answer of `refresh_response` whose `error` the button shows with JSON escapes in it.
5. A Refresh in which a child was started and the answer says nothing about the pass.

A finding about wording that changes no clause's truth is a prose-floor finding: fix it once, without a round.

## Not checked

A real browser; Linux; a real model call; the full mutation sweep; a disk that is really full (a directory in the
cache's place and a build made to raise stood in for it). The prototypes ran on a scratch copy and are not in this
commit.
