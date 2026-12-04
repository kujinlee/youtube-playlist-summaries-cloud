<!-- codex-review: model=gpt-6.1-terra -->

**Findings**

1. **High — malformed resource tables are accepted** — [ci-capacity.py:74](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t1-cx/scripts/ci-capacity.py:74). A copy of the table with `schema: "nonsense"`, `not_limited: []`, and an extra `unexpected` key loaded successfully; observed output: `malformed table accepted: nonsense`. The loader checks only selected keys and three counts, so wrong types, missing nested entries and unknown keys can pass. Validate the complete supported schema, including nested keys and types, and raise `CannotRun` naming the offending key.

2. **High — malformed shard lists produce counts** — [ci-capacity.py:181](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t1-cx/scripts/ci-capacity.py:181). Constructed `shard: []` returned `0`; `shard: [1,,2]` returned `2`. Empty elements are silently discarded, so an unreadable matrix can be treated as a valid measurement. Reject empty lists and malformed elements with `CannotRun`, and test both inputs.

3. **Medium — inline trigger map bypasses the types scan** — [ci-capacity.py:166](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t1-cx/scripts/ci-capacity.py:166). `pull_request_types("on: {pull_request: {types: [opened]}}\n")` returns `[]`. Recognize this valid inline form or fail loudly when the scan cannot interpret it; add a fixture.

4. **Medium — a load-bearing count mutation survives** — [ci-capacity.py:208](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t1-cx/scripts/ci-capacity.py:208). Replacing the shard list with `set(_shards(...))` survived: **37/37**, rc 0. Duplicate matrix entries represent separate jobs, but every current fixture uses unique entries. Add a duplicate-shard fixture asserting the full list length and cover this mutation.

5. **Low — a self-test passes for the ambient absence of a trigger** — [ci-capacity.py:336](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t1-cx/scripts/ci-capacity.py:336). Making `dispatch_triggers` always return `[]` leaves the real-workflow case green. The separate positive fixture does fail, but this case alone cannot detect a broken scanner. Pair the real-file assertion with an injected dispatch trigger and assert that it is reported.

The fixture-variation change adds a pin only for the new script; its existing per-script enforcement is unchanged. It is consistent with the gate’s pinning mechanism and does not weaken other scripts.

| Check | rc | Result |
|---|---:|---|
| Capacity self-test | 0 | 37/37 passed |
| Prescribed mutation command | 1 | No coverage verdict: coordinator-owned mutation count is not registered |
| Six manifest mutations applied in memory | 0 | All six killed by their named cases |
| Additional shard-deduplication mutation, in memory | 0 | Survived, 37/37 |
| Fixture-variation self-test | 0 | 67/67 passed |
| Fixture-variation invocation with `ci-capacity.py` | 2 | Population empty; not checked |
| Constructed input probe | 1 | Observations above; later in-memory test initially lacked `fixture_git` on the import path and was rerun successfully |
| Git status | 0 | Clean |

**NOT RUN:** historical test-first step, which cannot be established from the delivered commit; GitHub, network, and later-task checks. The prescribed mutation harness did not measure coverage.

VERDICT: NOT CONVERGED
