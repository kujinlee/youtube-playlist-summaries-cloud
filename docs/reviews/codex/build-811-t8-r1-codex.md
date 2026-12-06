<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: 859354f9bf8c216847744e637108e6a0ba50df89

**BLOCKER — [scripts/check-stalled-work.py:840](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t8-cx/scripts/check-stalled-work.py:840): A failed capacity query is silent in a clear hook.** The real `gh_in_flight`, driven by fakes returning rc 1, malformed JSON, and a deadline exception, produced a `heavy CI run count NOT RUN` note in each case. Passing each note to `hook_block` with rc 0 returned `None`: the clear-state filter retains only stale-agenda notes. Include capacity failures in that filter and test the clear hook for each failure mode.

**BLOCKER — [scripts/check-stalled-work.py:1006](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t8-cx/scripts/check-stalled-work.py:1006): Creation order can cancel the first-started run.** With older run 10 queued and newer run 11 already in progress, the action was `cancel all but the front (run 10): gh run cancel 11`. Sorting by `createdAt` keeps the queued run and names the already-running run for cancellation. Use a reliable start-order signal, with a deterministic tie-breaker, and test queued-versus-running and reordered responses before emitting cancellation instructions.

**MEDIUM — [scripts/mutations/check-stalled-work.json:2005](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t8-cx/scripts/mutations/check-stalled-work.json:2005): Mutation failures are not isolated to their named cases.** The `>=` mutation names row 2 but also fails rows 3 and 4; the all-runs mutation names row 3 but also fails row 8. Re-anchored mutations likewise produce additional failures. All named cases did fail; the requested “only that case” condition does not hold. Adjust the cases or mutation expectations if isolation is required.

| Probe | Input and observed output |
|---|---|
| Count and boundary | One heavy run produced no fact; three heavy runs mixed with master push, scheduled and completed runs produced count 3, matching `heavy_in_flight`. The suite’s limit-2 case passed at two and three runs. |
| Front and cancellation | Reordered runs with equal creation timestamps kept the lowest ID and cancelled the others. The older-queued/newer-running probe produced the wrong action described above. |
| Failure reporting | rc 1, malformed JSON and deadline exceptions each produced one reason-bearing note; a clear `hook_block` returned `None` for all three. |
| Concurrency and deadline | A barrier fake observed exactly five concurrent `--status` calls through `b.call`: queued, in progress, waiting, requested and pending. A full hook with sleeping fake queries returned framed `CANNOT RUN` in 15.02 seconds. |
| Hook tier and shaping | The nine-item hook self-test passed; `OVER-CAPACITY` has tier 0. A branch containing backticks was replaced by `<branch name withheld: not [A-Za-z0-9_./-]{1,80}>`. |
| Other changes | The seven fixture exemptions describe forwarding or variation at helper callers; the relevant suite cases passed. The shipping pin adds the new stalled-work-to-capacity edge. The governance exclusion follows the already-excluded stalled-work hook’s new dependency. The cost update fits the modeled schedule with 9 seconds remaining. No additional loosening was established in these changes. |
| Mutations and anchors | The manifest contains 159 entries. The diff contains six new and four changed existing mutation entries; all ten failed their named cases in the scratch clone, though several also failed other cases. Checked anchors in the JSON manifests had zero missing or duplicate occurrences. |

| Command | rc | Result |
|---|---:|---|
| `python3 scripts/check-stalled-work.py --self-test` | 0 | 264/264 passed |
| `python3 scripts/ci-capacity.py --self-test` | 0 | 681/681 passed |
| `python3 scripts/check-selftest-counts.py --only scripts/check-stalled-work.py` | 0 | One pinned suite verified |
| `python3 scripts/check-fixture-variation.py` | 0 | Passed |
| `python3 scripts/sweep-costs.py --fit` | 0 | Fits, 7671/7680 seconds |

**NOT RUN:** A separate injected `cancelled` status count probe was not run. The manifest diff did not contain nine changed existing mutation entries; four were individually exercised. The review did not establish actual GitHub start timestamps or query them over the network.

## Loosening answers
LOOSENING-CHECK c5557666c2f2: not a loosening
LOOSENING-CHECK 6d47c7733819: not a loosening
LOOSENING-CHECK d9c18d673c14: not a loosening
LOOSENING-CHECK b1e4d92136c9: not a loosening
LOOSENING-CHECK 2f36ce45b038: not a loosening
LOOSENING-CHECK 8f5bfa25a5a9: not a loosening
LOOSENING-CHECK b195285352f6: not a loosening
LOOSENING-CHECK 0aa2979b4ef2: not a loosening
LOOSENING-CHECK fbcc50f64ec7: not a loosening
LOOSENING-CHECK 3a0627564bc6: not a loosening
VERDICT: NOT CONVERGED
