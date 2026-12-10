# Architecture review (Phase 6) — how the page-type gate finds a section (comprehensibility suite S4, backlog #479)

Convened 2026-12-10 by round 3 of `comp-suite-s4-gate` (`docs/reviews/coordinator/comp-suite-s4-gate-r3-coordinator.md`):
rounds 2 and 3 both carry findings caused by the fold before them. Subject: `scripts/check-page-types.py` at `4eab77cb`,
component **page-type-gate**, the function `literal_sections` and its caller `section_problems`. No code is changed here.
The approved spec (`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`) is not reopened. `CONTEXT.md`
was searched and the ADR titles read; neither decides this question.

## Verdict — KEEP the rule; change its stated bounds and one message

1. A redesign can remove two of the three round-3 findings, CL3-L1 and CL3-L2. Each shape tried that removes both lets a
   marked section pass that today's rule stops. The two findings are a false refusal and slowness, and no tracked page
   triggers either.
2. The spec asks for protection from a section that is copied or drawn by mistake. It does not mention a page built to
   hide one. The reviews widened the rule to that.
3. The thrashing condition was met as written. The round-2 fold was already the change of shape: it stopped asking what
   surrounds a tag. What round 3 found is the price of that shape, not a way through it.

## Question 1 — can a redesign remove it? Finding by finding

| Finding | Caused by a fold | Can a redesign remove it? |
|---|---|---|
| X2-H1 (r2) CDATA hides a visible section | yes, r1's | **Yes, and it was done.** It came from trusting the parser's view of the whole page. The r2 fold reads each tag alone. |
| X2-M1 (r2) a section quoted in `<textarea>` is refused on 3.12 | no | **Yes, by reading context**, which is what brought X2-H1. The r2 fold made it a stated false red on every Python. |
| X2-M2 (r2) a no-break space splits a class | yes, r1's | **No need.** A wrong separator set, fixed where it was. Any shape that splits classes must get it right. |
| X2-M3 (r2) an inert button | no | **No.** It concerns the `--built` button check, not sections. Declined in round 2. |
| CL3-L1 (r3) `==` in a quoted value is CANNOT RUN | yes, r2's | **Yes**, by not using `html.parser` on the tag, at the price in the table below. The local patch is worse: see *The tempting patch*. |
| CL3-L2 (r3) quadratic time | yes, r2's | **Yes**, by a whole-page parse. That is the r1 shape, which brings X2-H1 back. Both regex shapes are still quadratic, about 4 to 7 times faster. |
| CL3-L3 (r3) a UTF-16 page | no | **No.** It is lost when the file is decoded, before any section rule runs. Our server sends UTF-8, so it shows no section there (round 3's run). |

## Question 2 — what must the rule protect against?

- Spec §5: it fails if "a page other than `/goal-tree` shows the NEEDS YOU section or the agenda". A search of the spec and
  the plan for *hostile, malicious, forge, attack, evade* finds no threat of that kind. This is silence, not a written
  exclusion.
- The plan's Task 12 chose two literal strings, and its row 12.3 guards against a generator renaming its own element.
- `page_markup.py` already took this position for links: "these pages come from OUR generators".
- Rounds 1 to 3 judged the rule against everything a browser can show. Round 1's finding (another attribute before
  `class`) is ordinary markup and in scope. CDATA, a forged UTF-16 page and 4,000 nested tags are not things an author
  writes by mistake.
- **The larger gap is elsewhere.** `docs/explainers/2026-09-23-topic-pr-336-338.html`, line 216, shows a "What needs you"
  heading over a plain `div`. No rule about section classes sees it. The spec leaves such content to a reader, and the
  docstring says so. More spelling rules would not help.

## Question 3 — the shapes compared

Each shape was put into a scratch copy of the gate. "Lines" are non-blank code lines outside the docstring and self-test,
against today's 358. "Mutations lost" are entries of the 70 whose anchor text disappears; it is a lower bound on the
rework. "Red cases" are of the 64 self-test cases. "Misses" are pages where parse5 shows a marked section and the shape
passes it, out of 7,451 such pages in 60,000 generated ones.

| Shape | Lines | Mutations lost | Red cases | Tracked pages refused, of 86 | Misses on 3.14.4 / 3.12.9 |
|---|---|---|---|---|---|
| **(a) KEEP**, with the text below | +1 | 0 | 0 | 0 | **0 / 0** |
| (b1) `needs` or `agenda` as a word in the tag | -19 | 6 | 4 | 0 | 708 / 708 |
| (b2) the `class` value by one regex | -18 | 6 | 3 | 0 | 1,648 / 1,648 |
| (c) the exact opening tags the builders emit | -13 | 9 | 5 | 0 | 7,413 / 7,413 |
| (d) refuse a page outside `page_markup`'s subset, then parse it whole | -17 | 10 | 6 | **64** | not comparable, see below |

The generator favours odd markup, so the misses rank the shapes. They are not rates for real pages.

| Shape | Findings it removes | Findings it brings back or adds |
|---|---|---|
| (a) | none; states CL3-L1, L2 and L3 as bounds | none |
| (b1) | CL3-L1 | misses `class="&#110;eeds"` and `title="a>b" class="needs"`; refuses `id="needs"` and `aria-label="What the reader needs"`, which authors do write; X2-M2 |
| (b2) | CL3-L1 | the same two misses |
| (c) | CL3-L1, CL3-L2, X2-M1 | **X1-H1**: `id` first, single quotes or a second class all pass; also the CDATA form with a plain `class="needs"` |
| (d) | CL3-L1, CL3-L2 | refuses 64 legacy pages. Exempting them brings back CL1-M2. On 3.12.9 it misses a Unicode space and a stray quote inside a tag |

- (d) marks every generated page CANNOT RUN, because the generator leaves elements open. So it was also run on twelve
  closed pages, which gave the two 3.12.9 misses. All 7 typed pages are inside the subset.
- A narrower (c), checking only who calls `needs_html` and `agenda_html`, was read and not built. Outside self-tests only
  `goal-tree.py` calls them. It would say nothing about hand-written pages, which are all that CI checks.

### The tempting patch for CL3-L1 is a trap

Round 3 suggested looking for `==` only outside quoted values. On 3.14.4 that has 0 misses. On 3.12.9 it has **32**, for
example `<section x" a==" class=needs y="">`: the quotes pair differently for the patch and for the browser. CI pins
`3.12`, whose current patch release was not available to test. This patch would have been the third fold in a row to cause
a finding. Do not make it.

## Trying to refute each answer

- **Against KEEP:** (b2) is smaller, removes CL3-L1, and its two misses are rare in hand-written markup. Had the scope been
  written down first, (b2) would have been a good first design. It does not win now. It saves 18 lines and six or more
  mutations (about 19 s of sweep each), costs a restart with both review halves, and gives up two kinds of tag the gate
  reads correctly today.
- **Against KEEP:** CL3-L1 stops the whole gate for a harmless page. True, but it is loud, it names the file and line, and
  0 of 86 tracked pages trigger it. The real fault is that the message gives no way out, which is fixed below.
- **Against REDESIGN:** no shape tried removes CL3-L3, and none matches today's 0 misses without refusing tracked pages.

## Question 4 — the exact change

Two edits in `scripts/check-page-types.py`. No rule, case or mutation changes.

In the docstring's BOUNDS, replace the line "UTF-8: a tag spelled through ... is not seen." with:

```
UTF-8: a tag spelled through another declared charset's escapes (ISO-2022-JP), or a page a browser takes for UTF-16, is not seen.
SECTIONS is for a section copied or drawn by mistake: the pages come from our own builders and agents, and a page
built to hide one is out of scope (architecture review 2026-12-10).
`==` anywhere in a section tag, a quoted value or a script's string included, is CANNOT RUN for the whole gate, though
a browser reads it (round 3, CL3-L1): looking only outside quotes lets a marked section pass on Python 3.12.9.
Thousands of `<section` that share one `>` take time that grows with the square of their number (CL3-L2).
```

In `literal_sections`:

```python
            raise CannotRun(f"{what}, line {line}: a <section> tag that never ends, or holds '==', cannot be read "
                            "(in a value write = as &#61;; in a script's string write < as \\x3c)")
```

Run in the scratch copy on 3.14.4 and 3.12.9: self-test green, all 70 anchors still found once, and both ways out work. A
marked section written with `&#61;` is still refused.

## The bet, and the stop rule

**Bet:** with the scope written down, the next round finds no ordinary page that shows a marked section and passes. It
FAILS if one is found.

The fold touches a guarded script, so it gets **round 4**: one half, Codex by alternation, scoped to these two edits. Then:

1. **A false refusal, slowness, wording, or a page built to hide a section:** file it. No fold and no round 5.
2. **A marked section that passes on a page an author or builder could write by mistake:** a BLOCKER. Do not patch
   `literal_sections` a third time. Redesign from (b2), starting with the failing input as a case, as
   `comp-suite-s4-gate-redesign-r1` with both halves.
3. **If that redesign also needs a redesign:** it goes to the owner.

## What was decided and not written down

The scope. Three rounds argued over spellings while no document said whose mistakes the gate is for. The docstring sentence
above fixes that. It is this review's reading of a silent spec, and the owner may overrule it.

## What was run and what was only read

- **Run here:** the shape comparison and the 60,000 pages (seed 479, parse5 as the judge) on 3.14.4 and 3.12.9; the 86
  tracked pages; every shape's self-test on 3.14.4, and KEEP's on 3.12.9 too; the CL3-L2 timing (4,000 tags: 8.5 s on
  3.14.4, 13.5 s on 3.12.9).
- **Read only:** round 3's 300,000 pages, its Chromium runs, and its exit code 2 for CL3-L1; the sweep cost per mutation,
  from `scripts/sweep-growth.jsonl`.
- **Not run:** the mutation sweep, for any shape; the gate end to end with the new message (it reads committed pages, and
  this review commits nothing, so the function was called directly).

## Out of scope

The type declarations, the registry, the legacy list, the open-row number and the `--built` button check. This is a review
of one component, not the milestone review, so the page reading in `docs/process-checklists.md` → *Architecture review:
read the pages* was not done, and the linked legacy pages were not listed. The milestone review still owes it.
