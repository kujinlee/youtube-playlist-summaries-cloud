Reviewed head: 73c17ee69ea051e4a68f35c3ee707535070f2675

# Backlog #958 and #959, round 3: Claude half

Subject: `git diff ab5a8ba71 HEAD`, with most weight on `73c17ee69`. "Old" is `ab5a8ba71`, "new" is this head.
Suites, HOME in a scratch folder, Python 3.14.4, all rc 0: page_markup 336/336, brief-compose 347/347,
ask_answerer 138/138, check-page-types 89/89, check-explainer-inventory 45/45.

## Findings

### CL-1 — MINOR — on an older 3.12 patch, a raw `<style>` or `<script>` in a title hides a stray declaration
FIX-INDUCED: no (it came with `3989a0483`; `73c17ee69` extends the same call to fragments).
`scripts/page_markup.py`, `unread_declaration`; reached by `check-page-types.unread` and `brief-compose.compose_kind`.

Input, as a page or as a fragment:
`<title>The <style> tag</title><meta name="page-type" content="topic"><meta name="subject" content="concept"><style>p{}</style><p>x</p><meta name="subject" content="bogus">`

- What happens on Python 3.12.9: `page_problems` and `subject_problems` answer `[]`, and `compose_kind` answers
  `('topic', '')`. Old refused all three on 3.12.9.
- Why: that html.parser reads `<style>` inside the title as an element, so it swallows the two head declarations up to
  `</style>`. It counts one subject (the stray), the head reader counts one (the real), and `1 > 1` is false.
- What should happen: refused, as on 3.12.12 and 3.14.4, where I ran the same input and all three refuse it.
- Why only MINOR: CI's 3.12 is a later patch (3.12.16 in `scripts/fixtures/strace-lines/samples.json`; I ran 3.12.12,
  not 3.12.16), so I do not count this as a loosened gate. The value read is the right one, no real page has such a
  title, and a page composed from the fragment has its title escaped and is refused even on 3.12.9.
- This is not the declined point. The declaration is in the body, not in the title, and the ruling's reason, "it only
  ever refuses", is what fails here. The docstring's "it only ever refuses" and the BOUNDS sentence of
  `check-page-types.py` describe only a declaration INSIDE a title or text area. Stating the bound is enough.
- Do not swap the count for `written != head values` untested: I ran it, and it refuses this input naming
  `page-type meta ()`, so it would also refuse such a title with no stray declaration.

### CL-2 — MINOR — no case asks a fragment whose page is not a topic page
FIX-INDUCED: yes. `scripts/check-page-types.py`, `subject_problems`, and its self-test.

- Mutant: `unread(fragments[name])` becomes `unread(fragments[name]) if kind == 'topic' else None`. 89/89 still pass.
- The code itself is right: a walkthrough page whose fragment has a second `walks` in the body, and an untyped legacy page
  whose fragment has a subject in the body, are both refused. Only the case is missing.

### CL-3 — MINOR — the `subject_problems` docstring says too little about which fragments are not asked
FIX-INDUCED: yes (the sentence was edited in `73c17ee69`). `scripts/check-page-types.py`, `subject_problems`.

- It says a page is skipped, "its fragment too", when its "page-type declaration is refused". A stray `historical`, `walks`
  or `subject` skips it as well: a good topic page plus `<meta name="historical" content="x">` in its body, with a
  fragment holding a second subject, gives one line in `page_problems` and `[]` from `subject_problems`.
- The fragment is also not asked when the page's own subject is refused, or a topic page has none. I ran both: only
  the page is named. From the code, a non-topic page declaring a subject ends the same way.
- Nothing stays hidden: the page is refused each time, so the fragment is asked once the page is fixed.
- A fragment with no page is not asked here either (`subject_problems({}, {...})` is `[]`), and neither the docstring nor
  BOUNDS says so. Old did not ask it.

## Held

1. **Still refused.** 10,335 generated documents, old against new on 3.14.4: the four names, about 23 placements, every pair in both
   orders, as page, legacy page, fragment, composed page, inventory member, replaced page and untyped recompose. The one
   input refused before and accepted now is `<meta name="x" name="page-type" ...>`: the first of a repeated attribute
   counts, as in a browser and as round 1 ruled, so it is no declaration. 150,000 random documents on 3.14.4 and
   450,000 on 3.12.12 found no stray declaration hidden from the count; 3.12.9 gave one, which is CL-1.
2. **Replaced page.** No page with a stray page-type and a second stray declaration, in either order, was recomposed
   without its type. The kind order names page-type first.
3. **Fragments.** A refused fragment is named once. Every skip leaves the page itself refused (CL-3).
4. **Real pages.** 134 HTML files here and 171 in the main checkout: none refused by the new check, and no reader's
   answer changes. Both gates exit clean on this tree.
5. **Titles.** 244 random titles (entities, double escapes, quotes, tags, no-break and other Unicode spaces,
   backslashes), each composed and then answered three times through `write_into_page`: the shown title stayed what
   was typed, apart from joined ASCII white space, and the page's subject stayed readable.
6. **Mutation entries.** All 32 entries that are new or changed since `ab5a8ba71` were applied to scratch copies, and each
   turned its named case red.
7. **My mutants, 11 on scratch copies.** Five went red: the reason not naming the declaration; `continue` dropped; the
   page asked in place of the fragment; only a subject refused; the fragment's line naming the page. Six survived:
   - CL-2's.
   - `had is None and` dropped: a page with a type is refused either way, with another message.
   - `startswith` to `in`: differs only when another declaration's value holds the text `page-type`, and then refuses more.
   - A refusal that keeps the type in `declaration`: I read this as no change, since callers test the refusal first.
   - `ValueError` swallowed in `unread`: on 3.14.4 none of nine malformed openings raised; on 3.12.9 `<![foo[` did.
   - Values compared, not counts: see CL-1.

## Not checked

- CI's exact patch, 3.12.16. The five suites ran on 3.14.4 only. The generated comparison did not finish on 3.12.9 and
  was stopped.
- A title starting with `-` through the real command line (`ask_answerer` passes `--title` and the title as two
  arguments); the title runs called `compose_page` directly.
- A real browser. "Shown title" is `html.unescape` of the title text.
- `check-page-types.py --base`, which reads git revisions; I ran it without `--base`.
- `explainer-serve.page_type` was read, not run: a stray walkthrough type now closes sending, so it fails closed.

VERDICT: CONVERGED
