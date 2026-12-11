Reviewed head: d45a45ab519d70b6ff7b6b5f6cb54227ed30b918

# fix-476 unlinked keys — round 4, Claude half (adversarial re-check of the Phase 6 redesign)

Subject: `scripts/check-unlinked-keys.py` (INLINE allow-list + "both readings at every tag beside a `#N`").
Mandate: refute "the redesign reports every key a reader sees"; hunt defects the redesign introduced.

## Gates run (at the head above)

| Gate | Result |
|---|---|
| `python3 scripts/check-unlinked-keys.py --self-test` | `44/44 passed`, rc 0 |
| `python3 scripts/check-unlinked-keys.py` | rc 0, `unlinked keys: 1125 in 44 of 44 hand-written fragment(s)` (matches the count the Phase 6 doc states) |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/check-unlinked-keys.py` | rc 0, `24 mutation(s), 24 killed, 24 attributed to the case each names, 0 survivor(s)` (diagnostic slice) |

## Independent corpus differential (the main refutation attempt)

A separate scratch extractor (not the checker's code: regex-blank comments/`script`/`style`/`title`, find every
`#\d{1,4}(?!\d)` in text outside tags, compute `a[href]`/`code`/`pre`/`kbd`/`samp` nesting with its own stack) was
run over all 44 fragments and matched one-for-one against the checker's `(line, number)` reports:

- `reported 1125` — every checker report corresponds to a raw `#N` at the SAME line (0 `EXTRA`): no key reported
  twice, no line number wrong on the real corpus.
- `masked 40` — inside a link/quotation by the independent stack too.
- `unreported 17` — triaged one by one: 7 are numeric entities the scratch extractor did not decode (`&#9679;`,
  `&#8617;`, `&#9888;`; not keys), 6 are qualified by a non-linkable QUALIFIER word (`row #173`, `issue #499`,
  `deliverable #2`, `question #376` — declared: "A `#N` another qualifier names ... is not reported"), 1 is
  `#191 ... deliverable #2` (same), and **3 are real backlog keys the reader sees — R4-H1**.

No corpus key is lost to the block rule. The redesign's own claim (a tag can cost a key its kind, never hide it)
survived every tag-placement probe below.

## Findings

### R4-H1 — a key after a slash in a key list is never reported (`backlog #201/#202`) — 3 real keys in the corpus

Inherited, NOT introduced by the redesign, and not a tag finding: the shared `BARE`
(`check-reference-namespace.py:135`, `(?<![\w/#])#(\d{1,4})\b`) refuses a `#` preceded by `/`, so the second key of
a slash-joined list is not a key. The reader sees it and has to look it up by hand; the check's purpose is exactly
that set. It is not declared among the docstring's bounds (the only slash bound there is the opposite direction:
"a `#N` a tag separates from a word, slash or `#` is reported").

Input run (scratch probe importing the script, `unlinked_keys`):

```
'<li>Close backlog #201/#202, file #203</li>' -> ['line 1: backlog #201 — …', 'line 1: #203 — …']
'<p>backlog #62/#63</p>'                     -> ['line 1: backlog #62 — …']
```

Real fragments, from the `python3 scripts/check-unlinked-keys.py` output at this head:

- `docs/explainers/2026-10-02-topic-recent-prs-found-solved.fragment.html:418` — `Close backlog #201/#202, file #219`:
  reports `backlog #201` and `#219`; `#202` missing.
- `docs/explainers/2026-11-03-topic-481-early-stop-sweep.fragment.html:276` — `backlog #405/#481`: `#481` missing.
- `docs/explainers/2026-12-09-brief-rounds-rising-walkthrough.fragment.html:160` — `backlog #62/#63`: `#63` missing.

Graded High under this round's rubric (a key a reader sees, unreported, on a real page). Not a BLOCKER. Fix belongs to
the shared rule (allow `/#N` when the text before the slash ends in a `#N` key) or, at minimum, a declared bound line
in this check's docstring; under the round cap (review-method §0 Q4c) this is FILED, not folded.

### R4-M1 — digits a non-INLINE tag cuts off are lost when at least one digit precedes the tag (wrong number)

The docstring claims "digits a tag cut off are still read (`backlog #<font>123</font>`, whatever `font` is)". That
holds only when the block's own text ends at the bare `#`. `block_keys` tries the block's own text first
(`ends = [own] + ...`), and once one digit sits before the tag the own reading already matches, so the digits
beyond the block are never consulted:

```
'<p>#<font>1</font><font>2</font><font>3</font></p>' -> ['line 1: #123 — …#123']     (correct)
'<p>#1<font>23</font></p>'                          -> ['line 1: #1 — …#1']         (reader sees #123)
'<p>backlog #<b>1</b><font>2</font><font>3</font></p>' -> ['line 1: backlog #1 — …']  (reader sees backlog #123)
```

The key is still reported (count right), with the wrong digits. No such shape in the 44 fragments. Medium (wrong but
rare); not a miss, so it does not meet the Phase 6 stop condition.

### R4-L1 — the "longest first" ordering of candidate key ends is untested (an unmanifested surviving mutant)

`ends = [own] + sorted(..., reverse=True)` — the comment says "longest first". Mutating `reverse=True` to
`reverse=False` in a scratch copy (`/Users/kujinlee/.claude-tmp/claude-501/s/503812403465/scratchpad/r4/mut/`):

```
python3 check-unlinked-keys.py --self-test   -> 44/44 passed
'<p>#<font>1</font><font>2</font> x</p>'      -> original ['line 1: #12 …']  mutant ['line 1: #1 …']
```

The behaviour changes and no case notices; the manifest has no mutation for it. A case such as the input above,
asserting `#12`, would pin it.

### R4-L2 — a decoded newline entity shifts the reported line

`at = line + seg.count("\n", ...)` counts newlines in the DECODED text, so an entity newline counts as a source line:

```
'<p>x&#10;#12</p>'        -> ['line 2: #12 — …x #12']   (source line is 1)
'<p>a&#10;&#10;b #12</p>' -> ['line 3: #12 — …']        (source line is 1)
```

None in the corpus (the differential matched all 1125 lines). Cosmetic.

### R4-L3 — a nested `<a>` masks text the browser shows unlinked

```
'<p><a href="x">see <a id="y">here</a> #4</a></p>' -> []
```

An HTML parser closes the outer `<a>` when the inner one opens, so `#4` is unlinked on screen; the checker's
`links` stack keeps it masked. Nested anchors are invalid HTML and absent from the corpus (grep for `<a ...>...<a `
in the fragments: 0). Low.

## Probes that held (no finding)

Line numbers across multi-line blocks and masked `<code>` (`'<p>a\n<code>x\ny</code> #4</p>'` -> line 3);
empty inline tags between `#` and digits (`#<b></b>×7 12` -> `#12`); comments, `<style>`, `<script>` between `#`
and digits; truncated/unterminated markup (`<p>#12 <`, `<p>#12</p`, `<p>#12 &amp`, `<p>a</p>#`) — no crash, sane
output; uppercase `<A HREF>`/`<CODE>`; self-closing `<a href="x"/>#5` and `<code/>#5` (reported, not masked);
`<kbd>#</kbd>12` and `#<kbd>12</kbd>` masked; a `#` at the end of one block with digits in the next two blocks
(`PR #</p><p>1234</p><p>5` -> `PR #1234`); `<textarea>`/`<noscript>`/`<iframe>` text (reported, toward a report);
two SVG labels and form labels never glued; no key reported twice in any probe. A lone prose backtick hides later
keys in its block (`'<p>one ` tick then #12</p>' -> []`) — the shared `in_inline_code` rule, and the differential
found 0 corpus keys lost that way.

## Summary

The redesign holds its stated claim: no tag placement hid a key, no crash, no non-zero exit, self-test and mutation
slice green, all 1125 corpus line numbers verified independently. One real miss remains (R4-H1), inherited from the
shared `BARE` and not caused by the block rule; it is not a BLOCKER and under the round cap is filed rather than
folded.

VERDICT: NOT CONVERGED
