# Architecture review (Phase 6) — how `check-goal-status.approval` decides a document is approved (comprehensibility suite S3)

Convened 2026-12-09 by rounds 3 and 4 of `comp-suite-s3-types`
(`docs/reviews/coordinator/comp-suite-s3-types-r3-coordinator.md`, *Thrashing or prose floor?*, and
`docs/reviews/coordinator/comp-suite-s3-types-r4-coordinator.md`, *Decision superseded the same hour*). Subject:
`scripts/check-goal-status.py`, component **approval-reader**: `approval()`, its regexes, and the `STATUS_LINE`
it shares with `parse_status`. The spec it serves
(`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`, APPROVED) is not reopened. `CONTEXT.md`
and `docs/adr/` were read first: `CONTEXT.md` has no term for a document's Status (its **Status** is a Job's
lifecycle state, a different thing), and no ADR decides how approval is recorded. ADR-0010 (*documents declare
their anchor*) is the precedent for a declaration read at a fixed place in a document's head, and is applied,
not re-litigated.

This record covers TWO steps of one redesign. The first is already in the tree (`b6d7032b`, the round-3 fold).
The second is the fold that follows this record on the branch. It is written now because the round-3 fold
shipped without an architecture-review document, and round 4 then found the redesign's own edges.

What was RUN for this record: the code reads quoted below; the seven new cases against the `b6d7032b` reader and
against the tightened one; and the corpus re-derivation (*Measured*).

## Verdict — REDESIGN in two steps: approval is one positioned token, and the token is an exact, fully validated shape

**It is a mechanism defect, in the reader.** The test (`docs/review-method.md`, *Can a redesign remove it?*): a
different shape dissolves every finding in the component, measured below.

**The mechanism (rounds 1 to 3).** The first reader looked for the sentence `APPROVED by the owner <date>` in the
Status paragraph, then had to decide whether the prose around it ASSERTS it. That question has no finite answer:
each round's patch named more of the ways prose can not-assert (a negation, a quote, a code span, struck text, a
retraction word, a paragraph bound), and each patch was itself the next finding.

**Step 1, implemented in `b6d7032b`.** Approval is ONE token at ONE position: the Status value BEGINS with
`<marker>[ <state word> —] APPROVED by the owner <date>[ HH:MM]`. Nothing but the state may precede it; whatever
follows is commentary and is never read. The helpers `RETRACTED`, `RETRACTED_WAS`, `RETRACTION`, `_retracted`,
`_enclosed`, `_in_code_span` and `_not_an_assertion` were deleted. A counterexample from rounds 1 to 3 reads
not-approved because it is NOT THE SHAPE, never by a rule about it.

**The mechanism (round 4).** Step 1 fixed WHERE the token is and left WHAT a token is loose at four edges: `\d`
(any script's digits), an end checked only against word characters and `-`, a date and time checked for shape
and not for existence, a state word in one letter case while `parse_status` reads any, and a "Status line" whose
regex crossed a newline. These are one class: the grammar was declared exact and enforced approximately.

**Step 2, the fold after this record.** The grammar becomes exact and every field is validated:

```
<state> APPROVED by the owner YYYY-MM-DD[ HH:MM]<end>
```

| Part | Rule | Closes |
|---|---|---|
| digits | ASCII `0-9` only, in the date and the time | CL4-L1 |
| date | a real calendar day (`datetime.date`) | CL4-L2 |
| time | optional; `00:00` to `23:59`. A space and a digit after the date must BE the time, complete and valid | CL4-L2 |
| `<end>` | the value's end; a space or a tab; one of `,` `;` `(` `—`; or a `.` that ends a sentence | CL4-L2 |
| state word | the marker's own, in any letter case, as `parse_status` reads it; the token's own words stay case-sensitive | CL4-L3 |
| Status value | what follows `**Status:**` on THAT line: `[ \t]*` in `STATUS_LINE`, the one object both readers share | CL4-L4 |

An invalid field VOIDS the token. It is never dropped to rescue the rest: `2026-12-03 25:99` reads not-approved,
not `2026-12-03`.

## The arming evidence

`python3 scripts/check-review-decision.py`, run at `e973bd2d`:

```
ARCHITECTURE_REVIEW — thrashing: 'approval-reader' carried fix-induced findings in r3 and r4
  scope-rank: approval-reader — approval-reader leads by 1 (n1=4 n2=3)
              ranking: approval-reader > send-gate > approval-endpoint > status-paragraphs
```

| Round | Finding | Caused by | What it was |
|---|---|---|---|
| 1 | X-H1 (High), CL-M2 (Medium) | the first reader (not fix-induced) | a quoted or negated sentence, an emphasised negation, a code span and a retraction read approved |
| 2 | CL2-M2 (Medium) | the r1 fold `b70275b4` | its retraction rule fired on a bare `was`: `was APPROVED by the owner …` read open |
| 2 | CL2-L3 (Low) | the r1 fold | the new refusals were missing from the writer rule, and more negation and quote forms passed |
| 3 | X3-H1 (High) | the r2 fold `d71e63f1` (CL2-L3's quote rule) | the paragraph was cut at its blank line BEFORE the quote's closer was looked for, so a quoted example closed a paragraph later read approved |
| 4 | CL4-L1, CL4-L2, CL4-L3 (Low) | the r3 fold `b6d7032b` (the token grammar is new in it) | non-ASCII digits; `.5`, `/04`, `:00`, `12:345`, `2026-13-45`, `25:99`; `🟠 CURRENT —` |
| 4 | CL4-L4 (Low) | not fix-induced: `STATUS_LINE`'s `\s*` predates the branch | a token on the line after a bare `**Status:**` read approved |

Rounds 2 and 3 are thrashing in the first mechanism; rounds 3 and 4 are what the checker reports. The round-4
coordinator first read its four findings as edge tightenings to file under the round cap, and corrected itself
the same hour: they are fix-induced on the facts, and relabelling them would be a self-authored retreat.

The severities fall round over round (High, Medium, High, then four Lows that mis-read no document in the
repository). That is consistent with step 1 having removed the class that produced the Highs. It is not offered
as proof: the stop condition below is.

## Can a redesign remove it?

**The r1 to r3 class: yes, removed, by step 1.** The class is "a reader that must decide whether free prose
asserts approval". A position has no such question. Evidence: case 9.5 holds every r1 to r3 counterexample (26
prose forms plus X3-H1's two) and all read not-approved with no rule about any of them in the code; round 4
tried 52 further crafted inputs and found none that reads approved by standing somewhere else.

**The r4 class: yes, removed, by step 2.** The class is "the token's own edges are looser than its declared
shape". It is finite where the first class was not: the token has five fields (state, date, time, end, and the
line it sits on) and each is now either a closed set written out or a value validated by something that already
knows the answer (`datetime.date`, a range). There is no field left whose check is "looks like".

**Why this is not round 5 of the same patching.** The distinction that matters is whether a fix adds a rule
about the INPUT's meaning or narrows what the token IS. Rounds 1 to 3 added rules about meaning, and an
unanticipated input passed by default. Under a positioned, validated token an unanticipated input fails by
default: it is not the shape. The failing direction also changed. A hole in rounds 1 to 3 was a false APPROVED
(a walkthrough's decision cards closed with no approval); what remains possible now is a real approval written
off-grammar reading OPEN, which the owner sees on the page and the writer rule tells them how to fix.

## Measured (2026-12-09, in the branch's worktree; scratch copies outside the repository)

| # | Claim | Result | How |
|---|---|---|---|
| M1 | each r4 finding is reproduced by a case | 7 new cases (9.7, 9.8, 9.8b, 9.9, 9.9b, 9.10, 9.11); all 7 RED against the `b6d7032b` reader (64 of 71 pass), all green against the tightened one (71 of 71) | the new cases appended to `git show b6d7032b:scripts/check-goal-status.py` in a scratch copy of `scripts/`, then the suite run |
| M2 | the corpus reads the same | 4,493 files under `docs/**/*.md`, none unreadable: 8 approved under `b6d7032b`, the same 8 with the same dates and times under the tightened reader | both `approval()` functions loaded side by side over every file |
| M3 | `parse_status` is unchanged on the corpus by the `STATUS_LINE` change | 0 of 4,493 files differ | the same run, comparing both `parse_status` results |

The 8: marketplace-inventory (2026-11-11 05:53), observed-reach-selection (2026-11-09), goal-node-tree
(2026-11-23 21:22), dashboard-retire (2026-11-24 18:46), explain-plugin-wave-1 (2026-11-29 21:10),
comprehensibility-suite (2026-12-03 20:44), explain-plugin-wave-2 (2026-12-03 20:41), concurrency-control
(2026-12-03 15:48).

Not measured here: the mutation slice and the remaining gates for step 2 (they belong to the fold's commit and
its round-5 review); any document outside `docs/`.

## The two readers of one line

`STATUS_LINE` is one compiled object. `parse_status`, `approval` and goal-tree's NEEDS YOU read
(`scripts/goal-tree.py`, `needs_from_documents`) all search with it, so a change to which text is "the value"
reaches all three at once and they cannot disagree about it. With `[ \t]*` and `(.*)`, a bare `**Status:**`
line is an EMPTY value to all three: `parse_status` answers its existing *`**Status:**` is empty* refusal,
`approval` answers None.

They still differ on the STATE, on purpose and in one direction: `parse_status` is looser (it accepts
`🟠current` with no space, and any text after a non-🟠 marker). So a Status `parse_status` accepts can read
not-approved; the reverse cannot happen for 🟠, where the word is required by both. The bound is stated in
`approval`'s docstring.

## Alternatives, and why not

| Alternative | Verdict |
|---|---|
| File the four Lows under the round cap (the round-4 coordinator's first reading) | the checker arms on the facts; a class left open in a component that has thrashed for three rounds is the pattern this phase exists to stop |
| Patch each input (`re.ASCII`, one more lookahead) and stop | closes the four inputs and leaves "shape, not existence" for the date and time, the next finding of the same class |
| A separate machine field (`**Approved:** 2026-12-03 20:44`) | cleaner to parse, but a second place to state approval beside a Status that also says it, and 8 approved documents to rewrite; the token at the head of the Status value is already a fixed field |
| One regex shared by `parse_status` and `approval` for the state | would make `parse_status` strict for every spec and plan (216 files under `docs/superpowers/specs` and `plans` today) to remove a difference that only fails toward OPEN; out of this branch's scope |

## What the redesign does NOT cover (each with its observation)

1. **A retraction written after an intact token.** `… APPROVED by the owner 2026-12-03, since withdrawn` still
   reads approved. Stated in the docstring and the writer rule, pinned by case 9.6. Round 4 measured that every
   retired document in the repository replaces the HEAD (`⛔ obsolete — …`), which `approval_verdict` reads first.
2. **A Status line inside a code fence or an HTML comment** is read as a Status line, by both readers alike.
3. **Nothing proves the owner wrote the token.** The reader reads a declaration; it does not authenticate it.
4. **The date is a real day, not a plausible one.** `1999-01-01` and a date in the future read approved.
5. **A writer who puts a digit-led remark right after the date** (`… 2026-12-03 3 reviewers`) reads OPEN. No
   document does; the writer rule says what may follow.

## Stop condition

The redesign has failed if a later round finds an input that reads APPROVED and is not the grammar stated in
`approval`'s docstring; or a document on the corpus whose reading changes; or a new rule in `approval` about
what the surrounding prose MEANS. A later finding that a real approval written off-grammar reads open is the
grammar working, and is answered in the writer rule, not in the reader. Round 5 is past the round cap
(`docs/review-method.md` §0 Q4c): a finding there is FILED unless it is a BLOCKER, which for this component is
an unapproved document read as approved, or an approved one read as not, on the real corpus, or a crash.

## What was decided here that was not written down

- A declaration a machine reads is a positioned token with a closed grammar; prose around it is commentary.
  ADR-0010 says this for the anchor. Nothing said it for approval until round 3.
- When a field has the shape of a value (a date, a time), the reader checks the value exists, and an invalid
  field voids the whole token. A reader that drops the bad part and keeps the rest is guessing at intent.
- When two readers read one line, they share the object that finds the line, and any difference between them
  is stated with its direction.

## ⟳ Round 5 — the failure condition above was met, by the regex engine and not by a prose rule

Codex r5 (X5-L1) found an input that reads APPROVED and is not the grammar: `🟠 needſ-you — APPROVED …`, with a long s.
`check-review-decision.py` answers ARCHITECTURE_REVIEW, because rounds 4 and 5 both carry fix-induced findings in
`approval-reader`.

**Can a redesign remove it?** Rounds 4 and 5 found one class: Python's Unicode semantics leaking into a grammar
that is stated as ASCII.
- r4 found `\d` matching any script's digits.
- r5 found `(?i:` case-folding `ſ`, `K` (the Kelvin sign), `İ` and `ı` onto ASCII letters.

Neither is a rule about what prose means, so the strict-token design stands. The class is closed at its source:
- **ASCII matching:** every class in the grammar is an explicit ASCII range or a literal, and the only case-insensitive groups are `(?ai:`.
- **An independent check:** case 9.10b ENUMERATES every non-ASCII code point that Python's case-insensitive match equates to an ASCII letter. It does not use the code's own pattern to find them. It spells every state word with each one and requires the token to be void.
- **Control:** with `(?i:` restored and the case's four hand-picked words neutralised, the enumeration alone goes red and names `needſ-you`, `obſolete`, `parKed`, `shıpped` and `ſhipped`.

**What would refute this:** a later round finding a third Unicode-semantics hole in this grammar, such as `\s`, `\w` or a word boundary, would mean the grammar must be compiled with `re.ASCII` as a whole, and not one group at a time.

## ⟳ Round 6 — the third Unicode hole was in the line splitter, and `re.ASCII` would not have closed it

Claude r6 (CL6-L2) found it. `str.splitlines()` ends a line at `\x0b \x0c \x1c-\x1e \x85 U+2028 U+2029`, so a separator could end the Status value or start a Status line that no Markdown reader sees. The refute condition above named `re.ASCII` as the remedy; it would not touch this hole. The r6 reviewer also measured that applying it mechanically would break the `(?! \d)` rule, which covers digits of any script.

The remedy is the same principle, applied where the text is split:
- **Splitting:** `head_lines` splits only where CommonMark ends a line (LF, CRLF, a lone CR).
- **One splitter:** `parse_status`, `approval` and goal-tree's needs-you re-read all use it, so the two readers cannot disagree about where a line ends.
- **Case 9.12** pins all eight separators for both readers.

The closed list is now: the regex's classes and case folding (r4, r5) and the splitter (r6). Every input boundary of the reader has been named, from bytes to lines to token. A further Unicode hole would have to sit in `STATUS_LINE` or `APPROVAL`'s literal text.
