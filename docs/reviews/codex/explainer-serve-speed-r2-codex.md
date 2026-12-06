<!-- codex-review: model=gpt-6.1-terra -->

**BLOCKER — equal shard counts can hide an omitted case and a duplicate.** The merge checks each shard’s number of cases, but the digest at [explainer-serve.py:8794](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-822-r2/scripts/explainer-serve.py:8794) describes the *registered* suite, before selection. The check at [explainer-serve.py:5448](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-822-r2/scripts/explainer-serve.py:5448) validates only the selected count.

In a scratch copy, I changed `_shard_of` so that, for the real six-shard suite, shard 0 selected `cases[1]` in place of `cases[0]`. Shard 1 also selected `cases[1]`; no shard selected `cases[0]`. Each shard retained its expected count. The observed output was `self-test: 469/469 passed`, **rc 0**.

Fix: have each shard report the identities or indices it actually executed, and independently verify that they equal its expected assignment before accepting its result. Add an equal-count omission-and-duplication regression case.

The other round-1 probes held: impossible and cancelling counts, a signal-killed shard, and invalid or combined shard flags returned rc 2. The parent runs the two partition cases before starting shards and returns rc 1 if either fails. Each of the six new manifest mutations was killed by its named case or cases exactly once in scratch runs; the manifest and expected pin both contain 220 entries. The watchdog mutation’s two named cases each failed once.

The price calculation rounds 55.5 × 1.44 to 80 seconds. The growth check calculated 510 seconds, exactly covered by the two added rows. The price remains an estimate based on the documented local timing.

| Command or probe | rc | Result |
|---|---:|---|
| `python3 scripts/explainer-serve.py --self-test` | 0 | 469/469 passed |
| `python3 scripts/check-plan-code.py --self-test` | 0 | 605/605 passed |
| `python3 scripts/sweep-costs.py --fit` | 0 | FITS |
| `python3 scripts/check-sweep-growth.py --base origin/master` | 0 | 510 seconds covered |
| Six scratch manifest mutations, run by hand | 1 each | Every named case matched one red line |
| Scratch equal-count omission and duplication | 0 | 469/469 reported passed; blocker |
| Combined, empty, and out-of-range shard flags | 2 each | Refused |
| Forged counts and signal-killed shard merge probes | 2 each | CANNOT RUN |

**NOT RUN:** The full 220-mutation harness; CI timing; independent watchdog experiments for PID reuse, subreaper reparenting, slow startup, or cleanup exceeding its three-second grace. The suite’s own orphan and hung-shard cases passed, but they do not establish those scenarios. The temporary `node_modules` link was removed, and the worktree is clean.

## Loosening answers
LOOSENING-CHECK 8989d3b46cb5: not a loosening
VERDICT: NOT CONVERGED
