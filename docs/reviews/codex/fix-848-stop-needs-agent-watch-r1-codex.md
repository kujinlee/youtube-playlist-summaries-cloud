<!-- codex-review: model=gpt-6.1-terra -->

**Verdict: not converged.** The hook still permits stops with an unwatched builder, and its ledger pass is not bounded by the stated four-second budget.

1. **HIGH — Command substrings falsely establish watchdog coverage.** [`check-idle-stop.py:_watchdogs` and `watched`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-848-r1cx/scripts/check-idle-stop.py:227) accept `agent-watchdog.py` and `--from-ledger` anywhere in shell command text. An unrelated `printf` command therefore covers every builder. A watchdog naming `builder-other` also covers `builder` because the path is matched as a prefix. Both returned rc 0 in the isolated probe below. Truncation can similarly leave a misleading matching prefix.

2. **HIGH — A ledger watchdog is treated as covering builders added after it started.** [`agent-watchdog.py:main`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-848-r1cx/scripts/agent-watchdog.py:369) reads the ledger once when arming; [`watched`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-848-r1cx/scripts/check-idle-stop.py:236) assumes any live `--from-ledger` command covers every builder in the later Stop-time ledger. A newly declared builder can consequently be unwatched when the hook allows the stop. This follows from the code; I did not run a timed race probe.

3. **HIGH — An unread ledger is excused by any apparent watchdog, including one for another worktree.** [`_unwatched`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-848-r1cx/scripts/check-idle-stop.py:247) suppresses `problem` whenever `commands` is nonempty. An unreadable ledger plus a named watchdog for `/elsewhere` returned rc 0 in the isolated probe. Likewise, a purported `--from-ledger` process cannot successfully arm over an unreadable ledger, yet its command is accepted as coverage.

4. **HIGH — The ledger pass has no effective end-to-end time bound.** [`ledger_builders`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-848-r1cx/scripts/agent-watchdog.py:322) starts its deadline only after resolving the main checkout and reading the ledger. Main-checkout discovery uses `session-state.py`’s default 21-second subprocess timeout. Within the pass, the deadline is checked only between entries; `newest_change_ns` walks a worktree without a deadline, and a status call can start just before expiry. These paths can exceed both four seconds and the Stop hook timeout. This is a code-path finding, not a timed reproduction.

5. **MEDIUM — A long-dead dirty builder causes a fresh block on every ordinary stop.** [`inflight_builders`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-848-r1cx/scripts/agent-watchdog.py:259) considers dirty worktrees in flight regardless of age. An isolated ledger pointing to a dirty file last modified ten days earlier returned rc 2. `stop_hook_active` does permit the continuation, but later first attempts still block until the ledger entry is closed or a watcher is armed. The specified dirty-worktree definition produces this behavior; resolving the costly stale-builder case requires a change to that definition or lifecycle.

6. **LOW — The fixture-variation gate is loosened for the new parameter.** Before, there was no exemption for `check-idle-stop.py:main.builders`; after, the diff adds `"check-idle-stop.py:main.builders": "main() has ONE call site, ..."` to `EXEMPT`. Thus that parameter can pass without satisfying the ordinary variation check. The same diff removes three existing exemptions for `decide_why` parameters, which tightens those paths.

The three requested self-tests completed separately: `check-idle-stop.py` **104/104**, `agent-watchdog.py` **99/99**, and `check-fixture-variation.py` **67/67**, each with rc 0. The latter printed its expected unreadable-population diagnostic during its test.

The probes used copies of the scripts, a newly initialized temporary repository and dirty builder, a temporary ledger, and an isolated `HOME`; they invoked `python3 <temp>/repo/scripts/check-idle-stop.py --hook` with JSON on stdin. No subject files were changed.

| Payload and ledger | Observed hook rc | Assessment |
|---|---:|---|
| Live teammate, dirty builder, no watcher | 2 | Blocks |
| Same, shell runs `printf '%s' 'agent-watchdog.py --from-ledger'; sleep 300` | 0 | False allow |
| Same, watchdog command names `builder-other` | 0 | False allow |
| Same, unrelated command with matching text in a 1,000-character payload | 0 | False allow |
| Same, `stop_hook_active: true` | 0 | Continuation allowed |
| Unreadable ledger, named watcher for `/elsewhere` | 0 | False allow |
| Ten-day-old dirty builder, no watcher | 2 | Stale entry blocks |

I did not independently run the mutation suite or establish which mutations are killed by unrelated cases. The hook and watchdog share `ledger_builders`, and the watchdog explicitly refuses an empty result, an unreadable ledger, and duplicate watch names; that shared selection does not address the post-arming ledger change in finding 2.

## Loosening answers
LOOSENING-CHECK 540afa546674: finding: parse_args can accept a quiet window without a pair when pairs_required is false
LOOSENING-CHECK 2a06f5d3c03b: finding: the from-ledger mode accepts a quiet window without an explicit pair when the ledger supplies watches
LOOSENING-CHECK 2d325f3f4f96: finding: the minimum argument count can be one when pairs_required is false
LOOSENING-CHECK 1e6fd9f06153: finding: a quiet window without an explicit pair can proceed when from-ledger supplies watches
LOOSENING-CHECK 22d6f0831a62: finding: a valid from-ledger invocation proceeds where the old parser refused the flag as an invalid pair
LOOSENING-CHECK 0be543aac653: not a loosening
LOOSENING-CHECK af9eb7981ad8: not a loosening
VERDICT: NOT CONVERGED
