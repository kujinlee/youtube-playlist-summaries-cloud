Reviewed head: d5952a8db7169a2d0a6a5df1a06876c13721dd2c
**Verdict: NOT CONVERGED**

Round 2, Claude half (adversarial). Subject: `scripts/check-unlinked-keys.py`, its manifest
`scripts/mutations/check-unlinked-keys.json`, and the names exported from `scripts/check-reference-namespace.py`.
Fold under review: `git diff 75d71d3b1..HEAD` (ada00472e, d5952a8db).

One Medium finding. The fold introduced it: the one-string-per-block design glues together text that a reader
sees as separate labels, and the shared `BARE` lookbehind then silently drops the key. Every round-1 finding is
closed. The fold's choice to keep masked text in the block string has no measured effect.

## Gates run

| Command | Result |
|---|---|
| `python3 scripts/check-unlinked-keys.py --self-test` | `36/36 passed` |
| `python3 scripts/check-reference-namespace.py --self-test` | `54/54 passed` |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/check-unlinked-keys.py` | `18 mutation(s), 18 killed, 18 attributed … 0 survivor(s)` (21.5 s) |
| `python3 scripts/check-unlinked-keys.py` (real corpus) | `unlinked keys: 1125 in 44 of 44 hand-written fragment(s)`, exit 0 |

## Round-1 closure: refutation attempts

- **CX1-H1 / CX1-M1 / CL1-H1 / CX1-M2 / CL1-L3 (the redesign).** Each one has a self-test case. On the real
  corpus, every key r1 named as dropped is now reported: `#350` at line 162, `#403` at 310, `#400` at 311, `#407` at 337,
  and `#168` at 546. **Closed.**
- **CL1-L1.** `<a id>`/`<a name>` are not links. I tried nesting to break the `links` stack:
  `<p><a href="x"><a name="y">z</a> #1</a> #2</p>` gives `['line 1: #2 …']`, so `#1` is still masked by the outer
  href and the stack pops correctly. `<p><a name=q><a href=x>#1</a></a> #2</p>` gives `['line 1: #2 …']`.
  `<p><a href="x"/>#7</p>` (self-closing) gives `['line 1: #7 …']`: the depth is balanced. **Closed.**
- **CL1-L2.** The unclosed style/script/title case is in the self-test. `<p><a href="x">t</p><p>#2</p><p>#3</p>` gives
  `['unclosed <a>: every key after it is NOT JUDGED']` and is never silent. A stray `</code>` with nothing open
  (`<p>x</code> #4</p>`) gives `['line 1: #4 …']`, so the depth does not go negative and nothing is masked. **Closed.**
- **CL1-L4.** `QUALIFIER_WINDOW = 40` and `QUOTE_MARKS = re.compile(r"[`*_\[\]]")` are byte-identical to the
  literals they replace in `violations()` (`body[max(0, m.start()-40):m.start()]` and `re.sub(r"[`*_\[\]]", …)`).
  `before[-40:]` in `key_kind` is the same slice. The namespace self-test still passes 54/54, so the export
  **does not change check-reference-namespace's behaviour**. **Closed.**
- **CX1-H2 (declined as a bound).** `<p>#12345</p>` gives `[]`, as the docstring says. The bound is stated. I accept it.
- **Offsets and line numbers.** `<p>a &amp;\nb\n#9</p>` gives `line 3: #9`, so entity decoding does not shift the line.
  Masked segments keep their length because backticks are replaced by spaces, so `starts` stays aligned.
  `&#35;12 and &num;13` gives both keys reported, which is correct because the reader sees `#12`.

## R2-M1 — Medium — The fold drops a key that follows adjacent text with no whitespace between them: SVG labels and inline pills

**What happens.** `BLOCK` contains none of the SVG text elements (`text`, `tspan`) and none of the form/label
inline elements. All the text of an `<svg>` is therefore joined into one block **with no separator**. If one label
ends in a word character and the next label starts with `#N`, the joined string is `open#12`. The shared `BARE`
lookbehind `(?<![\w/#])` then refuses the match, so the key goes unreported. The pre-fold node-at-a-time code
(`75d71d3b1`) reported it, so **this is a regression the fold introduced**. In SVG, separate `<text>` elements are
visually separate lines, and the reader sees `#12` on its own.

Inputs run (HEAD vs `git show 75d71d3b1:scripts/check-unlinked-keys.py`):

| Input | HEAD | pre-fold |
|---|---|---|
| `<svg><text x="1">open</text><text x="2">#12</text></svg>` | `[]` | `['line 1: #12 — …open#12']` |
| `<p><span>open</span><span>#12</span></p>` | `[]` | `['line 1: #12 — …open#12']` |
| `<svg><text><tspan>row</tspan><tspan x="9">#8</tspan></text></svg>` | `[]` (`row` now qualifies) | — |
| `<svg><text>open</text>\n<text>#12</text></svg>` (newline between) | `['line 2: #12 …']` | — |

The same gluing also lets a qualifier in one label suppress a key in the next (`<text>Review</text><text>#12</text>`
gives `[]`). That is the CL1-H1 shape again, moved from table cells to diagram labels.

**Why only Medium.** On today's corpus it costs nothing. I added
`{"text","tspan","svg","g","label","button","legend","fieldset","option","foreignobject"}` to `BLOCK` and re-ran all
44 fragments: the result is 1125 before and 1125 after, with no key added or lost. The fragments' SVGs put a newline
between `<text>` elements, or the key sits inside one `<text>`. It is visible in the report as glued context strings, for example
`2026-12-09-brief-rounds-rising-walkthrough.fragment.html` line 84: `…the page composer nowadds the text-style scopeitself (backlog #376`.
Those keys are still reported, but the context string is wrong.

**Fix.** Either add `text`/`tspan` (and `svg`) to `BLOCK`, or join segments that come from different elements with a
separator (one space) rather than `""`. Joining with a space would break `backlog <b>#</b>123`, so the `BLOCK` route is
the safer one. Add the first row above as a case.

## The fold's stated choice: a word inside masked `<code>`/`<a>` can qualify the key after it

Inputs: `<p>run <code>make step</code> #5 now</p>` gives `[]`. `<p>see <a href="x">the review</a> #5</p>` gives `[]`.
`<p><code>backlog</code> #5</p>` gives `['line 1: backlog #5 …']`.

**Not a defect.** (1) It matches the shared rule. `check-reference-namespace` strips backticks (`QUOTE_MARKS`) before
asking `QUALIFIER`, so the Markdown `` `step` #5 `` is also qualified there. Blanking it here would make the two readers
disagree. (2) It does not change any finding. I re-ran the corpus with every masked segment's text blanked before the
qualifier window, and the result was identical: 1125 vs 1125, with no label changed. (3) The reader sees the word,
and the docstring says so ("MASKED, not removed … the reader sees it"). I record no finding.

## `check-selftest-counts.py` and `check-usage-pace.py`

**It reproduces, and it is load-dependent. It is not this branch's.** I ran `python3 scripts/check-selftest-counts.py`
once at HEAD, alongside nothing else of mine. It took 8 m 47 s wall (22 m user), the slow suite was `check-shipping-sets.py`
(still running at 267 s), and the run ended with
`✗ check-usage-pace.py: --self-test exited 1 — its own cases are red`. Straight afterwards I ran
`python3 scripts/check-usage-pace.py --self-test` alone, and it gave `rc=0`, `446/446 self-test cases passed`. The branch does
not touch it: `git diff --stat origin/master...HEAD -- scripts/check-usage-pace.py` is empty. So a usage-pace
case fails only when the machine is loaded. It looks like a timing or wall-clock-dependent case. I did not identify which
case, and that belongs in a separate backlog row, not in this subject.

VERDICT: NOT CONVERGED
