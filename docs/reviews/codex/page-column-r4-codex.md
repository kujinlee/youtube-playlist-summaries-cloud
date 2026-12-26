<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — [brief-compose.py:1940](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1069/scripts/brief-compose.py:1940), `has_column` — claims A and E.** The shared scanner splits class values on all Python whitespace, while HTML class tokens are separated by ASCII whitespace. A local call with `<p class="ex-column other">text</p>`, where the separator is a non-breaking space, returned `has_column: True`; composing it produced no composer wrapper. In HTML that is one class token, not an `ex-column` mark, so the paragraph has neither the composer’s column nor the floor. This is distinct from a misplaced mark: the author supplied no mark. Split class values using HTML’s ASCII whitespace and add this case to the composer tests. The last change caused it by using the shared scanner for this decision.

**CX-2 — MAJOR — [brief-compose.py:1937](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1069/scripts/brief-compose.py:1937), `COLUMN_FLOOR` — claim C.** Zero selector specificity does not make the floor inert when the author sets a *different* property. I composed a marked `<main>` with `main{width:1000px;margin:0 auto}`; the output also contains the later floor `max-width:860px`. The resulting maximum constrains the author’s 1000px width to 860px. The same issue can arise under media rules. Revise the floor contract so a marked element’s own width is preserved, and test a width-only rule as well as max-width rules. The last change caused it.

## Held

- **A:** The inspected code adds one wrapper and one `COLUMN_CSS` rule on the ordinary unmarked path; comments, script contents and template contents have explicit new test cases.
- **B:** The two removed `body` declarations contained only the column’s max-width, margins and padding.
- **C:** The shipped seed’s `.ex-column` rule explicitly supplies its own max-width and margins, so those declarations outrank its added zero-specificity floor.
- **D:** The deleted cases shown in the composer diff exercised the removed CSS reader.
- **E:** The ruling and delivery guidance consistently describe the intended explicit-mark design and its misplaced-mark bound.

## Not checked

- **A:** Exhaustive malformed markup, all quoting and case variants, and whether every composition still succeeds.
- **B:** Every marked fragment and generator template, including rendered text containment and applicable width rules.
- **C:** Browser rendering across all tracked pages and generators, dark mode and print.
- **D:** Mutation runs for every new case and a complete audit of all deleted coverage.
- **E:** Independent verification of the historical browser measurements and the counts in rows 1069, 1078 and 1079.
- Most flagged lines were not assessed. They have no answer below and therefore remain on HOLD; the available local `master` and `origin/master` differ, and I did not complete the required path-by-path comparison.

## Loosening answers
LOOSENING-CHECK c648ae32c940: finding: a dispatch with the pending marker still present passes when the new marker checker reports FINISHED
LOOSENING-CHECK 87d62672d29a: finding: a dispatch with the pending marker still present passes when the new marker checker reports FINISHED
LOOSENING-CHECK 09a6cebca519: not a loosening
LOOSENING-CHECK 1dcdc07e6019: not a loosening
LOOSENING-CHECK 38dda95f0cb0: not a loosening
LOOSENING-CHECK b88869bc1472: not a loosening
LOOSENING-CHECK c8445c174cc5: not a loosening
LOOSENING-CHECK ccf4f7ea2a50: not a loosening
LOOSENING-CHECK 7c0577324d4c: not a loosening
LOOSENING-CHECK 681d4e161f9e: not a loosening
LOOSENING-CHECK 875c8f8ad69f: not a loosening
LOOSENING-CHECK 83a6c7fce9dd: not a loosening
LOOSENING-CHECK bdb0215b2271: not a loosening
LOOSENING-CHECK 69e4f96712d6: finding: a line with too few cells returns NO_STATUS where _now formerly raised
LOOSENING-CHECK 256f9f5ca8b4: finding: a line with too few cells returns NO_STATUS where _now formerly raised
LOOSENING-CHECK 33984596f11b: finding: a line with too few cells returns NO_STATUS where _now formerly raised
LOOSENING-CHECK 10fef712aff3: not a loosening
VERDICT: NOT CONVERGED
