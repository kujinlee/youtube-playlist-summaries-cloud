<!-- codex-review: model=gpt-6.1-terra -->

## Findings

No findings.

## Verdict

Reviewed head `e8806ed23ca4e31f5b3859a6f5f834dab6cbd31b`. The self-test passed **987/987** both in the worktree and in a `git archive HEAD` copy without `.git`. All three new and three re-anchored mutations were killed by their expected cases.

The regeneration-clone test checks the generated HTML for the behind-line text, and its environment restoration is protected by `finally`. The folded shallow-history and ancestry checks did not yield a concrete false green in this review.

VERDICT: CONVERGED
