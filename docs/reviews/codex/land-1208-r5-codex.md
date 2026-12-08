<!-- codex-review: model=gpt-6.1-terra -->

- **BLOCKER — [scripts/ci-capacity.py:137](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/land-1208/scripts/ci-capacity.py:137): row 19 does not refuse every launcher master refused.** The branch launcher itself is a counterexample: master requires one literal alarm expression with a numeric argument, but the branch passes the seconds through `"$secs"`. The scratch fixture also redefines `git_clean` to run an additional, unarmed `/usr/bin/git` before the armed call; the branch observes and charges only the latter.

  Command: `python3 /tmp/land1208-review/probe.py`  
  Output: `original master= None branch= ({'separate': 3, 'owner': 3}, 15, [], 3)` and `redefined master= None branch= ({'separate': 3, 'owner': 3}, 15, [], 3)`. Here `None` is master’s failed launcher term; the branch tuple satisfies row 19.

- **BLOCKER — [.claude/hooks/run-hook.sh:214](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/land-1208/.claude/hooks/run-hook.sh:214): exported-project routing can accept a usage hook invocation master refused.** In the scratch fixture, the foreign checkout’s usage hook exits 2 and the exported project’s hook exits 0. With the cwd in the foreign checkout and `CLAUDE_PROJECT_DIR` pointing at the export, the master launcher runs the former; the branch runs the latter.

  Command: run both launchers with that cwd and `CLAUDE_PROJECT_DIR`, passing `usage-pace-test.sh`.  
  Output: `master rc=2` and `branch rc=0`. This is a refusal difference under the review’s stated definition, although routing to the project copy is documented as intentional.

- **MEDIUM, filed — [scripts/check-run-hook.py:855](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/land-1208/scripts/check-run-hook.py:855): a high reading is not always red at once.** A low reading in the same run causes a retry and discards the high reading. A subsequent clean run passes.

  Fixture: call `observe_calls` with a log containing readings `[6, 4]` on its first run and `[5, 5]` on its second.  
  Output: `runs= 2 returned= [(5, 'status'), (5, 'status')] faults= []`.

The other requested probes and checks produced:

- `python3 /tmp/land1208-review/probe.py`: alarms of 2, 3, 4 and 6 seconds each produced six row-19 faults, with charges 6, 9, 12 and 18 respectively. An expression that arms 6 produced six faults and charge 18. The owner-arm fourth call produced counts `{'separate': 3, 'owner': 4}`, charge 20 and site count 4.
- Three concurrent copies of `python3 scripts/check-run-hook.py --self-test` each exited 0 with `261/261 self-test cases passed`. This run showed no false red. A low reading on all three attempts can nevertheless become a false red under sufficient scheduling delay; the retry loop is bounded to three attempts.
- `python3 scripts/ci-capacity.py --self-test --part t11` exited 0 with `41/41 self-test cases passed`.
- In a scratch archive under `/tmp`, dropping the owner layout killed the first new mutation: exit 1, `37/41 self-test cases passed`. Charging the first layout instead of the maximum killed the second: exit 1, `40/41 self-test cases passed`, with owner charge 15 instead of 20.

## Loosening answers
LOOSENING-CHECK aaf31c45917d: not a loosening
LOOSENING-CHECK 310f0d015957: not a loosening
LOOSENING-CHECK 086521c531df: not a loosening
LOOSENING-CHECK c07b04ed90c7: finding: with an exported project and a foreign checkout, the project usage hook can exit 0 where the foreign usage hook master ran exited 2
LOOSENING-CHECK 41f5df146e3d: not a loosening
LOOSENING-CHECK 0f42de057223: not a loosening
LOOSENING-CHECK dc1aae130f8d: not a loosening
LOOSENING-CHECK 817c64551d3b: not a loosening
LOOSENING-CHECK 8215ba5b60e7: not a loosening
LOOSENING-CHECK b1d917b48070: finding: row 19 accepts the branch launcher and a redefined git_clean with an extra unarmed absolute-path git where master finds no literal numeric alarm expression and refuses
LOOSENING-CHECK a5a8bd115fd1: not a loosening
LOOSENING-CHECK 8121e685925e: finding: the observed 15-second launcher term passes when master computes no term because its required numeric alarm expression is absent
VERDICT: NOT CONVERGED
