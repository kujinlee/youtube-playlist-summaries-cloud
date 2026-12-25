Reviewed head: 3989a04837990fd377e50dff231125e0bd81c7b1

# Review r1, Claude half: build-958-compose-head (backlog #958, backlog #959)

Subject: `git diff ab5a8ba71 HEAD`. Suites, run with HOME in a scratch folder, on Python 3.14 and on 3.12: page_markup
332/332, brief-compose 345/345, ask_answerer 137/137, all rc 0.

## Findings

### CL-1 — MAJOR — the page-type and inventory gates accept pages they refused before
FIX-INDUCED: no. `scripts/check-page-types.py` (`page_problems`, `subject_problems`), `scripts/check-explainer-inventory.py`
(`evaluate`, rule R5), through `page_markup._meta_contents`.

The composer got `unread_declaration` to replace the refusal the old reader gave by accident. The two gates over committed
pages did not. Same input, old reader then new reader, both with HEAD's gate code:

| Committed page | old | new |
|---|---|---|
| topic page, complete head, plus `<meta name="page-type" content="walkthrough">` in the body | two page-type declarations | no problem |
| the same with a second subject, `PR #9`, in the body | two subject declarations | no problem |
| page in the legacy list, `<meta name="page-type" content="topic">` in the body | "remove the line", and no subject | no problem |
| page in the legacy list, page-type `nonsense` in the body | not a hand-written page type | no problem |
| page in the legacy list, subject in the body or in a `<template>` | declares a subject but no page-type | no problem |
| page listed `node:x`, `<meta name="historical">` in the body | "owned yet declares itself historical" | no problem |

Should happen: a declaration no reader sees is refused here too, for instance by calling
`page_markup.unread_declaration(doc, doc)` for each page.
That call returns nothing for all 134 worktree files and all 167 main-checkout files, so it costs no existing page.

Why not BLOCKER, though the brief allows it for a loosened gate: no page today is affected, the composer still refuses
all of these, and a browser does not put these declarations in the head either. Only a hand-edited page gets through.
The commit message does not mention the change in these two gates.

### CL-2 — MINOR — `stamped` is no longer idempotent, and its docstring is now false
FIX-INDUCED: no. `scripts/check-explainer-inventory.py:stamped`.

It puts the mark after the `</title>` that `_events` (html.parser) sees, then `historical` looks with `_HEAD_TOKEN`. When
something before the title ends the head for the new reader, the mark is written and never read. Input: a head holding
`<noscript><style>a{}</style></noscript><title>t</title>`. After three stamps: old reader 1 mark and a clean gate; new
reader 3 marks, and the gate still says "is listed historical but declares no <meta name="historical"> — run --stamp".
The new reader also leaves 3 unread marks with `<style><!-- a{} --></style>`, `<object></object>`, or an XHTML public
doctype before the title.
The docstring still says html.parser is "the reading `historical` uses" and "Idempotent". Should happen: `stamped`
refuses when its mark does not read back. No real page is affected: I removed any mark from each page among the 134
worktree files, stamped it, and every mark read back.

### CL-3 — MINOR — the composer's position rule has no test for a declaration after `</style>`
FIX-INDUCED: no. `scripts/brief-compose.py:compose_kind`.

Mutant: `unread_declaration(content, content.split("</style>", 1)[0])` becomes `unread_declaration(content, content)`.
The suite stays 345/345. The mutant accepts `page-type` + `<style>a{}</style>` + `subject` + `<p>x</p>`, which HEAD
refuses. The backlog #959 case uses only `<template>`. The refusal sentence is about "the fragment's first </style>",
so this is its main input.

### CL-4 — MINOR — four more mutants stay green
FIX-INDUCED: no.
- `_HEAD_TOKEN`: `body` added to the accepted tags. 332/332. The mutant reads `concept` from
  `<title>t</title><body><meta name="subject" content="concept">`; HEAD reads none. The commit claims "after <body>"; case
  1.31 tests only a `<p>` before the declaration.
- `ask_answerer.write_into_page`: title decoded twice. 137/137. The case title `a &lt; b &amp; c` is the same after two
  decodes; `a &amp;amp;lt; b` is not.
- `brief-compose`: only `<` escaped in the title, not `&`, `>` or quotes. 345/345, though the case is named "holding <, &
  and quotes". Its `&` survives a lost escape; use `&amp;lt;` or `&copy;`.
- `_HEAD_TOKEN`: `re.A` dropped. 332/332. With `re.I` alone, U+017F matches `s` and U+212A matches `k`.

### CL-5 — MINOR — attribute references are decoded by the text rule, not the attribute rule
FIX-INDUCED: no. `page_markup._meta_contents` (`_html.unescape`).

`<meta name=subject content=a&ampb>` reads `a&b`; parse5 gives `a&ampb`. An HTML tokenizer leaves a reference with no
semicolon alone in an attribute when a letter, digit or `=` follows. The comment says the head is read "as the HTML
Standard's tokenizer reads it". I found no valid subject or type that depends on it. Limit the sentence, or decode by the
attribute rule.
Same class: the name is trimmed with `str.strip()`, so by reading the code U+00A0 around a name is trimmed too.

### CL-6 — MINOR — `unread_declaration` can miss a declaration, and the composer's answer still differs by Python
FIX-INDUCED: no. `page_markup.unread_declaration`.
- It builds `dict(attrs)`, so the LAST duplicate attribute wins; the head reader takes the FIRST. The fragment
  `<meta name="page-type" content="topic"><meta name="subject" name="x" content="concept"><template><meta name="subject"
  content="PR #1"></template><style>a{}</style><p>x</p>` is accepted: one written, one in the head, not the same one.
- A second subject inside a `<title>` or a body `<textarea>` is accepted on 3.14 and refused on 3.12. The commit title
  says "the same on every Python"; that holds for the four readers, not for this refusal.

### CL-7 — MINOR — white space in a title changes on the next answer
FIX-INDUCED: no. `ask_answerer.write_into_page`.

The decode now runs before `split()`, and `split()` treats U+00A0 as space. A title typed with U+00A0 between two letters
becomes one with a plain space on the first answer. An old page titled `&nbsp;` passes `m.group(1).strip()`, decodes to
nothing, and is recomposed with an EMPTY title instead of `Brief`. Test the decoded title for emptiness, and split on
ASCII space only.

## Held
- **A, browser reading.** 300,000 random documents (two seeds) against parse5 7.3.0, on 3.14: comment shapes,
  conditional comments, doctypes, `<html>`/`<head>` attributes, mixed case, escaped scripts, partial end tags, NUL,
  quotes in unquoted values, `/` between attributes, Python-only white space, U+017F/U+212A. About 34,000 positive
  readings; none that parse5 does not put in the head. For this run I took out the CL-5 inputs and one U+212A `walks`
  name that showed up only behind a byte order mark, and dropped a leading byte order mark before parse5, as a browser's
  decoder does. The earlier run with those inputs in gave the same counts on 3.12 and 3.14.
- **A, the other direction.** The reader misses declarations a browser has (about 14,000 readings per seed) on odd heads.
  The comment states this bound. Real pages: see C.
- **B.** Attribute runs, unclosed comments, unclosed quotes, unclosed styles and white-space runs at 0.5M, 1M and 4M
  characters grow about linearly on both Pythons, worst about 4.4 s at 4M. No RecursionError or MemoryError. Peak memory
  about 1.1 GB on a 4M-character attribute run, which only a hostile file holds. Slowest real page 0.50 s (loaded machine).
- **C.** Old and new readers agree on every .html file: 134 in the worktree, 167 in the main checkout, 167 in the live
  folder (read only), 18 typed in each, on 3.12 and 3.14. No type or subject changes.
- **D, composer.** Of the misplaced declarations I tried (template, noscript, svg, after `</style>`, behind a script or
  style holding `<!--`), all are refused; the exceptions are in CL-6.
- **E.** The real composer and the real `write_into_page`, two answers in a row, kept `a < b > c`, both quotes,
  `x</title><b>y`, `a &amp;lt; b`, `&copy; &ampx`, U+1F600 and `&nbsp;` typed as text. An empty title becomes `Brief` and
  a newline becomes a space on the first answer. Pages composed before with raw `<`, `&`, `<b>` or `<!--` in the title
  show the same title after an answer. A title that is itself an option, such as `--source`, makes the answer fail with
  an argparse message; the separate `--title` argument is not new.
- **E, other scripts.** `explainer-serve.py` escapes the file name it puts in a `<title>`; `goal-tree.py` writes a
  constant; `regenerated_head` refuses `<`.
- **F, mutants killed.** `_html.unescape` removed (1.38), the `<!--->` guard cut (1.36), `.lower()` removed in
  `unread_declaration` (1.39). Two more survived and I do not count them as gaps: the name not stripped, and `>` made
  `!=` in `unread_declaration`. Ten own mutants in all.
- **G.** Eleven mutations is right (9 + 1 + 1). `check-plan-code.py --anchors .` passes. The false sentences are in
  CL-2 and CL-5; the commit title's is in CL-6.

## Not checked
- The 16.5 s predicted cost in the sweep-growth row, and the mutation sweep itself (not allowed here).
- A real browser: parse5 stood in for it.
- The other half's review of this round is in the worktree; I did not read it.

VERDICT: NOT CONVERGED
