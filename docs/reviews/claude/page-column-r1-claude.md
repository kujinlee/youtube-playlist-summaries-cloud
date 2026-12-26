Reviewed head: f79c112ea402da213f9ffb7a56d570729ce282fe

# Page margins (backlog #1069), round 1, Claude half

Method: fragments composed with this head's `scripts/brief-compose.py`, then measured in Chromium at 1440 and 390 px. "0+1440" means a paragraph starts at x = 0 and is 1440 px wide, so it runs edge to edge. The composer's self-test passes 352 of 352.

## Findings

### CL-1 — MAJOR — `scripts/brief-compose.py`, `compose`: a page that gets no composer container gets no column either

**Claim (A):** no composed page of any kind loses its margins.

**What is true:** `column_class` is called only inside `if has_text_control(chrome_bar) and not has_text_consumer(content)`. Outside that branch nothing asks whether the page has a column. Composed and measured at 1440:

| Fragment sets no column, and ... | Text at 1440 |
|---|---|
| has no light and dark palettes, so no text-style switcher | 0+1440 |
| brings its own `<div class="ex-body">` | 0+1440 |
| neither (the fixed case) | 290+860 |

For the first fragment `column_class` returns `ex-column`; the answer is never used. The composer accepts both and prints nothing about it. This is the fault the owner reported, on the two other paths. No composed page now in `docs/explainers/` is hit; 18 of the fragments there do take the no-container path, and each brings its own column.

**Fix:** decide the column apart from the switcher: when `column_class` returns a class, add the container with that class, and add `ex-body` to it only when the present condition holds. Add a case for each of the two rows.

### CL-2 — MAJOR — `scripts/brief-compose.py`, `column_class`: a rule that does not hold the page's text counts as the page's column

**Claim (B):** the decision follows what the page really contains.

**What is true:** any used class with a `max-width` and an `auto` margin returns `""`, and the `@media` context (`_ctx`) is read and dropped. Measured at 1440:

| Fragment | `column_class` | Text at 1440 |
|---|---|---|
| `.fig{max-width:560px;margin:0 auto}` on a figure | `""` | 0+1440 |
| `.fig{max-width:100%;margin:0 auto}` on a figure | `""` | 0+1440 |
| `.wrap` column only inside `@media print`, class used | `""` | 0+1440 |
| the same, class unused | `wrap` | 0+1440 |
| `.wrap` column, removed by a later `@media (min-width:900px)` rule | `""` | 0+1440 |
| a column round one section only | `""` | 0+1440 outside that section |

The docstring admits the figure and the one-section rows; it does not mention `@media`. An admitted bound still returns the owner's fault, silently, and a centred figure is a common thing to write: two wave 3 walk-through fragments centre their figures (`svg.flow{max-width:460px; ...}`). They escape only because `svg.flow` does not match the selector pattern and they also have a used `main` column.

**Fix:** skip a rule whose `_ctx` is not empty. Count a rule only if its element contains the page's `h1` (or first heading), and ignore a `max-width` in `%`. Add a case for the figure and one for `@media`.

### CL-3 — MINOR — `scripts/brief-compose.py`, `_COLUMN_SELECTOR`: a real column it cannot read gets a second one round it

**Claim (A):** no page gets two nested columns or a broken width.

**What is true:** each of these is a working column, not recognised, so the page is put inside `ex-column` too. An author's 1100 px column shows as 290+860 at 1440: `div.wrap`, `#page`, `body>main`, `max-width:... !important`, an uppercase property or tag, the width and the margin in two separate rules, an inline `style`, a rule on `html`. (`section`, tried at 900 px, is nested in the same way.) `.p{width:min(1100px,94vw);margin:0 auto}` is worse: 290+1100, so the text is off centre and passes the column's right side. A fragment that pads its `body` by 2rem gets double side space on a phone (54+282).

No fragment in the repository does this today.

**Fix:** read the last simple selector of any rule (tag, class or id) and accept `width` as well as `max-width`; or refuse or warn when the fragment has a centred rule the function cannot place.

### CL-4 — MINOR — `scripts/brief-compose.py`, `column_class`: an unused `.wrap` with no padding leaves no margin on a phone

**What is true:** `.wrap{max-width:860px;margin:0 auto}`, defined and unused, is put on the container and `COLUMN_CSS` is left out. That is 290+860 at 1440 and **0+390** at 390, so text touches both edges of a phone. The self-test's own `_WRAP` fixture is this rule, and its case asserts only the class name.

**Fix:** take the fragment's `.wrap` only when it also sets side padding, or supply padding for it.

### CL-5 — MINOR — `scripts/brief-compose.py` self-test: three parts of the new code have no case

**Claim (E).** Every #1069 mutation in the manifest goes red by the case it names, and so do both re-bound anchors (see Held). These further changes, run on a scratch copy, leave the whole self-test green:

- skipping rules inside `@media` (the behavior in CL-2 is undecided by any case);
- removing `article` from `_COLUMN_SELECTOR`;
- reading `content` in place of `markup_of(content)` for the page's tags.

Removing the padding from `COLUMN_CSS`, or moving `column_css` after `SHIM`, turns red only the "seed is current" byte comparison. Regenerating the seed clears that, so nothing holds the side margin itself.

**Fix:** a case for `article`, one for a tag name that appears only in a comment or script, one for `@media`, and one that asserts non-zero side padding.

### CL-6 — MINOR — `docs/backlog.md`, row 1069: its counts and its "what stays open" are not right

- "13 of 107 pages had no margin ... the 13 pages are repaired." The diff repairs 12 composed pages and `frag-plan-mode-question.html`, which makes 13 only if that fragment is a page. One of the 12, `2026-09-08-brief-plan-mode-question.html`, already had a column at the base commit: `body{max-width:53rem;margin-inline:auto;padding-inline:1.15rem}`, first paragraph at 314+811. At base I find 11 composed pages with text at x = 0. I could not find the set of 107: the folder tracks 138 `.html` files, 90 without `.fragment.html`.
- "the column is fixed; the phone width is left" is not true while CL-1 and CL-2 stand.

**Fix:** say 11 composed pages, or name the set that gives 13 of 107; name what CL-1 and CL-2 leave, if they are not fixed here.

### CL-7 — MINOR — `docs/explainers/2026-09-24-brief-six-rounds-four-rules.html`: the repair nests two columns

**Claim (A, D).** The page's sections already sat in `.wrap` columns. The repair puts a column on `.shell`, round them, so a section's text column went from 840 to 816 px and is padded twice. One table still passes the right side of its column (336..1186 now, 324..1174 before), so that part is not new. The page does look right otherwise: its header text was at x = 0 and is now at 312.

**Fix:** put the column on the part that had none, not on the shell; or accept it and say so.

## Held

- **A.** The reported page and the plain case are right: 290+860 at 1440 and 22+346 at 390. Across all 138 files at 1440, no composed page has text at the left edge now. The two files that do are fragment sources, read only through the composer.
- **B.** For every fragment in `docs/explainers/`, `column_class` gives the right answer: `wrap` for the 12-16 page, `""` for the rest. A class named only in a CSS comment is not counted.
- **C.** On the 12 repaired composed pages I compared old and new, element by element, in light, dark and print: color, background, font, line height, border, display, position, fill, stroke and alignment. There were 0 differences on all 12. In print the text moves from 0+1440 to 312+816, as on screen.
- **D.** In 11 of those 12 pages, no element, text or `data-` attribute changed. On the 12-16 page the changes are the status cells of options A to F and the paragraph that says where things stand, as intended. The diff removes no reader writing and no answer mark.
- **E.** All seven #1069 mutations and both re-bound anchors go red, each by the case it names.
- **F.** The status cells agree with the row text and with the commits. PRs 134, 135, 210, 328, 509, 511, 536, 603, 634, 657, 689, 730 and 765 are all in this head's history with matching subjects. Where a "done" row hands work on, the rows it names exist and carry it: 60 to 63 for row 23, 757 for 149, 802 for 360, 785 (open) for 408, 647 for 509, 979 (open) for 978. Row 17's reason holds: `lib/job-queue/summary-handler.ts:96` still builds the old name. Row 60's holds: row 22 is open. Row 86's holds: `commit-commands` is disabled in the user settings. Row 688 names X1 and its trigger. In rows 1070 and 1071, the 08:30 UTC cron and the 120 shards match `.github/workflows/ci.yml`.

## Not checked

- **A, B.** Only Chromium, at 1440 and 390 px; no other browser. Pages from the other generators (goal tree, backlog, features) were not measured, since this diff does not touch them.
- **C.** Pressing the theme, text-style or decision buttons, and the pinned bar while scrolling. In the shipped seed page the bar sits outside the column, because that page has no `h1`; I saw this in the markup and did not judge how it looks.
- **D.** Answers a reader has stored in a browser, or in the live server's files. I did not connect to port 7391.
- **E.** The real harness (`check-plan-code.py --mutate`), which the brief excludes. I applied the edits to a scratch copy and ran the self-test. Older mutations in the manifest, other than the two re-bound ones, were not run.
- **F.** The run times and start times in row 1070, the mutant count in row 1072, and "a median of about 2 hours" on the 12-16 page: they need GitHub. Whether PR #730 meets every point of row 888's stop condition: I checked that it merged and that `interrupts_deferred` exists, not each point.

VERDICT: NOT CONVERGED
