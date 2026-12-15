<!-- codex-review: model=gpt-6.1-terra -->

- **Medium — Cache keys collide for distinct text.** [transcript_browser.py:347](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/titles-s1/scripts/transcript_browser.py:347) encodes unpaired surrogates with `errors="replace"`. A transcript containing an escaped `\ud800` therefore hashes identically to otherwise identical text containing `?`; a cached title can be assigned to a different section. This collision was reproduced locally. Serialize with `ensure_ascii=True`, or use another lossless encoding, and add a collision regression case.

- **Medium — A failed process can supply a cached title.** [transcript_browser.py:459](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/titles-s1/scripts/transcript_browser.py:459) accepts a success-shaped JSON result without checking the process exit status. A fake or malfunctioning CLI that prints a valid result and exits nonzero will have its reply parsed and filed as a title. Reject nonzero `p.returncode` before accepting the result, with a fake-binary case covering success-shaped output followed by a nonzero exit.

- **Low — The UTC case can pass when UTC conversion is broken.** [transcript_browser.py:1610](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/titles-s1/scripts/transcript_browser.py:1610) computes its expected value with the same `_utc` function used by production. Mutating `_utc` itself to return a non-UTC time changes both sides, so case 3.19 still passes; the fixed-offset mutation only tests bypassing that helper. Use an independently specified UTC timestamp for an explicitly offset fixture, and mutate `_utc` itself.

- **Info — Requested checks passed.** The transcript browser self-test passed 79/79; `check-plan-code --self-test` passed 658/658; all mutation anchors resolved. Sweep growth is 510 seconds against a 510-second allowance, and `sweep-costs --fit` reports FITS at 96 shards.

NOT CONVERGED
