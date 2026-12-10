<!-- codex-review: model=gpt-6.1-terra -->

**X2-H1 — HTML CDATA-like declaration hides a visible section**

Severity: HIGH. BLOCKER: **yes**. Caused by this branch: **yes**. [scripts/check-page-types.py:249](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-s4-gate/scripts/check-page-types.py:249)

A committed typed page containing:

```html
<![CDATA[><section class="needs">visible</section>]]>
```

exited **0** on Python 3.14 and 3.12. An HTML5 `parse5` parse finds the `section`: in HTML, this is a bogus comment ending at the first `>`, followed by a visible section. Python’s parser instead consumes the section as part of the declaration. Commit `d753bcb0` exits **1** on this exact input.

Fix: use HTML5-compatible tokenization for section detection, or conservatively return CANNOT RUN for declarations whose interpretation differs.

**X2-M1 — Python 3.12 reports textarea text as a section**

Severity: MEDIUM. BLOCKER: **no**. Caused by this branch: **no** for the tested typed page. [scripts/check-page-types.py:249](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-s4-gate/scripts/check-page-types.py:249)

A committed typed page containing `<textarea><section class="needs">example</section></textarea>` exits **1** on Python 3.12, although an HTML5 parser treats the markup as textarea text. Python 3.14 exits **0**. Commit `d753bcb0` also exits **1** on this input. The branch’s extension of section checking to legacy pages exposes those pages to the same problem.

Fix: use HTML5-compatible parsing, including raw-text and RCDATA handling, consistently across supported Python versions.

**X2-M2 — Non-breaking space is treated as a class separator**

Severity: MEDIUM. BLOCKER: **no**. Caused by this branch: **yes**. [scripts/check-page-types.py:279](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-s4-gate/scripts/check-page-types.py:279)

A committed typed page containing `<section class="foo&nbsp;needs">` exits **1** on Python 3.12. The decoded non-breaking space is part of one HTML class name, but Python’s `split()` treats it as whitespace and invents a `needs` class. Commit `d753bcb0` exits **0** on this input.

Fix: split class values on HTML’s ASCII whitespace characters only.

**X2-M3 — An inert button satisfies the built-page identity check**

Severity: MEDIUM. BLOCKER: **yes**. Caused by this branch: **no**. [scripts/check-page-types.py:265](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-s4-gate/scripts/check-page-types.py:265)

For each generated type, I supplied a built file consisting of `<template><button data-page="TYPE"></button></template>`; the goal-tree file also had the two required section tags. `--built` exited **0**, although the only purported refresh buttons are inert template content. Commit `d753bcb0` also exits **0**.

Fix: require the button to be in active document content, and validate enough of the built page’s expected structure to establish its identity.

## Commands run

- `python3 scripts/check-page-types.py --self-test` and `python3.12 scripts/check-page-types.py --self-test`: **59/59 passed** on each.
- `python3 scripts/check-page-types.py --base origin/master` and the Python 3.12 equivalent: **exit 0** on each; both reported generated sections unchecked without `--built`.
- In one scratch clone, committed parser cases and ran the gate against the original branch tip. Entities, tab/newline class separators, capitals, malformed comments and a BOM were detected. The CDATA result is X2-H1; unclosed script/style content and a NUL-containing class passed in the tested cases.
- Compared the CDATA and textarea cases with `parse5`, and ran the old and new gates against the concrete finding inputs. `html5lib` was unavailable.
- Committed a nested `.HTML` page, a newline-containing `.html` name and a directory symlink: all three were refused and named. `.htm` and `.xhtml` were outside the gate’s documented `.html` page scope.
- Applied six new mutations individually in the scratch clone and ran their named self-test cases: all six cases went **red**.
- Ran the synthetic `--built` files through both versions: both exited **0** as described in X2-M3.
- Deleted the scratch clone; `git status --short` was empty. No tracked files were modified in the review checkout.

VERDICT: NOT CONVERGED
