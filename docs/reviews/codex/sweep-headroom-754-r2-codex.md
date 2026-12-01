<!-- codex-review: model=gpt-6.1-terra -->

**High — Indirect seed assignment bypasses the fit check.** [scripts/sweep-costs.py:521](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/sweep-headroom-754/scripts/sweep-costs.py:521) rejects other lines containing the literal word `SEEDS`, but shell indirection can change that variable without spelling it. In an archived copy, I inserted these lines after the existing `fi`:

```bash
var=SEE
var+=DS
if [ "$EVENT" = schedule ]; then printf -v "$var" "0,1,2"; fi
```

The scheduled sweep receives three seeds, while `--fit` reports two and exits 0. Its own model then predicts about 10,617 seconds against the 7,380-second budget; the job limit is 7,500 seconds.

**Medium — The fit check ignores a step-level timeout.** [scripts/sweep-costs.py:488](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/sweep-headroom-754/scripts/sweep-costs.py:488) accepts the job timeout without checking for a tighter sweep-step timeout. Adding `timeout-minutes: 1` to the mutation step in an archived copy leaves `--fit` at rc 0, although GitHub would stop that step after one minute. The separate `check-plan-code` timeout pin is intended to catch this edit, so this is a gap in `--fit`’s unknown-shape contract, not an unguarded change to the combined CI checks.

The **2 × 600 seconds per seed** term is justified as a conservative allowance for one tail mutant: each seeded suite run has the ceiling, and a survivor can receive one fresh rerun. It is not a bound for multiple tail mutants, as the workflow states. Under that model, the minimum whole-minute limits are 121 and 62; the committed 125 and 65 are the next five-minute values and both are below GitHub’s 360-minute maximum.

The manifest contains 74 sweep-cost mutations, matching the pin. I manually applied five new mutations in an archive copy; each self-test exited 1 and `parse_fail_names` returned its named `expect` case. This samples rather than independently verifies every mutation. `ACCOUNTED_MENTIONS` matches the final timeout line exactly; it is the only changed `ci.yml` line mentioning `pull_request` or `github.event_name`.

Requested checks:

- `sweep-costs.py --self-test`: **62/62, rc 0**
- `sweep-costs.py --fit`: **rc 0**
- `check-merge-ready.py --self-test`: **463/463, rc 0**
- `check-sweep-growth.py --base origin/master`: **rc 0**, growth 764.8 s covered by 765 s allowance

VERDICT: NOT CONVERGED
