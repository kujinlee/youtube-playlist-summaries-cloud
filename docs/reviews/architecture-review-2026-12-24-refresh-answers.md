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
after the child started. The build list has 6 steps. Every result below came from a probe with a fake binary,
fixture transcripts and a temporary HOME; no model was called.

**"Can a redesign remove it?" Yes.** The untrue sentences of rounds 1 to 3 are predictions or instructions, plus one
word used with two meanings. A sentence about the next press depends on the disk, the cache lock, the call budget and
newer sections, and the account is given only the report. A sentence about what the report holds depends on nothing
else. That is a mechanism defect in the sense of `docs/review-method.md` → *The stop condition*, so another fold of
the words is not owed.

## Evidence

### 1. Which sentences state a fact, and which predict or advise

`pass_account`, `scripts/transcript_browser.py:1334-1349`:

| Sentence (line) | Kind | Does the report hold it? |
|---|---|---|
| "the title pass ran (N new, N failed, …)" (1344) | fact | yes: `report_ok` admits only counts a pass can produce, and the child prints them after its last save (818-819) |
| "N still due" (1344) | fact, wrong word | the number is `pending`, the sections never tried; the failed ones are due as well (round 3) |
| "the titles it saved are kept" (1345) | fact | yes when `new` > 0 |
| "press Refresh again to show them" (1342, 1345) and "… to rebuild the page" (1346) | advice | no: untrue while a child that did not exit holds the cache lock (409), and harmful when the save keeps failing |
| "the failed ones are still due too, and a later pass may call the model again for them" (1347) | prediction | no: rounds 1, 2 and 3 each rewrote this sentence |
| "how many titles it made is unknown (perhaps none), and any it saved are kept" (1341) | fact | yes |
| "· ⚠ note" (1349) | fact | yes, carried from the report |

Round 1 added "another press calls them again"; round 2 found it false under a full call budget and wrote "are still
due too"; round 3 found that contradicts the count beside it. No round found a count wrong (round 3 Claude, *Held* A:
the counts equal the fake binary's calls and the titles on disk in eleven states).

**The facts-only account**, run over twelve report shapes; four of them:

```
the title pass ran (2 new titles saved, 0 calls failed, 3 sections not tried); the page was not rebuilt
the title pass ran (0 new titles saved, 2 calls failed, 0 sections not tried) · ⚠ fixture note; the page was not rebuilt
the title pass FAILED (it did not exit when killed); how many titles it saved is unknown; the page was not rebuilt
the title pass FAILED (its report could not be read: ValueError); how many titles it saved is unknown; the page was not rebuilt
```

Every clause is true in each state the rounds named: the full call budget, two failed and none left, the cache that
cannot be saved, the child that holds the lock. The counted branch has no conditional left.

**What a reader loses.** The instruction to press Refresh again, and the hint that failed titles may be asked for
again. The button is beside the message and is named Refresh; after a 500 the bar says "the page below is from
<time>, NOT fresh" (`page_response`); and the rebuilt page's header says "N FAILED" and "N not yet titled — Refresh
titles up to 60 more" (`titles_line`), where that is true.

**A better shape, compared.** Advice that is correct would need the disk state, the cache lock and the next pass's
queue: a second input, read at another time than the report, which can change before the reader acts. It is longer
and still a prediction. Not recommended.

### 2. A save that keeps failing: words, or a refusal to call?

Probe: the cache path is a directory, one section due, Refresh pressed three times, then once with a failing build.
**Today** each press answers 200 with "the title pass FAILED (exit 1) — any titles it saved are shown" and spends
**1 call** (up to 60 with 60 due); with the failing build, 500 and 1 call. **With one `save_titles` before the first
call** (`pass_main`, before line 813) the answers are the same and each press spends **0 calls**.

**This is wider than round 3 stated**: the loss needs no failing build. Words cannot fix it. **The code should
refuse**: one write of the cache as loaded, under the pass's lock, before `title_sections`. It is the write the pass
does at its end anyway.

- **Cost of words only:** up to 60 calls and 140 s on every press, for as long as the cause lasts.
- **Cost of the write test:** one line and one atomic write per pass. It does not catch a disk that fills during the
  pass; there the first failed save ends the pass, so the loss is at most `TITLE_SAVE_EVERY` (5) plus calls in flight.

### 3. The button shows raw JSON

`BAR` line 1245: `m.textContent='REFRESH FAILED: '+(await r.text())`; the body is `json.dumps(...)`, so a dash arrives
as `\u2014`. **There is one place: this line.** It is the answer's only reader (`explainer-serve.py:4137` passes the
body through). Probe (node): `JSON.parse` the text and use `.error` when it is a string, else the text. A 500 body
shows as "REFRESH FAILED: OSError: x — the title pass … · ⚠ note <b>"; the server's plain-text 400, an HTML body,
`{"ok":false}`, `"x"` and `null` show as the raw text. `textContent` stays, so markup in a note stays text.

### 4. An exception while the pass is read

Probe: `select.select` raises `ValueError` after the child has started. **Today** (`refresh_response` line 1370, the
`except` commented "could not start"): 500 "ValueError: filedescriptor out of range in select()", no word about the
pass. **With `run_pass` catching around `read_pass` only** and returning `{"broken": rc, "raised": "ValueError"}`:
200, the page is rebuilt, its header says the pass FAILED, and the next press titles normally.

**Yes, `run_pass` can return it.** `read_pass` ends the child in its `finally`, so when it raises the child is gone
and `p.returncode` is set (probe: the cache lock and the page lock were free). `start_pass` raising stays an
exception: no child was started, so "could not start" is then true. The account has one input, the report.

## Recommended shape and ordered build list

`pass_account(report)` is pure and has two returns. With counts: "the title pass ran (N new titles saved, N calls
failed, N sections not tried)", the note if any, "; the page was not rebuilt". Without: the first half of `pass_note`,
"; how many titles it saved is unknown; the page was not rebuilt". The 409's prefix shortens to "another build has
held the page for over N s — ", so "not rebuilt" is said once.

**Size.** `pass_account` goes from 18 lines to about 9. `run_pass` gains 4, `pass_main` 1, `pass_note` 2, `BAR` 1; the
409 loses 1. About 2 lines shorter, and the docstring that lists four conditions goes.

**What it misses.** It does not tell the reader what to do, or why a pass failed beyond its exit code (the child's
stderr is discarded). A reader who leaves before the 409 arrives still sees nothing (round 2's declined finding).

**Cases and mutations.** Cases 4.29 and 4.30 keep their shape and get new expected strings, plus one report
(`raised`); case 4.28's substrings still hold. The mutation entry that says kept titles for a pass that made none, and
the one that drops "the failed ones are still due", are **retired with the code they bound**. The entries for "a
failed pass is said to have run", "the note is dropped" and the 409 after a pass are re-bound. Four are added. 156
becomes 158; the growth log gains 2 × 72 s = 144 s.

**Build list, test-first, each step red before green:**

1. **The account.** New expected strings in cases 4.29 and 4.30; rewrite `pass_account`; shorten the 409 prefix.
   Mutation: the account drops "the page was not rebuilt".
2. **The write test.** One new case, a real child and a fake binary, two inputs: a writable cache (calls > 0, titles
   on disk) and a cache path that is a directory (0 calls on each of two presses). Then the one line in `pass_main`.
   Mutation: the line removed.
3. **The read that raises.** New case: `read_pass` raises after a real child started; `run_pass` returns
   `{"broken": …, "raised": …}`, the child is gone, both locks are free, the note names it. Then the `try` in
   `run_pass`, the clause in `pass_note`, and the comment at line 1371. Mutation: the exception raised again.
4. **The button.** New jsdom case on the served page: a JSON answer shows its `error` with real dashes, a plain-text
   answer as it is. Then the line in `BAR`. Mutation: back to `r.text()` alone.
5. **The books.** Retire two entries, re-bind three, pin 158 in `expected_mutations.py`, append the growth row, update
   the stated case count, run `check-plan-code.py --anchors .`.
6. **Docstrings.** `pass_account`, `refresh_response`, `pass_main` and `run_pass` state the four decisions listed
   below. No sentence in them describes a later press.

## What is not decided

| Question | Recommendation |
|---|---|
| Does the account carry "the page was not rebuilt", or each caller? | The account: one place, and the button's message after a 500 has no other source for it. |
| After a read that raised, does the Refresh rebuild (200) or answer 500? | Rebuild, as after every other failed pass; the header names the failure. |
| Should the child say WHY it could not save, in place of "exit 1"? | Not here. File a backlog row: it needs a new report shape, and the exit code is true. |
| 144 s more in the mutation sweep | Accept: four behaviours, one entry each; two entries go. |
| Keep the 409's account for the next page view (round 2, declined) | Stay declined, for the round 2 ruling's reason. |

**Decided in this component and not written down until now:**

- `pending` means "never tried"; a failed section is not in it. The docstring at line 1106 still says "still due".
- A pass that cannot save does not stop the Refresh: the page is rebuilt and the answer is 200 (measured above).
- Only a 500 is kept for the red bar (`STATE["error"]`); a 409 is seen once, by the button.
- The account never says what a later press will do. The redesign rests on this rule.

## Stop condition for the redesign's own review

The redesign has failed, and its review stops folding and reports, if a reviewer shows any of these:

1. A report `report_ok` or `read_pass` can produce for which a clause of the account is untrue.
2. A sentence in `pass_account`, `_failed` or the 409 that tells the reader what to do or says what a later press
   does. A finding that asks for such a sentence back is answered by this document, not by a fold.
3. A press that starts a model call while the cache cannot be written at the start of the pass.
4. An answer of `refresh_response` whose `error` the button shows with JSON escapes in it.
5. A Refresh in which a child was started and the answer says nothing about the pass.

A wording finding that changes no clause's truth is at the prose floor: fix it once, without a round.

**Not checked:** a real browser; Linux; a real model call; the full mutation sweep; a disk that is really full (a
directory in the cache's place and a build made to raise stood in). The prototypes ran on a scratch copy, now removed.
