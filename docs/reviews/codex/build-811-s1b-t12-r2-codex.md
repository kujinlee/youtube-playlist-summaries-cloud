<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: a6e01609ba0095fcf5cca61e86c1bcfd60695c1c

## Findings

**R2-1 — MEDIUM — The scan accepts an extra branch prefix that changes group membership.** [scripts/ci-capacity.py:903](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t12-r2cx/scripts/ci-capacity.py:903) validates agreement against a finite grid rather than requiring the complete modeled conditions. In a local probe, adding `|| startsWith(github.ref, 'refs/heads/batchx/z')` returned `shared` and an empty drift list, yet `group_of()` put a `batchx/z` push in `ci-heavy` while `is_heavy()` returned false. A duplicated condition also returned `shared`. This leaves the fold’s “any drift → CannotRun” claim unfulfilled and could allow a later workflow edit to put unintended runs in the shared queue.

**Proposed fix:** validate the full condition set structurally, including its cardinality, before returning `shared`; retain the grid as an additional behavior check and add the counterexample as a regression case. **Caused by the round-1 fold:** yes—the fold introduced the claim and implementation that `ci_group_mode()` rejects drift, while relying on sampled agreement.

The local group model gave `ci-heavy` to a same-repository PR and a `batch/` push, and distinct else keys to a fork PR, master push and schedule. Under GitHub’s expression semantics, `&&` binds more tightly than `||`; the explicit parentheses also group the PR guard. A missing `pull_request` property evaluates to null on push and schedule events, and neither master nor schedule has the batch prefix. The fork key includes the PR ref and cannot equal `ci-heavy`. These are offline semantic conclusions; I did not run GitHub’s hosted expression evaluator.

The scanner rejected the tested whitespace and quote changes, inverted guard and unguarded PR arm; it accepted reordered operands and the duplicate noted above. The cancellation probes preserved the line after a push, cleared it after a later matching PR run, handled two PRs on one SHA by branch, dropped a same-ID rerun once represented as in progress, used the stated SHA-only fallback for a withheld branch, and produced a `NOT RUN` note on read failure. The rerun probe models the latest attempt; it does not verify hosted run-list behavior.

The running-versus-pending wording, fork and batch reporting bounds, and merge-ready allow-list key were carried forward. I found no other regression in the fold.

Commands and return codes:

- Coordinator and both round-1 reviews, Task 12 plan, diffs, scanner and cancellation implementation, manifest pins, allow-list, and status inspection: **rc 0**.
- External archive and `/tmp/review811r2probe.py`: first run interrupted during a full mutation self-test, **rc 130**; rerun using the targeted `t12` self-test, **rc 0**. Four fold mutation rows each returned **rc 1** and failed their named cases: missing guard, inverted guard, bare shared key, and unmodeled event.
- Extra-prefix scanner probe: **rc 0**, producing the counterexample in R2-1.
- `python3 scripts/ci-capacity.py --self-test`: **rc 0**, 814/814.
- `python3 scripts/check-stalled-work.py --self-test`: **rc 0**, 290/290.
- `python3 scripts/check-merge-ready.py --self-test`: **rc 0**, 464/464.
- Final `git status --short` and `git rev-parse HEAD`: **rc 0**; worktree clean and head matched the requested commit.

## Loosening answers
LOOSENING-CHECK 142c74e182c7: not a loosening
VERDICT: NOT CONVERGED
