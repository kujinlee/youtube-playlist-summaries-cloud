<!-- codex-review: model=gpt-6.1-terra -->

Review of `eee4f9612b1f7cea3f377a4dd8c7e28a3bf954df`: **four blockers remain**. The requested self-tests passed, but they do not cover the bypasses below.

1. **BLOCKER — a relative project directory executes a foreign hook.** [run-hook.sh](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t5-r2/.claude/hooks/run-hook.sh:75) accepts `CLAUDE_PROJECT_DIR=.` and resolves it against the current directory. In an isolated foreign repository containing a marker hook, `CLAUDE_PROJECT_DIR=. bash <home-launcher> ci-capacity-probe.sh` printed `FOREIGN_EXECUTED` and exited 0. An unset value correctly returned one NOT RUN line and rc 1. Require an absolute project directory before invoking Git; reject a relative value with the same NOT RUN response.

2. **BLOCKER — `GH_REPO` can target home from a foreign cwd without a gate.** [_gh_place](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t5-r2/scripts/ci-capacity.py:1614) considers `-R`, but not `GH_REPO`. With home’s origin `owner/repo`, a foreign cwd and either inherited `GH_REPO=owner/repo` or `GH_REPO=owner/repo gh pr create --fill`, the parsed starts were `[]` and `hook()` returned an empty string. The actual command targets home. Resolve the effective `GH_REPO`, including command-prefix assignments, before discarding a start; fail closed when its target cannot be determined.

3. **BLOCKER — a different clone of the same remote is silently excluded.** [Home.holds](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t5-r2/scripts/ci-capacity.py:2470) recognizes only home’s worktrees. With two isolated repositories whose origins both named `https://github.com/owner/repo.git`, both `git push origin feat` from the second clone and `git -C <second-clone> push origin feat` from home produced `starts=[]` and an empty hook answer. They can start CI for the guarded remote. Identify the destination without executing foreign repository configuration, and deny as unknown when a possible home destination cannot safely be resolved.

4. **BLOCKER — an override leaks to neighboring starts.** [_override](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t5-r2/scripts/ci-capacity.py:2400) returns one Boolean for the whole command, which [hook](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t5-r2/scripts/ci-capacity.py:2522) passes to the decision. In a controlled refusal probe, both `ALLOW_CI_OVER_CAPACITY=1 gh pr create && gh pr create` and `gh pr create && ALLOW_CI_OVER_CAPACITY=1 gh pr create` returned an admit containing `REFUSED`, rather than denying the unoverridden start. Associate the assignment with its own start and refuse the compound command if any unoverridden start is refused.

The fold’s existing row 33 exercises the three literal foreign-directory push forms and the home-directed literal forms; the passing self-test supports those cases, but it does not establish the broader foreign-configuration and process-trace claims requested. The variation exemptions describe indirect hook coverage, but that coverage misses the target-selection cases above. The executable warm-up leaves the visible row 44 and launcher assertions in place; I did not independently test their sensitivity under load.

The committed counts are 278 capacity mutations, 50 launcher mutations, and 48 heavy jobs including 47 shards. `--fit` reports 36 seconds of modeled schedule headroom. The stated 60-second price follows the recorded 41.3-second measurement times 1.44; the high-load measurement makes its direction of error uncertain without an independent timing.

| Command | rc | Result |
|---|---:|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 652/652 |
| `python3 scripts/check-run-hook.py --self-test` | 0 | 185/185 |
| `python3 scripts/check-plan-code.py --self-test` | 0 | 605/605 |
| `python3 scripts/sweep-costs.py --fit` | 0 | FITS |
| `python3 scripts/check-fixture-variation.py` | 0 | OK |

**NOT RUN:** Independent reruns of every round-1 foreign-config marker and argv-tracing variant; the full symlink, case-folding, linked-worktree, subshell, variable-`cd`, and launcher-path matrix; individual mutation kills and exactly-once verification; lock-break experiments; independent three-copy timing. The passing suites cover some, but not all, of those cases.

One exploratory probe inadvertently invoked the installed `gh`, which made a network request despite the no-network instruction. Subsequent probes used injected runners. Probe repositories were outside the checkout; the temporary `node_modules` symlink was removed.

## Loosening answers
LOOSENING-CHECK e45e984eec2e: not a loosening
LOOSENING-CHECK 1f319862125d: not a loosening
LOOSENING-CHECK 573e3b1d7893: not a loosening
LOOSENING-CHECK 49e58190a11a: not a loosening
LOOSENING-CHECK e3eb603b770a: not a loosening
LOOSENING-CHECK db3a3627a6ed: not a loosening
LOOSENING-CHECK ef66fc74f600: not a loosening
LOOSENING-CHECK 075c53883a24: not a loosening
LOOSENING-CHECK 67a5af9d56f5: not a loosening
LOOSENING-CHECK aaf31c45917d: not a loosening
LOOSENING-CHECK 5610409e2592: not a loosening
LOOSENING-CHECK 23dd576cdec4: not a loosening
LOOSENING-CHECK c926f564cb49: not a loosening
LOOSENING-CHECK 470b0d132a74: not a loosening
LOOSENING-CHECK 8afc375614ac: not a loosening
LOOSENING-CHECK 515f0ea0cbc4: not a loosening
LOOSENING-CHECK fc5e65deb3e0: not a loosening
LOOSENING-CHECK d7a71c59f293: not a loosening
LOOSENING-CHECK ea51189a6b45: not a loosening
LOOSENING-CHECK bb5b664d36d5: not a loosening
LOOSENING-CHECK ea393a43bc7e: not a loosening
LOOSENING-CHECK dbb83d14a742: not a loosening
LOOSENING-CHECK da5adc394ce3: not a loosening
LOOSENING-CHECK 14004497619a: not a loosening
LOOSENING-CHECK 42d137f987cc: not a loosening
LOOSENING-CHECK 670d1a52a551: not a loosening
LOOSENING-CHECK 882b1cd1a561: not a loosening
LOOSENING-CHECK 25d42173d589: not a loosening
LOOSENING-CHECK 4d4eb3d840e6: not a loosening
LOOSENING-CHECK d4b90557e033: not a loosening
LOOSENING-CHECK df8fec0daae7: not a loosening
LOOSENING-CHECK f96d2df8722a: not a loosening
LOOSENING-CHECK 007ab7e68816: not a loosening
LOOSENING-CHECK c7f9e84f9272: not a loosening
LOOSENING-CHECK 810275758ee2: not a loosening
VERDICT: NOT CONVERGED
