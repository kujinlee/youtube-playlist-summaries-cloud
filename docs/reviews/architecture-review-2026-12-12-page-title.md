# Architecture review (Phase 6) — how a back-link reads an explainer page's title (backlog #475 slice S2)

Convened 2026-12-12 by round 3 of `subject-s2-backlinks`
(`docs/reviews/coordinator/subject-s2-backlinks-r3-coordinator.md`): rounds 2 and 3 each carry a finding caused by
the fold before it, both in the component `page-markup-title`. Subject: `page_title` and `_HEAD_CONTENT` in
`scripts/page_markup.py` at `9bd559acd`. Nothing was implemented here; this document names the change and the
fold makes it. No ADR is reopened.

## Verdict — REDESIGN: read the title only in the shape the composer writes, and refuse every other shape

`page_title` stops walking the head with `html.parser`. It reads the title from one anchored pattern over the
page's text, the frame `brief-compose.py` writes before every title:

```
optional BOM and white space
optional <!doctype html>
optional <html …>
optional <head>
zero or more <meta …>
<title>TEXT</title>          TEXT holds no "<"
```

Anything else before the title, or a `<` inside it, is **refused**: the title is `""`, the link shows the file
name, and `subject_pages` adds a note that says so. The template counter, `_HEAD_CONTENT` and the three open
cases of backlog #957 are deleted, not fixed.

## The class

Each round fixed one HTML construct and the next reviewer needed only one more:

| Round | Finding | What the fix added |
|---|---|---|
| r1 CL-F5 | an inline SVG `<title>` in the body was taken | a list of head elements; the first other element ends the scan |
| r2 R2-CX-L1 (from the r1 fold) | a `<div>` in a head `<template>` ended the scan, so the real title was lost | a template depth counter |
| r3 L1 (from the r2 fold) | the counter's floor has no case | filed, backlog #957 |
| r3 L2 | `<template/>` is not counted | filed, backlog #957 |
| r3 L3 | a head `<noscript><div>` ends the scan | filed, backlog #957 |

The function copies part of the HTML tree builder by hand: which elements a head holds, which content is inert,
which is raw text. That builder has many more rules than the copy, so every copy is one construct short. It also
sits on a tokenizer that differs between the two interpreters in use (local 3.14.4, CI's pin 3.12): 3.14 reads a
`<title>` as raw text and 3.12 does not.

**Who writes the title.** `compose` in `brief-compose.py` writes every page's head itself:
`<!doctype html>`, `<html lang="en">`, `<head>`, two `<meta>` lines, then `<title>{title}</title>`, and only then
the fragment's own head. It removes any `<title>` the fragment brought. So on a composed page nothing a writer
controls can come before the title. And only a composed page reaches `page_title`: `subject_pages` asks for a
title only on a `topic` page that declares a subject, and a topic's subject is checked by the composer.

## The candidates, measured

All four rules were built as a scratch prototype (not committed) and run over three sets.

**Set 1 — the corpus.** Every `docs/explainers/*.html` that is not a `*.fragment.html`: 86 pages at `9bd559acd`
(130 `*.html` files, 44 of them fragments; the generated pages are not tracked, so none is in the set). The
reference is jsdom's `document.title` for each page.

**Set 2 — pages the composer writes today.** Three topic pages composed in a scratch directory by
`brief-compose.py` at `9bd559acd`, subject `backlog #475`, with the titles `How backlog #475 works`,
`A & B — "q"` and `a < b <b>bold</b>`.

**Set 3 — 28,408 built documents.** Random sequences of 32 head and body pieces (the composer's frame lines,
`<template>` open, close and self-closed, `<noscript>`, `<script>` and comments holding a `<title>`, an SVG
`<title>`, `<div>`, `<body>`, `<textarea>`, a `<meta>` with `>` in a value) with 11 title forms. Half start from
the composer's frame and disturb it. The reference is parse5 7.3.0 with scripting on, which is how a browser
parses: the first HTML `<title>` in the tree. The set is built to be hostile, so its counts compare the rules;
they are not rates on real pages.

| Rule | Corpus read, of 86 | Composer pages, of 3 | Set 3: WRONG title (3.14 / 3.12) | Set 3: answers that differ between 3.14 and 3.12 |
|---|---|---|---|---|
| (c) today's `page_title` | 86 | 3 on 3.14 | 2,014 / 4,221 | 2,576 |
| first `<title>` tag the parser sees (the plan's original wording) | 86 | 3 on 3.14 | 7,716 / 11,645 | 5,062 |
| (a) exact composer text: the frame lines with their exact attributes and newlines | 81 | 2 | 0 / 0 | 0 |
| **(a) the frame pattern above, chosen** | **86** | **2** | **0 / 0** | **0** |
| (a) the same frame, read from `html.parser` events | 86 | 3 on 3.14 | 0 / 0 | 1,137 |

A WRONG title is a non-empty answer that is not the reference's title. A refusal (`""` where the reference has a
title) is counted apart: the chosen rule refuses 15,631 of the 28,408, which is its design, since most of set 3
is not the composer's shape.

**(a) chosen.** It reads all 86 corpus pages, the same on both interpreters. It gives no wrong title in set 3 on
either interpreter. The pattern has no nesting and no element with content before the title, so there is no
content model to copy. The third composer page (`a < b <b>bold</b>`) is refused: the composer writes `--title`
into the page unescaped, so that title holds markup. Today's rule answers it `a < b <b>bold</b>` on 3.14, and
on 3.12 it drops the tags (measured on `<title>a <b>c</b></title>`: `a <b>c</b>` on 3.14, `a c` on 3.12).
A refusal with a note is the better answer than two answers.

**(a), exact composer text, refuted.** It misses 5 corpus pages written before the composer had today's frame
(`dashboard-archive.html`, `work-lines-archive.html`, `frag-plan-mode-question.html` and two from August). It is
no safer than the frame pattern: both give 0 wrong titles.

**(a) from parser events, refuted.** Same 0 wrong titles, but 1,137 answers differ between the two
interpreters, because the tokenizer under it differs. The pattern over text has no tokenizer.

**(b) the page declares its title in a `<meta>`, refuted.**

- 0 of the 86 pages carry such a declaration, and 0 pages declare a subject today (checked in this worktree and
  in the main checkout), so nothing is migrated either way. The cost is elsewhere.
- It is a second copy of the title. The browser tab reads `<title>`, the back-link reads the `<meta>`, and a hand
  edit to one leaves the other. A second copy that drifts is this repository's most-measured failure.
- It moves the class, it does not remove it. `_meta_contents` counts a `<meta>` wherever `html.parser` sees a tag.
  Measured on `subject`: a declaration inside a head `<template>`, a head `<noscript>` or an `<svg>` is read as
  the page's subject on both interpreters; one inside a `<textarea>` or inside the `<title>` text is read on 3.12
  and not on 3.14. A title read through the same reader inherits all of these.
- It needs a writer change in `brief-compose.py` (an escaped attribute) that (a) does not.

**(c) keep the parser and close backlog #957's three cases, refuted.** Rounds 2 and 3 are the evidence that a
fix here produces the next finding. Set 3 shows how far the copy is from the builder: 2,014 wrong titles on
3.14, 4,221 on 3.12. Closing three cases leaves the rest, and leaves the two interpreters disagreeing.

## Is this consistent with how S1's `subject` reader decided?

Yes, on the rule S1 set and on its direction of failure.

- S1: the content must be **exactly** one of four forms; anything else is refused and becomes a note. No near
  form is repaired. The title rule is the same: one shape, anything else refused with a note.
- S1: the composer is where the shape is enforced (case 2.12 refuses a subject after the first `</style>`), and
  the reader trusts only that shape. The title's shape is also the composer's, written by `compose` itself.
- S1 read the `<meta>` "as a TAG, never a regex over the text, so a declaration inside a comment or a script is
  not one". That reason does not apply here: the frame pattern is anchored at the start of the document and
  admits no comment and no script before the title, so there is nothing for a regex to mistake. Measured:
  `<!doctype html><!-- c --><title>T</title>` is refused.

## The exact change

In `scripts/page_markup.py`:

1. Delete `_HEAD_CONTENT` and the body of `page_title`.
2. Add the pattern and the reader:

   ```python
   _TITLE_FRAME = re.compile(
       r"\A﻿?\s*(?:<!doctype html>\s*)?(?:<html(?:\s[^<>]*)?>\s*)?(?:<head>\s*)?(?:<meta\s[^<>]*>\s*)*"
       r"<title>([^<]*)</title>", re.I)

   def page_title(document: str) -> str:
       m = _TITLE_FRAME.match(document)
       return " ".join(html.unescape(m[1]).split()) if m else ""
   ```

   The docstring states the frame, that every other shape is refused, and the bounds below.
3. In `subject_pages`, where a listed page's title is `""`, add one note:
   `<name>: its title is not in the shape the composer writes (or is empty), so its link shows the file name`.
   There is no such note today; an unread title is silent.
4. Update the plan's contract line for `page_title`
   (`docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md`, "the text of the first `<title>`").

`explained_html`, both generators and `brief-compose.py` are unchanged. The fixtures in `gen-backlog-page.py`
and `gen-goals-page.py` (`<!DOCTYPE html><html><head><title>…`) already fit the frame.

### Cases

Existing cases change as follows.

| Case | Change |
|---|---|
| 1.12 (white space folded; no title is `""`) | kept as is |
| 1.23 (an SVG `<title>` in the body is never the title) | kept; all four inputs give the same answers |
| 1.24 (head `<template>`) | replaced by case R2 below; its five inputs now give `""`, `""`, `""`, `""`, `""` |

New cases, each with its adjacent negative in the same case:

| # | Asserts | Inputs and expected |
|---|---|---|
| R1 | the composer's own page is read | the head `compose` returns for a title `T & U` (built by calling `compose`, not by a literal) gives `T & U`; the same head with `<link rel="x">` inserted before the title gives `""` |
| R2 | nothing with content may precede the title | `<head><template></template><title>T</title>`, `<head><noscript></noscript><title>T</title>`, `<head><style></style><title>T</title>`, `<!doctype html><!-- c --><title>T</title>` each give `""`; `<head><meta charset=utf-8><title>T</title>` gives `T` |
| R3 | the pattern is anchored at the start | `<p>x</p><title>T</title>` and `x<title>T</title>` give `""`; `\n <title>T</title>` gives `T` |
| R4 | a title holding markup is refused | `<title>a <b>c</b></title>` gives `""`; `<title>a &lt;b&gt;</title>` gives `a <b>` |
| R5 | character references are decoded | `<title>a &amp; b</title>` gives `a & b` |
| R6 | the frame tags are optional and any case | `<!DOCTYPE HTML><HTML LANG=en><HEAD><META CHARSET=utf-8><TITLE>Up</TITLE>` gives `Up`; `<htmlx><title>T</title>` gives `""` |
| R7 | the refusal is announced | a listed topic page whose title is refused yields the note in 3 above and is drawn with its file name; the same page with a frame title yields no such note |
| R8 | the same answer on both interpreters | covered by CI running the suite on 3.12 while the local run is 3.14; no case is needed beyond R4, which is the input today's rule answers two ways |

Mutations in `scripts/mutations/page_markup.json`: remove the three that anchor in the deleted code (the CL-F5
head bound and the two R2-CX-L1 template entries). Add five, each killed by the case it names: `match` to
`search` (R3); `[^<]*` to `.*?` (R4); the `<meta` alternative widened to any tag (R2); `html.unescape` dropped
(R5); the note removed (R7). A sweep-growth row follows the count.

## What happens to backlog #957

It closes with this change, in the same PR, as removed by redesign:

| #957 item | After the change |
|---|---|
| L1, the template counter's floor has no case | the counter is deleted |
| L2, `<template/>` is not counted | refused: `""`. parse5 also gives no title for that page, so the answer is right |
| L3, a head `<noscript><div>` ends the scan | refused: `""`, as today, but now with a note. This is the stated bound, not a defect |

## Bounds that remain, to be stated in the docstring

Toward a refusal (the link shows the file name, and a note says so):

- a title preceded by anything but the frame: a `<link>`, `<style>`, `<script>`, `<base>`, comment, `<template>`
  or `<noscript>` before it, or attributes on `<head>` or `<title>`;
- a title whose text holds `<`, which includes any title the composer was given with markup in it;
- a `<meta>` whose attribute value holds `<` or `>`.

None of the 86 corpus pages is refused today.

Toward a different text than a browser shows (never a different page):

- white space is folded with Python's `split()`, which also folds a no-break space; a browser folds ASCII white
  space only. Measured: `a&nbsp;b` gives `a b`. Unchanged from today.

## Stop condition

1. A finding "construct X before the title is not read" is the stated bound. It is not folded, and no element is
   added to the frame because a review found one.
2. A defect is only one of these, and each would prove this recommendation wrong:
   - a document for which the rule returns a non-empty title that is not the first HTML `<title>` a browser
     builds (set 3 found 0 in 28,408 on each interpreter);
   - a page `brief-compose.py` writes, with a title holding no `<`, that the rule refuses;
   - a topic page under `docs/explainers/` that declares a subject and is refused. Today there are 0 pages with a
     subject, so this is the observation to make when the first ones are composed.
3. If the second or third happens because the composer's frame changed, the fix is in the frame pattern's own
   line, kept beside a case built from `compose` (R1), which goes red first.
4. If a wrong title is ever shown, the retreat is fixed in advance: `page_title` returns `""` always and every
   back-link shows its file name. No third reader is written.
5. Thrashing on this component is over when a round's findings do not come from this change.

## Not written down until now

- **The composer writes `--title` into the page unescaped** (`brief-compose.py`, `compose`:
  `f"<title>{title}</title>"`). Measured: a title `a < b <b>bold</b>` reaches the page as markup. The reader
  above refuses such a title; the writer should escape it. Not part of this change. To be filed by the coordinator.
- **`subject` counts a declaration in places a browser does not treat as the page's head**, and two of them
  differ by interpreter (the list under candidate (b)). The composer's own check (case 2.12) covers a composed
  page only in part: a declaration inside a `<template>` before the first `</style>` was not tried here. To be
  filed by the coordinator; it is S1's reader, not this component.
- **Which pages reach `page_title` was never stated**: only topic pages that declare a subject, which only the
  composer produces. The design above rests on that, and the docstring should say it.

## Not verified

- No real browser was run. The references are jsdom (set 1) and parse5 with scripting on (set 3).
- The chosen pattern was run as a scratch prototype. It is not in `page_markup.py`, so no self-test or mutation
  sweep has run over it; the cases and mutations above are specified, not executed.
- Set 2 is three pages from one fragment. The composer has other paths (`--replaces`, a walkthrough); they call
  the same `compose`, which was read, not each run.
- The generated pages (`backlog-table.html`, `goals.html` and the others) are not in the corpus. They are skipped
  by name before `page_title` is reached.
