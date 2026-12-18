<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: b0e0d9f2fb0970c32aa18336ed087fd1fb3a0cd6

**R1-CX-H1** — [docs/asks/2026-12-17-backlog-status-facet.md:132](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/status-s2a-ask/docs/asks/2026-12-17-backlog-status-facet.md:132): Partial answers can become impossible to complete in the append-only ask. For backlog #13, `- backlog #13: done` is accepted by `read_answers`, but applying it fails because the item severity is missing. Appending `- backlog #13: done; item 🟡` then fails because the row is answered twice. The page offers the status and severity as separate decisions, so they can arrive in separate visits; after the first line is merged, completing it requires editing existing ask bytes.

**R1-CX-M1** — [scripts/gen-status-ask-page.py:92](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/status-s2a-ask/scripts/gen-status-ask-page.py:92): Applying any subset prevents rebuilding the walkthrough for the remaining rows. Reproducing with `- backlog #17: open`, `apply()` reports `backlog #17: open`, then `gather()` refuses with `backlog #17 has left the pending set or its pin moved since this ask was written`. The owner cannot continue through subsequent visits using a rebuilt page.

**R1-CX-M2** — [scripts/gen-status-ask-page.py:228](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/status-s2a-ask/scripts/gen-status-ask-page.py:228): The word-map decision is always emitted with an empty `data-decision`. An answer recorded in the ask is not read into this card, so rebuilding leaves this first decision open even after it has been answered.

The ask-store check passed. The 92 ask rows and all published counts match the classifier at the measured commit. The committed page’s three scripts passed `node --check`; the scratch build produced 92 cards. Both touched generator self-tests, both requested checker self-tests, and the anchors check passed. All nine new mutations made their named cases fail in the scratch copy.

## Loosening answers
LOOSENING-CHECK 4c98b3f0a14b: finding: a suite running 65 cases now passes the count guard, while master refused it
LOOSENING-CHECK 62bc8c1c158e: finding: a suite running 65 cases no longer emits the drift refusal that master emitted
VERDICT: NOT CONVERGED
