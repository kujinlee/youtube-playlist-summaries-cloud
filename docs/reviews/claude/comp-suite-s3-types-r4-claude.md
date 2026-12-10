Reviewed head: b6d7032b8351792581efbc5d5f334375d1f45b6a

# Round 4 — `comp-suite-s3-types` — Claude half (the Phase 6 redesign fold, `ae1cc19e..b6d7032b`)

Round 4: from here findings are FILED unless a BLOCKER (`docs/review-method.md` §0 Q4c). A BLOCKER is an unapproved
document read as approved, or an approved one read as not, on the real corpus, or a crash. **None found.**

## What was run (on b6d7032b, in this worktree)

| Check | Result |
|---|---|
| `python3 scripts/check-goal-status.py --self-test` | 64/64 passed, rc 0 (the CANNOT RUN lines printed are fixture cases' expected output) |
| `python3 scripts/explainer-serve.py --self-test` | 516/516 passed, rc 0 |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/check-goal-status.py` | 28 mutations, 28 killed, 28 attributed, 0 survivors, rc 0 (a diagnostic slice) |
| Corpus re-derivation: new `approval()` vs `git show ae1cc19e:scripts/check-goal-status.py`'s, over all 4,491 `docs/**/*.md` | new reads exactly 8 approved; old (on the same text) reads those 8 plus `docs/reviews/codex/comp-suite-s3-types-r3-codex.md`, which is X3-H1's own counterexample, so the redesign is right to drop it |
| 52 crafted inputs through `approval()` and `parse_status()` (script: scratch, not committed) | results below |

The 8 approved, each with the same date/time under both readers: marketplace-inventory (2026-11-11 05:53),
observed-reach-selection (2026-11-09), goal-node-tree (2026-11-23 21:22), dashboard-retire (2026-11-24 18:46),
explain-plugin-wave-1 (2026-11-29 21:10), comprehensibility-suite (2026-12-03 20:44), explain-plugin-wave-2
(2026-12-03 20:41), concurrency-control (2026-12-03 15:48). Every other `APPROVED by the owner` in `docs/` sits in a
review, the backlog, `process-checklists.md`, `goal-threads.md` or the comp-suite plan, and none of them is an approved spec's Status.
Older specs that say `Approved` / `USER-APPROVED` in other wordings were NOT approval to the old reader either (they predate the grammar).

## (a) Inputs not of the exact shape — none reads approved except the ones below (all Low)

Not approved, as intended: fullwidth `Ａ`, Cyrillic `О`, ZWSP before or inside the token, ZWJ after the marker, NBSP,
tab or two spaces as the separator, a doubled VS16, a bidi override, a soft hyphen, emphasis (`**…**`, `*APPROVED*`),
`~~…~~`, a backtick span, a `"…"` quote, a lower-case `approved`, `🟠 CURRENT`, an en dash or a hyphen in place of `—`,
`✅ shipped APPROVED` (no dash), `✅ current —`, `🟠` with no word, a SECOND Status line carrying the token after a first
without it, an HTML comment on one line, a CR-only / U+2028 / form-feed line break, a Status line indented or in a
blockquote or a list, a Status line on line 19. CRLF reads approved (correct: the token is intact).

## (b) Real approvals read as not-approved — none on the corpus

## (c) The two rewordings — meaning unchanged beyond the token's move

- `docs/superpowers/specs/2026-10-15-marketplace-inventory-design.md:7`
  - before: `**Status:** 🟠 current — SPEC, APPROVED by the owner 2026-11-11 05:53 (walkthrough page); the 11-09 answers are §2b and the`
  - after:  `**Status:** 🟠 current — APPROVED by the owner 2026-11-11 05:53 (the SPEC, on the walkthrough page); the 11-09 answers are §2b and the`
  - The word `SPEC` (what was approved) moves into the parenthesis. Same claim, same date and time.
- `docs/superpowers/specs/2026-11-23-goal-node-tree-design.md:6`
  - before: `**Status:** ✅ approved — the owner walked every ✍ row … and approved "with your answers" (APPROVED by the owner 2026-11-23 21:22); each answer is …`
  - after:  `**Status:** ✅ APPROVED by the owner 2026-11-23 21:22 — the owner walked every ✍ row … and approved "with your answers"; each answer is …`
  - The lower-case `approved` after `✅` was never a state word (`parse_status` reads `✅` as `shipped` both times), the
    token moves from a parenthesis to the head, and the owner's quoted words `"with your answers"` are kept. The rest
    of the paragraph is byte-identical.

## (d) The bound "a retraction written AFTER an intact token still reads approved" — acceptable

- The writer rule (`docs/process-checklists.md:330`) says it in bold: **To RETRACT an approval, replace the token at
  that position**, with a worked example, and states the bound with ⚠. The `approval()` docstring states it too, and
  case 9.6 pins both halves (replaced → not approved; appended → approved).
- Is a later retraction realistic? The repository's own record says the writer replaces the HEAD: every retired
  spec/plan Status today starts `⛔ obsolete — …` (4 measured, e.g. `2026-10-20-decision-log-model-redesign.md`:
  `⛔ obsolete — RETIRED 2026-10-28 by the owner …`), and `approval_verdict` checks `obsolete` BEFORE `approval()`, so
  the common retraction (marking the document obsolete) wins regardless of the token. No Status line in
  `docs/superpowers/` and no commit in history carries an appended retraction after the token. The residual case
  (a `🟠 current` document whose token is kept with `, since withdrawn` after it) is a writer violating a stated rule,
  and the page then still shows the date, which is visible to the owner who withdrew it.

## (e) Removed helpers and the kept `negated`

- Removed: `RETRACTED`, `RETRACTED_WAS`, `RETRACTION`, `_retracted`, `_enclosed`, `_in_code_span`, `_not_an_assertion`
  (and the old `APPROVAL`). A grep over `scripts/` (and `.claude/hooks/`) finds no caller of any of them; the
  `RETRACTION` hit in `gen-goals-page.py:1340` is an unrelated comment.
- `negated` and its four regexes (`NEGATED`, `NEGATED_MORE`, `NEG_PUNCT`, `EMPHASIS`) are byte-identical to
  `ae1cc19e` except the docstring's caller sentence. Its one remaining caller, `scripts/goal-tree.py:1703`
  (`settled_in_prose`), is unchanged; cases 9.4c and 9.4f still cover it and the two `negated` mutations were
  re-pointed at 9.4f and are killed.

## (f) X3-L1 — correct

`scripts/explainer-serve.py:2552` catches `subprocess.TimeoutExpired` before its base class, so a running git that
times out answers 124. Case 9.22 drives both exception types through `_git_bytes`, inside and outside `git_deadline`,
and expects `[124, 124, 127, 127]`; the new mutation that deletes the clause names 9.22. 516/516 pass.

## Findings

### CL4-L1 — Low — BLOCKER: no — `\d` accepts non-ASCII digits

- `scripts/check-goal-status.py:420` (`APPROVAL`, `(\d{4}-\d{2}-\d{2})(?: (\d{2}:\d{2}))?`).
- Input: `**Status:** ✅ APPROVED by the owner ٢٠٢٦-١٢-٠٣` (Arabic-Indic digits) and
  `**Status:** ✅ APPROVED by the owner ２０２６-１２-０３` (fullwidth) → `approval()` returns the non-ASCII string;
  the banner would say approved with that date. The docstring and the writer rule say `YYYY-MM-DD`.
- No document on the corpus is affected; it is a strictness gap in the declared "exact shape", not a reachable error.
- Fix: `[0-9]` in place of `\d` (or compile with `re.ASCII`), plus a case with one non-ASCII-digit date.

### CL4-L2 — Low — BLOCKER: no — the date's end admits `.`, `/`, `:` and an invalid date or time

- `scripts/check-goal-status.py:421` (`(?![\w-])`).
- Input: `… APPROVED by the owner 2026-12-03.5`, `… 2026-12-03/04`, `… 2026-12-03:00` all read `2026-12-03`;
  `… 2026-12-03 12:345` reads `2026-12-03` (the time is dropped by backtracking); `… 2026-13-45` and
  `… 2026-12-03 25:99` read as given. The comment claims "a WHOLE date"; it is whole only against word characters and `-`.
- Not on the corpus: the 8 real tokens are followed by a space, `,` or ` (`.
- Fix: end the token with `(?=$|[\s,;)(]|\.(?!\d))` (or `(?![\w\-:/.]?\d)` at minimum), and validate the date
  (`datetime.date.fromisoformat`) and the time (`00:00`–`23:59`) before returning it; a case per input above.

### CL4-L3 — Low — BLOCKER: no — `🟠 CURRENT —` is a valid state to `parse_status` and not approval

- `scripts/check-goal-status.py:413–415` (`_APPROVAL_HEAD` matches the word case-sensitively) vs `parse_status`
  (`words = _norm(rest[1:]).strip().lower()`).
- Input: `**Status:** 🟠 CURRENT — APPROVED by the owner 2026-12-03` → `parse_status` = `current`, `approval` = None, so
  the page says `open`. The writer rule says the word is "the Status grammar's own", and that grammar accepts any
  case, so a writer following it can write a real approval that reads open. (Likewise `🟠current —`, which
  `parse_status` accepts with no space.)
- Not on the corpus (all four `🟠` approvals write `current` in lower case). Failing direction is the safe one (open,
  never a false approved).
- Fix: either compile the word alternation case-insensitively (keep `APPROVED by the owner` case-sensitive with a
  scoped `(?i:…)`), or say in the writer rule that the word is lower case; one case either way.

### CL4-L4 — Low — BLOCKER: no — the Status value can start on the NEXT line

- `scripts/check-goal-status.py:149` (`STATUS_LINE = ^\*\*Status:\*\*\s*(.+)$`, `re.M`): `\s*` crosses a newline.
- Input: `**Status:**` alone on a line, then `✅ APPROVED by the owner 2026-12-03` on the next → approved (and
  `parse_status` reads `shipped`). The docstring says the token is on "the first Status line".
- Shared with `parse_status` by design (one grammar), so the two readers agree; the gap is only the docstring's
  "line". Not on the corpus.
- Fix: `[ \t]*` in place of `\s*` in `STATUS_LINE` (affects both readers: run the corpus first), or state the bound
  beside the code-fence / HTML-comment one already in the `approval()` docstring.

## Summary

The redesign does what the r3 coordinator asked: approval is a positioned token, the heuristics are gone, every
r1–r3 counterexample reads not-approved because it is not the shape, the corpus reads the same 8 documents with the
same dates, and the two rewordings move the token without changing what the Status says. All four findings are Low
strictness gaps at the token's edges, none reachable on the corpus and none a false approval of a real document;
they are FILED under the round cap.

VERDICT: CONVERGED
