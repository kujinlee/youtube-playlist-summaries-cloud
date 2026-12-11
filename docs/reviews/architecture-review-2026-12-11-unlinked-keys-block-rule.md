# Architecture review (Phase 6) — where a block of text ends in the unlinked-key check (backlog #476)

Convened 2026-12-11 by round 3 of `fix-476-unlinked-keys`
(`docs/reviews/coordinator/fix-476-unlinked-keys-r3-coordinator.md`): rounds 2 and 3 each carry a finding caused by
the fold before it. Subject: `scripts/check-unlinked-keys.py` at `96eb6e0d1`, one component: the `BLOCK` set and the
`blocks()` builder that reads it. The spec (`docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md`
§6 rows 7-8) is not reopened: the check still reports and never fails.

## Verdict — REDESIGN, done in this branch

The hand-kept `BLOCK` list is gone. Two rules replace it:

1. **`INLINE` is an allow-list quoted from a standard; every other tag ends a block.** The list is the HTML
   standard's text-level semantics (section 4.5, less `br`) and edits (`ins`, `del`), plus SVG's text content child
   elements (`tspan`, `textPath`). `script`, `style` and `title` are not rendered, so they are no boundary at all.
2. **Whether a key exists no longer depends on that list.** Where a tag sits beside a `#N`, both readings are
   tried: text before the tag does not glue to the `#`, a tag after the digits may end the key, and digits that a
   block-ending tag cut off are still read.

After this, the list decides one thing: how far a qualifier word and a backtick span reach. A tag missing from the
list can change a key's kind, or report an ordinal. It cannot hide a key.

## The class

The old rule made one choice per tag, glue or split, and both wrong choices hid a key:

| A tag wrongly treated as | What is lost | Round |
|---|---|---|
| inline (glued) | `<text>open</text><text>#12</text>` reads `open#12`: no key | R2-M1 (r2) |
| inline (glued) | a word ending the previous cell suppresses the key in the next | CL1-H1 (r1) |
| a block (split) | `backlog #<tspan>123</tspan>` reads `backlog #` then `123`: no key | R3-H1 (r3) |
| either | two inline pills with no space, `<span>open</span><span>#12</span>`: no key | the declared bound |

The list was a hand copy of part of two content models, and what the reader sees also depends on CSS, which no
tag list holds. So every fold could only move one tag, and the next reviewer needed only one more tag.

## The candidates, measured

Each rule was built as a scratch prototype (not committed) and run over two sets:

- **the corpus**: all 44 `docs/explainers/*.fragment.html`, 1125 keys at `96eb6e0d1`;
- **25 inputs**: every input the three rounds named (13), the pill bound (3), five shapes the next reviewer could
  try (an unlisted inline tag, an unlisted block tag, `textPath`), one control and three false-key probes.

| Candidate | Corpus keys | Inputs wrong, of 25 | What it gets wrong |
|---|---|---|---|
| (c) keep the list | 1125 | 4 | both pill inputs; both unlisted-block inputs |
| (a) allow-list, the standard's phrasing content, literally | 1125 | 6 | **R2-M1's `label` input regresses**; pills; an unlisted inline tag hides a key |
| (a′) allow-list, text-level semantics only | 1125 | 5 | pills; an unlisted inline tag hides a key (`backlog #<font>123</font>`) |
| (b) both readings per join, list kept | 1125 | 2 | a qualifier in an unlisted block still suppresses the key; one false-key probe |
| **(a′)+(b), chosen** | **1125** | **3** | **the three false-key probes only: no missed key** |

All five give the same 1125 keys on the corpus, with an empty diff of the key lists. The corpus cannot tell them
apart; the 25 inputs do.

**(a) refuted as written.** The standard's phrasing content includes `label`, `button`, `br` and `svg`. Round 2
showed that two labels must not glue, so the literal list brings R2-M1 back. The narrower section 4.5 list does
not. Alone it still fails: an inline tag the list lacks (`font`, `tt`, a custom element) splits a key, which is
R3-H1 again under a new name.

**(b) refuted alone.** It removes the pill bound and R2-M1 without touching the list. It cannot help when
whitespace sits between two elements (`<x-card>next task</x-card> <x-card>#12</x-card>`): there the join is not
the question, the qualifier's reach is, and that needs a default for an unknown tag.

**Which default for an unknown tag?** Measured on the corpus by taking each default to its extreme:

| Extreme | Keys lost | Keys re-kinded | Keys gained |
|---|---|---|---|
| every tag ends a block | 0 | 10 (`backlog #N` reported as `#N`) | 0 |
| no tag ends a block | 122 | 0 | 2 (digits glued across cells, `PR #3948`) |

So the default is "ends a block". Its error is a wrong kind on a reported key; the other default's error is a key
nobody sees. That default is only safe together with (b): alone it splits keys.

**(c) refuted** by rounds 2 and 3, and by its 4 wrong inputs.

## What was changed

`scripts/check-unlinked-keys.py`: `BLOCK` is replaced by `INLINE`; the parser records where a rendered tag sits;
`block_keys` asks the shared `BARE` rule at each `#` under each reading. The rule itself is still imported from
`check-reference-namespace.py`, never copied.

Measured on the committed code:

- Corpus: 1125 keys in 44 fragments before, 1125 after; the sorted key lists are identical.
- A wrapping test: six sentences whose keys are reported as plain text, each with 1 to 4 random tags (20 tag
  names: listed, block and unknown) wrapped around random spans, 24,000 pages. A page counts as a miss when it
  reports fewer keys than the plain sentence. At `96eb6e0d1`: 2698 misses. After the redesign: 0. The test is a
  scratch script, not committed; the self-test carries fixed inputs for each reading instead.
- Self-test 44 cases (38 before). Mutations 24 (20 before): the two that pinned one tag each are removed; six
  arrive, each killed by the case it names.

## Bounds that remain, stated in the docstring

Toward a report (a false or re-kinded key, which a reader sees):

- a `#N` that a tag separates from a word, slash or `#` is reported (`v1<b>#2</b>`);
- a lone `#` directly followed by an element that starts with digits is read as one key (`<th>#</th><th>12</th>`);
- a tag missing from `INLINE` loses the qualifier before it (`task <font>#4</font>` is reported).

None of these three shapes is in the corpus today.

Toward a miss (not removed, and no tag rule can remove them):

- an `INLINE` element that the page's CSS displays as a block still carries a qualifier across. The check reads
  `<span>next task</span> <span>#4</span>` as `task #4`, as it reads the same words in plain text;
- a tag missing from `INLINE` inside a backtick span splits the span, which can put a later key in that block on
  the wrong side of a backtick. The corpus holds 187 backtick characters; with every tag ending a block, no key
  was lost.

## Stop condition

1. A finding "tag X is on the wrong side" is a defect only if it shows a **missed** key. A wrong kind or an extra
   report from a missing tag is the stated bound, and is not folded.
2. Do **not** add a tag to `INLINE` because a review found one. The list changes only when the two standards do.
3. If a later round does show a missed key that comes from `INLINE` itself, the retreat is fixed in advance:
   empty the list. Every tag then ends a block. Measured cost on today's corpus: 0 keys lost, 10 re-kinded.
   It also gives up one round-1 behaviour (a backtick span split by `<b>` stops being a quotation).
4. Thrashing on this component is over when a round's findings do not come from this redesign. If they do, the
   retreat in 3 is taken, not a third rule.

## Not written down until now

The check's harm model was never stated: a missed key is the failure, an extra report is a cost. The qualifier
list in `check-reference-namespace.py` says the same of itself ("an omission fails toward a firing"). Every choice
above follows from it, and the docstring now says it for the block rule.
