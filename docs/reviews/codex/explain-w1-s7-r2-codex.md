<!-- codex-review: model=gpt-6.1-terra -->

## Findings

- **Medium — A precondition refusal can itself raise a traceback.** [check-explain-wave1.py:957](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s7/scripts/check-explain-wave1.py:957) evaluates `_css()` while constructing the new exception tuple. In an archive copy, remove `scripts/check-shipping-sets.py` and run `python3 scripts/check-explain-wave1.py --acceptance --world /tmp/explain-missing-world --port 7391`. The live-port `NotRun` is raised, but loading the missing reader while handling it raises `FileNotFoundError`; the command exits **1 with a traceback**, replacing the expected CANNOT RUN rc 2. This failure is introduced by the fold.

- **Medium — An invalid port still escapes as a traceback.** [check-explain-wave1.py:863](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s7/scripts/check-explain-wave1.py:863) accepts an integer without checking its socket range. In a non-git archive, run `python3 scripts/check-explain-wave1.py --acceptance --world /tmp/explain-invalid-port-world --port 65536`. `preflight` raises `OverflowError` from `connect_ex`; the command exits **1 with a traceback**, rather than CANNOT RUN rc 2. The same issue applies to negative ports.

- **Low — Backlog #788’s acceptance condition contradicts one of its fixes.** [backlog.md:730](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s7/docs/backlog.md:730) permits either live `date` logging **or** an owner ruling accepting transcript timestamps. Its FAILS IF nevertheless fires whenever the owner’s ruling is absent. A wave-2 plan that implements live logging without seeking the alternative ruling satisfies the stated fix but fails the stated test.

The ordinary non-git source reproduction now returns CANNOT RUN rc 2 without a traceback. I did not establish another reachable use of the added catches that should report NOT MET, or a concrete genuine bug swallowed by them.

All five new manifest edits have distinct anchors occurring once. Applying each edit separately in the archive made its named case fail: each run returned rc 1 with **130/131** passing.

The listed timing lines independently sum to **31 runs / 579 minutes** and **37 runs / 871 minutes**. The latter is 14.52 hours; 871/285 and 871/525 round to **3.06** and **1.66**. I found no stale old figures in the current timing, steering-page, roadmap, or wave-1 plan references searched. The steering-page grade says reconstructed. Row #765 records the missed prerequisite; I did not independently establish the full commit-content claim in #763.

## Return codes

| Check or experiment | rc | Result |
|---|---:|---|
| `check-explain-wave1.py --self-test` | 0 | 131/131 passed |
| `check-fixture-variation.py` | 0 | Passed |
| `check-docs.py` | 0 | Passed |
| `check-review-rounds.py` | 0 | Passed |
| `gen-backlog-page.py --self-test` | 0 | 253/253 passed |
| `check-selftest-counts.py --changed` | 0 | 68 changed-scope suites verified in the worktree |
| Non-git acceptance | 2 | CANNOT RUN, no traceback |
| Five individual mutations | 1 each | Each named case failed |
| Invalid port; missing reader on refusal | 1 each | Tracebacks, as above |

**NOT RUN:** The full mutation sweep and a live end-to-end acceptance run after the fold. The `--changed` count check cannot determine its scope in a non-git archive; its successful result above is from the read-only worktree.

VERDICT: NOT CONVERGED
