<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — BLOCKER — [check-page-types.py, `subject_problems`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-958-compose-head/scripts/check-page-types.py:486)**

A fragment can pass the subject gate with a second subject outside its head. For a topic page declaring `concept`, I supplied this fragment:

```html
<meta name="subject" content="concept"><style>x{}</style><p>x</p><meta name="subject" content="bogus">
```

At `ab5a8ba71`, `subject(fragment)` refused it with `two subject declarations: 'concept' and 'bogus'`. The current reader returns `('concept', '')`, and `subject_problems` returned `[]` for the matching page and fragment. The gate should still report the second declaration. The composer refuses this fragment, but the committed-fragment gate itself is looser.

**CX-2 — MINOR — [ask_answerer.py, `write_into_page`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-958-compose-head/scripts/ask_answerer.py:772)**

A title consisting solely of a non-breaking space does not survive an answer. With `<title>&nbsp;</title>`, decoding produces `'\xa0'`, but `asked.strip()` treats it as empty and selects `Brief`. A browser would show the non-breaking space; the stated title claim permits joining ASCII whitespace, not replacing this character. I ran the exact decode and selection expression and got `'Brief'`. The new self-test also explicitly expects `Brief` for this input, so it does not protect the broader claim. The round-one ruling requested the decoded emptiness test, which explains this behavior.

## Held

All five required suites ran with a temporary `HOME` and passed: `page_markup` 336/336, `brief-compose` 346/346, `ask_answerer` 138/138, `check-page-types` 88/88, and `check-explainer-inventory` 45/45.

A generated 72-input reader comparison covered the four names, nine placements, and one or two declarations; it found no old reader refusal that also escaped the new page-level unread-declaration check. This comparison did not exercise every requested gate population. Across 134 HTML files in this worktree and 167 in the main checkout, the new unread check reported none and the old and new page-type results matched.

Five scratch mutants changed body handling, ASCII matching, duplicate-attribute selection, declaration order, and the unread count check; each produced the altered result its probe targeted. These were direct probes, not runs of the named mutation-manifest cases.

## Not checked

I did not complete the full old-versus-new gate matrix across legacy pages, new pages, fragments, and inventory members; CX-1 establishes a fragment exception. I did not establish whether repository writers can produce each of the other caller inputs, or whether their downstream effects are visible. I also did not run every new mutation-manifest entry against its named case, exhaustively check stamp inputs, or verify every changed comment and docstring.

## Loosening answers
LOOSENING-CHECK 10fef712aff3: not a loosening
LOOSENING-CHECK ea477cbbb7f2: finding: a fragment with a valid head subject and a second invalid body subject passes the subject gate
LOOSENING-CHECK 088930bd4072: finding: a fragment with a valid head subject and a second invalid body subject passes the subject gate
LOOSENING-CHECK ddbc46df40d30: finding: subject accepts a valid head subject with a second invalid subject in the body
LOOSENING-CHECK 8e85ccf4fc2d: finding: historical ignores a second historical declaration in the body that the old reader refused
LOOSENING-CHECK 881a5906e547: finding: historical ignores a second historical declaration in the body that the old reader refused

VERDICT: NOT CONVERGED
