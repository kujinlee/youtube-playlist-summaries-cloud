Reviewed head: 08aa73e4be955980af68ab4831f1906db118ef05

# Round 6 — `comp-suite-s3-types` — Claude half (the r5 fold, `6dcf9fc2..08aa73e4`)

<!-- head: 08aa73e4be955980af68ab4831f1906db118ef05 -->

**Header deviation.** The brief asked for `<!-- head: … -->` as the first line. `record-review-verdict.py` reads only
an exact `Reviewed head: <full sha>` first line (its `HEAD_LINE`) and refuses anything else, so the first line is in
that form. The comment the brief asked for is on line 5.

**The mandate was adversarial.** I tried to refute the r5 fold, which replaced `(?i:` with `(?ai:` in both
state-word groups and added case 9.10b. This is round 6, past the round cap (`docs/review-method.md` §0 Q4c), so
every finding below that is not a BLOCKER is reported for FILING.

**What holds:**
- On the real corpus, no document is misread and nothing crashes.
- `(?ai:` closes case folding for every state word. I checked by substituting every non-ASCII code point at every
  letter position, against the compiled `APPROVAL`, and none of them matched.
- `approval()` and `parse_status()` agree on every case variant I tried.

**What I found:** two Low findings and one Info, all filed and none a BLOCKER.
- **CL6-L1:** case 9.10b's "independent enumeration" is narrowed at its assertion step by a hand-written map, and
  one lookalike it enumerates is never asserted.
- **CL6-L2:** a third Unicode-semantics hole, in `str.splitlines()` rather than in the regex flags.
- **CL6-I1:** a precision gap in the docstring's digit rule. The `re.ASCII` remedy that the architecture review
  pre-committed to would also invert that rule.

## Findings

**CL6-L1 — Low; BLOCKER: no.** `scripts/check-goal-status.py:1064-1066` (case 9.10b's third element).

**The problem.** The enumeration is complete. The assertion over it is not.
- `_look` finds exactly the four code points that Python's literal `(?i:<letter>)` equates to an ASCII letter:
  U+0130, U+0131, U+017F and U+212A. I checked this against an independent enumeration, `(?i:l)` run over every
  code point for each letter: the two sets are equal, and no `(?i)[a-z]` hit is left unattributed. `_spoof`
  therefore builds 6 words.
- The assertion keeps only the words where `w.lower().translate({0x17f, 0x212a, 0x131, 0x130})` gives back a state
  word.
- `'shİpped'.lower()` is `'shi\u0307pped'`: U+0130 lowercases to two code points. The `0x130` entry of the map
  never fires, so the word fails the filter.
- Result: **`shİpped` is enumerated and never asserted.** Measured: 6 spoof words, 5 asserted, dropped
  `['shİpped']`.
- This matches the architecture review's control list (`needſ-you`, `obſolete`, `parKed`, `shıpped`, `ſhipped`),
  which also omits it. The test comment `(today ſ, K, İ, ı)` claims İ is covered.

**Why it matters beyond this one word.** The translate map is a hand-written copy of today's fold table.
- A lookalike added in a future Python would be enumerated by `_look` and then dropped by the same filter, without
  any error.
- The only guard is `len(_look) >= 4`. That is a count, not an identity.
- So the "independent of the code" property holds at enumeration and is lost at assertion.

**Today's impact.** `shİpped` does not read approved: `(?ai:` refuses it, as I measured.

**Failure input.** Restore `(?i:` and neutralise the four hand-picked words. `✅ shİpped — APPROVED by the owner
2026-12-03` then reads approved, and the enumerated part of 9.10b does not name it.

**Fix.**
1. Carry the marker in the comprehension instead of recovering it afterwards. For example:
   `_spoof = {(mk, w[:k]+c+w[k+1:]) for c,l in _look for mk, ws in (("🟠", ALIVE_WORDS), *((m,(s,)) for m,s in STATES.items() if m != "🟠")) for w in ws for k … if w[k].lower()==l}`
2. Assert over every pair, with no filter.
3. Add an identity check that the set of asserted words equals `_spoof`.

**CL6-L2 — Low; BLOCKER: no.** This is a third Unicode-semantics leak, and it sits in the line splitter, not in the
regex. The sites are `scripts/check-goal-status.py:215` (`parse_status`), `:468` (`approval`) and
`scripts/goal-tree.py:2169`. All three run `"\n".join(text.splitlines()[:HEAD_LINES])`, three copies of one
expression.

**The cause.** `str.splitlines()` ends a line at `\x0b \x0c \x1c \x1d \x1e \x85 \u2028 \u2029`, as well as at
`\n` and `\r`. CommonMark ends a line only at LF, CR or CRLF. So a line that a reader sees as one line is two lines
to all three readers.

**Measured inputs.** Every one of the 8 non-LF separators reads APPROVED, and `parse_status` reads them as
`shipped`:
- `**Status:** ✅ APPROVED by the owner 2026-12-03\u2028:00 rc` reads `2026-12-03`. The docstring says a token run
  into `:00` is not a token; here the renderer shows `2026-12-03:00 rc` on one line.
- `prose \x0c**Status:** ✅ APPROVED by the owner 2026-12-03` is mid-paragraph text to a renderer. All three
  readers promote it to the Status line, and it reads approved.
- The same holds for `\x0b \x1c \x1d \x1e \x85 \u2029`. `\r` is a real Markdown line end, so it is correct.

**Corpus impact.** None: no head window under `docs/` contains any of these code points.

**Bearing on the architecture review's refute condition.** I flag this for the coordinator. It is the same class:
Python's Unicode semantics leaking into a grammar stated in ASCII terms. Compiling with `re.ASCII` **would not
close it**, because the leak is in `str.splitlines`.

**Fix.**
1. Add one shared helper in `check-goal-status.py`, for example
   `status_value(text) -> str | None = STATUS_LINE.search("\n".join(text.split("\n")[:HEAD_LINES]))`. Strip a
   trailing `\r` per line.
2. Make all three callers read it. This also removes the three-copy expression.
3. Either refuse the other separators inside the value or treat them as ordinary characters. Treating them as
   ordinary makes `2026-12-03\u2028:00` fail `_TOKEN_END`.
4. Add a case for `\u2028` and one for `\x0c` mid-line.

**CL6-I1 — Info; BLOCKER: no.** Two points about `scripts/check-goal-status.py:431` (`(?! \d)`) and the docstring
line "A space and a digit (of any script) after the date must be this time".

1. **The docstring overstates "digit".** `\d` is Unicode category Nd only, so a non-decimal digit passes:
   - `✅ APPROVED by the owner 2026-12-03 ²:00` reads `2026-12-03`, and so does `… 2026-12-03 ²`.
   - `²` has category `No`; `str.isdigit()` is True and `isdecimal()` is False.
   - This is harmless: it is commentary after a bare date, the same shape as bound 5 in the architecture review.
     But the docstring should say "a decimal digit (Unicode Nd)".
2. **The architecture review's pre-committed remedy conflicts with this rule.** "If a third hole is found,
   compile the whole grammar with `re.ASCII`" would turn `(?! \d)` into `(?! [0-9])`. Then
   `… 2026-12-03 ٣` (Arabic-Indic three), which the docstring says must NOT read approved, would read approved.
   If `re.ASCII` is ever adopted, this lookahead has to become an explicit `(?! (?u:\d))`, or
   `(?! [^\W_a-zA-Z])` as a stand-in for the Unicode digit class. The remedy as written is not safe to apply
   mechanically.

## Answers to the brief's questions

**1. `(?ai:` and the enumeration.**
- `(?ai:` closes case folding for the state words. For every ASCII letter and `-`, `(?ai:<l>)` matches no non-ASCII
  code point. Substituting each of the 4 fold lookalikes at every position of every state word, against the
  compiled `APPROVAL`, gives 0 matches.
- 9.10b's enumeration is complete. `re.findall("(?i)[a-z]", …)` finds exactly the set that the literal `(?i:<l>)`
  matches, and it equals my independent per-letter literal sweep. The assertion is not complete (CL6-L1).
- Other constructs:
  - `\s`, `\w` and `\b` do not occur in `APPROVAL` or `STATUS_LINE`.
  - `.` is used only in `STATUS_LINE`'s `(.*)`, bounded by `\n` after the rejoin.
  - `_TOKEN_END` uses literals and `\Z`.
  - Variation selectors: `✅\ufe0e`, a doubled `\ufe0f`, a trailing `\ufe0f`, a ZWJ and combining marks all void
    the token, which is the stricter direction. `\ufe0e` reads open while `parse_status` reads `shipped`; that is
    within the docstring, which names only `\ufe0f`.
  - The one leak outside the regex is CL6-L2.

**2. Agreement.**
- I checked every state word under lower, upper, title, swapcase and mixed hyphen-case variants, after every
  marker. Nothing that `approval()` accepts is read as a different state by `parse_status()`: 0 disagreements.
- The 9.10b spoofs, for example `🟠 needſ-you —`, are now refused by both readers.

**3. Gates.**
- Self-test: 72/72.
- Mutation slice: 40 of 40 killed and attributed, 0 survivors.
- Corpus over 4,496 `.md` files under `docs/`, at head:
  - The same **8 approvals**, with dates `2026-11-11 05:53`, `2026-11-09`, `2026-11-23 21:22`, `2026-11-24 18:46`,
    `2026-11-29 21:10`, `2026-12-03 20:44`, `2026-12-03 20:41` and `2026-12-03 15:48`.
  - Zero `parse_status` differences against `6dcf9fc2`.
- One `approval` difference against `6dcf9fc2`, and it is the fix working: `docs/reviews/codex/comp-suite-s3-types-r5-codex.md`.
  - That file quotes the X5-L1 exploit, `**Status:** 🟠 needſ-you — APPROVED by the owner 2024-02-29`, in a
    fenced block inside its first 18 lines.
  - At `6dcf9fc2` the file read approved (`2024-02-29`); at head it reads `None`.
  - It is not a spec or plan, so no goal page consumes it.
  - It does show the stated bound "a Status line inside a code fence is read": a review that quotes a VALID token
    near its top reads approved.

## Commands run

- `git diff 6dcf9fc2..08aa73e4`. I also read the grammar, `parse_status`, the r5 section of
  `docs/reviews/architecture-review-2026-12-09-s3-approval-reader.md`, the r5 coordinator review and the r5 Codex
  review.
- `python3 scripts/check-goal-status.py --self-test` → `72/72 self-test cases passed`, rc 0.
- `python3 scripts/check-plan-code.py --mutate . --only scripts/check-goal-status.py` → `40 mutation(s), 40 killed,
  40 attributed … 0 survivor(s)`, rc 0.
- Scratch probes, outside the worktree. They import the worktree's script read-only.
  - `…/scratchpad/s3-r6/probe.py`:
    - fold-set completeness, literal sweep against the range sweep;
    - `(?ai:` leak scan over all code points;
    - `APPROVAL` substitution sweep;
    - `approval`/`parse_status` agreement;
    - `splitlines` separators;
    - variation selectors, marks and non-decimal digits.
  - `…/scratchpad/s3-r6/case910b.py`: a verbatim reconstruction of 9.10b's filter, showing `shİpped` dropped.
  - `…/scratchpad/s3-r6/corpus.py`: head against `6dcf9fc2` (via `git show`) over every `docs/**/*.md`, including
    `parse_status`, plus a scan of head windows for the CL6-L2 separators and the fold lookalikes.
- I edited no code. Nothing was pushed and nothing was deleted.

VERDICT: CONVERGED
