Reviewed head: dd248e11767445553aeb65bfcd4fb0bef101bd61

Subject: the round 1 fix, `b75782ab2`: `counts` in `_real_tree_cases` of `scripts/gen-features-page.py`, and one mutation.
Method: 42 changes to the page's functions or to `docs/features.md` / `docs/backlog.md`, in a staged copy with a scratch
`HOME`, each run through `_real_tree_cases` twice: with the reading of this head ("new") and with the span reading the fix
replaced ("old"). Where the text says "full suite", the whole `--self-test` was run.

## Findings

### CL3-1 (MINOR): the fix lost one thing that the span reading held, a second `gaps` span in any other spelling
- **Where:** `scripts/gen-features-page.py`, `_real_tree_cases`, `counts`, the lambda `said`. Claim C.
- **Claim:** the new reading lost nothing the span reading held.
- **True instead:** the old reading took every `gaps` span whole, whatever it said. The new one sees only the two spellings of
  its pattern. With one of these added after the right count of `summarise-a-playlist`, old was red and new is green:
  1. `<span class="gaps none">claims no area &#8212; gaps not counted</span>`
  2. `<span class="gaps">0&nbsp;gaps</span>`
  3. `<span class="gaps none">gaps not counted</span>`

  Full suite at this head with form 1, and with form 3: rc 0, 132/132. `gap_disagreements` does not help: it reads the first
  `gaps` span only.
- **Why only MINOR:** no code of the page writes any of these. The row's fault, the page's own two texts together, is red.
- **Fix:** keep both readings. Add `spans`, the old lambda, and compare
  `spans(lines[n.slug]) == spans(head(n)) == said(lines[n.slug]) == said(head(n)) == [the right text]`.
  Tried: 132/132 on the right page, all three forms red, all of round 1's forms still red, no change on any of the backlog
  edits under claim B, and the mutation still dies by the case it names. It needs no list of spellings.

### CL3-2 (MINOR): a trunk's display heading that holds a count phrase turns the case red on a right page
- **Where:** the same lambda, over the index line of a trunk. Claim B.
- **Claim:** no name the tree could hold is read as a gap text.
- **True instead:** a node's slug cannot be (the slug grammar has no spaces), but the text of a `## ` heading is free, and
  `render_index` prints it in the trunk's own index line. With `## PRODUCT` changed to `## PRODUCT, and the 3 gaps it closes`,
  the page is right and the case is red, `['product']`. The old reading was green.
- **Why only MINOR:** the headings are `PRODUCT`, `PLATFORM` and `DEV INFRASTRUCTURE`, and the history of the file holds no
  others. It needs a lower-case `N gap(s)`, or the whole sentence, in a trunk's heading. The failure is loud and names the node.
- **Fix:** none needed now. If one is wanted, cut the link (`<a …>…</a>`) out of the index line before reading it.

## Held

- **A, for the page's two texts as the page spells them.** Red, each by `counts`: the sentence in another class, bare, with
  nested markup, with an attribute before `class`; a second count bare, with no space before it, and before the right one; a
  count beside the sentence of `platform`; the sentence in the heading alone; the sentence in the index line alone.
- **B, the rest.** Green on every reasonable edit tried: a new open row with no marker, with 🔴, with ✅; a row placed under
  `platform` by `epic:`; every open row closed, so that every count is `0 gaps`; a trunk heading with `>`, `&` and brackets,
  and one that ends in a digit. A new trunk `phase-24` with a child `close-3-gaps` is not misread by `counts`; it reddens only
  the literal list of nodes with no area, as that case's comment says it must. No glyph holds `)`, so a severity list is
  matched whole. The other texts of the line and the heading (`N open in its subtree`, the state, `goals`, `goal-tree`,
  `N fragment(s)`) match neither form, and a separator always stands between a slug and its count.
- **C, the rest.** Red: no gap text for one node, and for all; a heading whose id moved; an index line without its text; a wrong
  count; the wrong one of the two texts, both ways round. Two empty lists cannot equal the one-item list. Text added inside the
  right span (a second severity list, ` or more`, `about `, ` yet`), or that span without its class, is no longer red by the
  comparison, but is still red in the same case through `gap_disagreements`, in the heading and in the index line alone.
- **D.** The changed entry's `old` text stands once and it dies by its named case. So do the six others whose text names
  `gaps_html`, `gap_label`, `NO_AREA`, `claims_no_area`, `inherits_area`, a no-area node or this case: 7 of 7 attributed, control 132/132.
- **E.** The comment and the closing sentence of backlog #1100 are true of the page's own two texts, which is what the row is
  about. "No other gap text a reader sees" is wider than the case, by CL3-1 and by CX2-1.
- **F. The decline of CX2-1 stands. One of its reasons does not.**
  - "No path of the page writes it": holds. The script holds no numeric reference; its only named one is `&amp;` in a section
    title. `esc` is `html.escape`, which leaves a dash alone.
  - What would refute it is a changed `esc` that writes references for all text. Tried: the case is red, since the right text
    is then not found either. So the one path by which the page itself could come to write `&#8212;` fails closed.
  - "Decoding would close one spelling of an open list": holds. A reworded sentence in a `note` span passes with or without it.
  - "The row asks for the two texts the page has": holds.
  - "The hole is older than the round 1 fix": true for the span of another class that Codex tried, which was green before too.
    False for the same text in a `gaps` span: red before the fix, green after it (CL3-1).
  - So decoding is rightly declined. The part the fix opened is closed by CL3-1's change, with no decoding.
- **Bound, not a finding:** a gap text in the card's body, or after the last line of the index, is not seen. Neither place is the
  index line or the heading, so neither the row nor the comment claims it.

## Not checked

- The full mutation sweep, and the manifest's 132 entries that do not touch the gap text.
- CI, and any platform other than this Mac.
- The rest of the branch, reviewed in round 1.
- CL3-1's fix against the full manifest: only the suite, the probes and the one changed mutation were run with it.

VERDICT: CONVERGED
