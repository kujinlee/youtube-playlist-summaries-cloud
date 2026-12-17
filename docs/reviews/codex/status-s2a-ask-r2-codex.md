<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: d41472d2bddef27117ff38c19873d982836c50e6

**R2-CX-H1 — Conflicting answers permanently block the append-only ask.** [scripts/backlog_status.py:511](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/status-s2a-ask/scripts/backlog_status.py:511). Append `- backlog #13: done` on one visit and `- backlog #13: open` on the next. `read_answers()` raises on the conflicting values, so both `--apply` and page rebuilding fail. Because the ask only grows, a later correction cannot remove the conflicting line; the same problem affects Item, Other, and word-map answers. The fold documents refusal but provides no append-only recovery.

**R2-CX-M1 — An Item card’s Other answer is recorded against the wrong decision.** [scripts/gen-status-ask-page.py:168](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/status-s2a-ask/scripts/gen-status-ask-page.py:168). Every decision card offers Other, including the Item card, but the ask grammar has only row-level `other`. For #13, appending `- backlog #13: other need clarification` rebuilds the **status** card as answered and leaves the Item card open. If `done` was already recorded, the Other answer is not shown on either card. `--apply` reports that the Item is still missing. Thus the owner’s Item answer cannot survive a rebuild on the card where it was given.

**R2-CX-M2 — An early closing heading removes unanswered rows from NEEDS YOU.** [docs/asks/2026-12-17-backlog-status-facet.md:140](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/status-s2a-ask/docs/asks/2026-12-17-backlog-status-facet.md:140). Appending only `## Answer` makes `check-ask-store.answered()` return true, while `read_answers()` returns no answers and `--apply` reports no work. The ask therefore disappears from NEEDS YOU with all 92 rows outstanding. The instructions say when to close it, but the append-only protocol cannot undo an early heading.

**R2-CX-M3 — Applied cards can claim a stale status is current.** [scripts/gen-status-ask-page.py:102](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/status-s2a-ask/scripts/gen-status-ask-page.py:102). After this ask applies #17 as `open`, a later backlog edit can change that row’s status. `gather()` accepts it solely because `decided` names this ask, and the card says “the row now reads open” using the historical answer rather than the current row. The rebuilt page can consequently disagree with the backlog.

The ask-store check passed with the required `ok —` message. The backlog-status and page-generator self-tests passed, as did the mutation-anchor check. The checker self-tests were started but had not completed when this review ended. I did not complete the requested independent mutation runs or full multi-visit scratch simulation; those remain unverified.

## Loosening answers
LOOSENING-CHECK 7936cb2e2728: finding: malformed answer lines inside fences after the answer heading are ignored where master read and refused them
LOOSENING-CHECK c7654540ffcd: finding: malformed answer lines inside fences after the answer heading are ignored where master read and refused them
LOOSENING-CHECK 66f81441f139: finding: Item-only and Other answer lines now parse where master refused them
LOOSENING-CHECK 8aec231563ea: finding: Item-only and Other answer lines now parse where master refused them
LOOSENING-CHECK 4a0fa7c40440: finding: an Item-only answer no longer fails the status-value validation
LOOSENING-CHECK 8f568d2d7f47: finding: identical repeated answers now pass where master refused a repeated row
LOOSENING-CHECK cc1193171924: finding: identical repeated answers now pass where master refused a repeated row
LOOSENING-CHECK 06cbab16cd7d: finding: identical repeated answers now pass where master refused a repeated row
LOOSENING-CHECK a141e652ed63: finding: an Item-only answer now parses where master refused it
LOOSENING-CHECK e80eeefd08ad: finding: an Item-only answer now parses where master refused it
LOOSENING-CHECK ce618bdfa61f: finding: identical repeated answers now return successfully where master refused them
LOOSENING-CHECK 4dc0684f8461: finding: a row already decided by this ask is reported applied earlier rather than skipped as not pending
LOOSENING-CHECK ccf145f87b63: finding: a partial answer now waits rather than refusing an apply
LOOSENING-CHECK c448eaac1a1c: finding: a status answer missing its required Item now waits where master raised an error
LOOSENING-CHECK 4c98b3f0a14b: finding: a suite running 67 cases now passes the count guard where master refused it
LOOSENING-CHECK 62bc8c1c158e: finding: a suite running 67 cases no longer emits the drift refusal master emitted
VERDICT: NOT CONVERGED
