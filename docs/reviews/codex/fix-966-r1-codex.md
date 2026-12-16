<!-- codex-review: model=gpt-6.1-terra -->

- **High** — [explainer-serve.py:1495](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-966-standing-block/scripts/explainer-serve.py:1495): If the registration names a transcripts module whose file is absent, the block omits `/transcripts`. Row 966 explicitly requires it whenever registered. Render the registered link with an unavailable indication, and test this case; update the existing test that expects it to be absent.

- **Medium** — [explainer-serve.py:1494](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-966-standing-block/scripts/explainer-serve.py:1494): Registration accepts a key such as `2026-01-01-report`. The index then puts that dated page in Standing and, when built, also in Dated. Reject dated keys during registration or define and enforce a classification that satisfies both acceptance conditions; add a fixture for it.

- **Low** — [explainer-serve.py:6391](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-966-standing-block/scripts/explainer-serve.py:6391): The case claims to check that an empty dated list says so, but extracts only links. It passes if the empty-state message is missing entirely. Assert the message inside the dated section.

- **Info** — [explainer-serve.py:6361](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-966-standing-block/scripts/explainer-serve.py:6361): The requested self-test passed, 567/567. The full mutation sweep was not run.

NOT CONVERGED
