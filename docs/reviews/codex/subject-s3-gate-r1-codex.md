<!-- codex-review: model=gpt-6.1-terra -->

**High — an element on the wrong card can impersonate the subject’s card.** In [scripts/check-page-types.py:573](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/subject-s3-gate/scripts/check-page-types.py:573), any element with a recognized ID is treated as a card. For a topic page `x.html` declaring `backlog #7`, this built backlog markup passes `backlink_problems` with no findings, even though the link is on row 9’s card and row 7 has no card linking it:

```html
<article class="item" id="i9">
  <div id="i7"><p class="explained"><a href="/x.html">x</a></p></div>
</article>
```

Restrict card recognition to the generators’ actual card elements and classes, and add a negative case for a recognized ID nested inside a different card.

## Loosening answers
LOOSENING-CHECK 30b93d07670e: not a loosening
LOOSENING-CHECK c283e27c6fd3: not a loosening
LOOSENING-CHECK 3bc6eaed4220: not a loosening
LOOSENING-CHECK 8fbf00ff13b4: not a loosening
VERDICT: NOT CONVERGED
