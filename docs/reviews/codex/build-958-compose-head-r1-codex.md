<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — BLOCKER** — [page_markup.py, `_meta_contents`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-958-compose-head/scripts/page_markup.py:909); `check-page-types.py`, `subject_problems`

Input:

```html
<meta name="page-type" content="topic"><meta name="subject" content="concept"><p>x</p><meta name="subject" content="bad">
```

The old reader raises `ValueError: two subject declarations`; the new reader returns `('concept', '')`. I ran both versions through `check-page-types.py`’s `page_problems` and `subject_problems`: the old version reports the duplicate, while the new version returns no problems. The gate should continue to refuse the second declaration, even if it is outside the browser’s head.

**CX-2 — MAJOR** — [ask_answerer.py, `write_into_page`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-958-compose-head/scripts/ask_answerer.py:771)

A title containing a non-breaking space, such as `A B` (U+00A0), is changed to `A B` on the next answer. `html.unescape(...).split()` treats U+00A0 as whitespace and joins it with an ordinary space. The recomposed title should retain the character the author supplied. This follows from the executed Python whitespace behavior; I did not run a browser verification.

**CX-3 — MINOR** — [page_markup.py, `unread_declaration`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-958-compose-head/scripts/page_markup.py:925)

For:

```html
<meta name="historical" content="old"><p>x</p><meta name="page-type" content="topic">
```

with an empty `head`, the function returns `page-type meta ('topic')`, although its docstring says it returns the first declaration. It searches by declaration type, not document position. A scratch mutant reversing that type order left the self-test green, including the new test named “first declaration written but not in the head.” Either the stated ordering should hold and be tested, or the description should state the intended priority.

## Held

The required suites ran with a temporary HOME and passed: `page_markup` 332/332, `brief-compose` 345/345, and `ask_answerer` 137/137.

Comparing old and new reader results for all four declarations found no differences among the 134 HTML files in this worktree’s `docs/explainers` or the 167 in the main checkout. That does not cover untracked pages elsewhere.

Direct callers are `brief-compose.py`, `check-page-types.py`, `check-explainer-inventory.py`, and `explainer-serve.py`; `page_markup.py` also calls its own readers, and `gen-status-ask-page.py` calls them in tests. `check-explainer-inventory.py` independently stamps historical declarations, and `ask_answerer.py` independently extracts and writes title markup.

Five applied scratch mutants were caught: removing BOM handling, using the last duplicate attribute, making tag matching case-sensitive, accepting an empty historical reason, and omitting entity decoding. The sixth, changing unread-declaration priority, stayed green. Initial scratch mutant runs lacked their fixture import path and failed before running tests; the results above are from the corrected runs.

## Not checked

I did not complete the requested full browser-tokenization matrix, multi-megabyte performance search, title round trips through multiple real answers, exhaustive declaration-writer inventory, or verification of every changed sentence and sweep-growth claim. The smaller timing probes did not establish a superlinear case. The review therefore remains incomplete.

## Loosening answers
LOOSENING-CHECK ddbc6df40d30: finding: subject declarations after body content are ignored, including invalid or duplicate declarations previously refused
LOOSENING-CHECK 8e85ccf4fc2d: finding: historical declarations after body content are ignored, including empty or duplicate declarations previously refused
LOOSENING-CHECK 881a5906e547: finding: historical declarations after body content are ignored, including empty or duplicate declarations previously refused
VERDICT: NOT CONVERGED
