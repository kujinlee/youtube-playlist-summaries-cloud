# Keep one-press titles on the transcripts page, or fall back to titling from a command?
The redesigned title pass (backlog #967) had one review round, and that round found a bug the redesign itself caused. The architecture review agreed in advance that such a bug would mean dropping the Refresh button's titling, which changes what you asked for, so it is yours to decide.

The bug: when a title pass finishes, the page kills it a moment before it exits on its own, so a pass that worked is shown as failed (reproduced 100 of 100 times). It is a mistake in the order of two steps in one function, with no new shared state. Two smaller issues ride with it: the page reads the pass's output without a size cap, and one stated cleanup bound is weaker than the code delivers. Review: `docs/reviews/codex/plan-967-titles-r4-codex.md`.

**Decide:** keep the one-press redesign with the fixes, or take the pre-agreed retreat
- A: keep the redesign and fix it — wait briefly for the pass to exit before killing it, cap the output it reads, state the real cleanup bound [recommended]
- B: retreat — titles come only from the `--title-rounds` command; the Refresh button only rebuilds the page

## Answer
The owner chose A, keep the one-press redesign with the fixes (chat, 2026-12-15 10:14). The fold is commit 5fc505940.
