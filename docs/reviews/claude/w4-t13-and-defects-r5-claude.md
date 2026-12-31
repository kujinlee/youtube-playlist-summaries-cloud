Reviewed head: bd8a95086cdad0be4f5310d0975e8d1d3a299e28

## Findings

### CL5-1 — MINOR — the self-tests of `scripts/explainer-serve.py` and `scripts/regen-pages.py`

**Claim:** no state that master's suites turned red now passes (claim G).

**What is true instead:** five cases (one of them in two suites) that measured seconds on master no longer see a delay that is written as a loop of short sleeps in the production code. Measured on scratch clones of origin/master (e3186da90) and of this head, the same plant in both:

| Plant in `scripts/explainer-serve.py` | master's suite | this head's suite |
|---|---|---|
| `_stop_git`: 3 x 1 s before `p.terminate()` | red, "are drained for a BOUNDED time" | green |
| `after_fork`: 60 x 0.1 s once the child has exited | red, "a child that already EXITED" and "under SIGCHLD = SIG_IGN" | green |
| `run_in_group`: 3 x 1 s before the group gets SIGTERM | red, "the runner's whole process group is gone" | green |

First run, plants 1 and 2 together: master 572/575, rc 1; head 577/577, rc 0. Second run, plant 3: master 574/575, rc 1; head 577/577, rc 0. The first plant in the suite of regen-pages.py: master 174/175, rc 1 (the same case); head 176/176, rc 0.

The first row is CX2-1 of round 2, ruled a Minor and declined. The other two rows are the same trade and were not named there. The trade is stated: the docstring of `_clock_races` says it does not see "any sleep in a loop (a long delay in short turns too, in production code as well)". No production code has such a delay, so nothing a user meets is let through; only the suites see less.

**Smallest fix:** none in this pull request. If the sight is wanted back, one wide ceiling (30 s against a planted hang) per case.

### CL5-2 — MINOR — `scripts/compaction-state.py`, `merges_since`

**Claim:** a log that master refused is still refused (claim G).

**What is true instead:** the cut at `LOG_CUT` = 1,000 characters hides two malformed logs. Both functions called on the same input:

```text
1000 blanks + junk before the first NUL | master ValueError | head (1, 1, 's', 'id')
a time of 1000 digits + "x"             | master ValueError | head (1, 0, '', '')
no NUL, empty, junk head, bad time, bad second record, empty record | ValueError in both
```

The first is CX2-2 of round 2 and CX4-3 of round 4 of small-defects-1131, declined; the second is the other half of CX4-3. The text comes from the hook's own `git log --format=%x00%ct %H %s`, and I know of no way for git to write either.

**Smallest fix:** none needed; `log.partition("\0")[0].strip()` for the head would close the first.

### CL5-3 — BLOCKER — `scripts/goal-tree.py`, `_self_test_composed_here`, its third case (merged with backlog #1140)

**Claim:** the three cases "do not depend on this machine" (claim C), and the mutation sweep can measure goal-tree.py.

**What is true instead:** the third case needs this checkout to be a git repository. It asks for the worktree list in `SCRIPTS.parent` and wants git to be asked each time (`[7, 8]`), which holds only where a `.git` stands above it. `check-plan-code.py` runs every suite in a stage that `stage_tree` copies into a temporary folder, and that stage has no `.git`. So the control run of goal-tree.py is red there. By the code after `control_parts`, the harness then reports "CANNOT RUN — control run of ... did not prove the suite works" and skips the target, so no mutation of goal-tree.py is measured and the sweep of this pull request fails.

Command: a small script that loads this head's `check-plan-code.py` and calls its own `stage_tree`, `control_parts` and `control_is_green` for `scripts/goal-tree.py`. No mutation was applied and `--mutate` was not run. The `node_modules` entries were left out of the stage, because the clone has none. Output:

```
stage problems []
stage has .git: False
rc 1 control_is_green False 105 s
[FAIL] backlog #1140: git answers once about this checkout's commit and state and about worktrees where no repository is; ...
  got [[1, 1], [2, 3], [4, 4], [5, 6], [1, 1], [7, 7], [8, 9]], want [[1, 1], [2, 3], [4, 4], [5, 6], [7, 8], [9, 9], [10, 11]]
1235/1236 self-test cases passed
```

The whole suite in a `git archive` copy of this head gives the same one red case, 1235/1236, rc 1. Master (e3186da90) does not have the case; its suite in such a copy had one other red, the deadline case backlog #862 R1-CX-5 (1209/1210), which I did not run again alone. In a clone with `.git` the three cases are green.

**Smallest fix:** ask in the test's own repository instead of this checkout: replace `(me, worktrees)` with `(str(pathlib.Path(td) / ".git"), worktrees)`. The wanted list stays as it is. Tried in the copy without `.git`: the three cases are green under Python 3.14 and 3.12, and the case now also goes red when `_composed_here` looks for `.git` only in the folder itself and not in its parents, which no case saw before. After the fix, run the control in a stage again.

### CL5-4 — MINOR — `scripts/goal-tree.py`, `_self_test_composed_here`, its first case

**Claim:** the cases do not depend on this machine or on the Python version (claim C).

**What is true instead:** with `FORCE_COLOR=1` in the environment and Python 3.14 the first case is red: the real child writes its traceback in colour (`\x1b[1;35mValueError\x1b[0m: ...`) and the composer in process writes it plain. Python 3.12 is green with the same variable. No script, workflow or setting I searched (`.github`, `scripts/*.py`, `scripts/*.sh`, `.claude/settings.json`, `package.json`) sets it, so only a person who does meets this.

**Smallest fix:** start the case's real child with `PYTHON_COLORS=0` (tried: it wins over `FORCE_COLOR`).

## Held

**G, by group (74 ids; 9 are answered "finding" for CL5-1 and CL5-2):**

- `check-explain-waves.py`, 8 ids. `wave1_suite_rule` takes the old prefix and the old summary pattern as defaults, and the wave 1 target calls it with those; only the new `w4_suites_rule` passes others. `_w4_git` still raises NotRun when git exits non-zero, `w4_child` still runs in the project's own folder unless told otherwise.
- `compaction-state.py`, the other 8 ids. `merges_since` still raises ValueError for a log without NUL, a head that is not blank and a time that is not a number; `handoff_line` turns that into NOT READ. A log it did not read to its end is said to be so.
- `explainer-serve.py`, `after_fork`: only a `sleep` argument was added. FAIL, rc 1, the reap and the removal of its own record stand.
- `explainer-serve.py`, stopped git: the cases compare the exact time limit of each wait, that git is dead and its child alive. A git that is killed before it could clean up is still red.
- `explainer-serve.py`, the fetcher: `_poked(3, True)` still asks for under 1 s of real time, in one of three tries, and for no `join` at all. The 2 s wait that round 1 of small-defects-906 planted misses all three tries.
- `explainer-serve.py`, the hung shard: gone, CANNOT RUN printed, no traceback, and each sleep of the watchdog compared with its constants. The lines that name a case or start the child of a case assert nothing themselves.
- `explainer-serve.py`, `_equal_or_say` moved to module level unchanged; the fixed 0.3 s sleep before a child's end was read is gone, which asks for more, not less.
- `gen-features-page.py` and `goal-tree.py` line 6982: `os.path.isfile` in place of `Path.is_file`; a missing file is still CANNOT RUN.
- `goal-tree.py` line 6939: the refusal to write the served page directly compares by `_same_page`, which knows every spelling the old comparison knew and also hard links and folders by identity.
- `goal-tree.py`, the other 5 ids: the same calls inside a `try` that turns an error into a red case, and a moved clock for a real sleep that still outlasts the budget.
- `regen-pages.py`: the stopped git cases as in `explainer-serve.py`; line 990 is a case's name.
- `suite_parts.py`, 3 ids: a green part now shows its `NOT RUN:` lines as well. It reports more than before.

**A.** For each of the three merges I compared every file that either parent changed since the merge base. A file that one parent changed is byte for byte that parent's. In a file that both changed, the count of every line is the base's plus both parents' changes, with one exception: the docstring count of `goal-tree.py` in 16a255547 (1233 and 1235 became 1236). No merge changed a file that neither parent changed. In `docs/backlog.md` at the head no number stands twice, and rows 1110, 1111, 1061, 1134 and 1138 to 1141 stand once each. `decision-log.jsonl` and `sweep-growth.jsonl` hold no line twice.

**D.** 26.2 s x 65.2 / 124.1 gives 14 s; 41.5 s x 13.8 / 67.5 gives 8.5 s, set to 10 s "to stay on the high side". Both sources say ESTIMATE, and row 1140 stays open to replace them.

**B.** With the parts cut to two and two `fixture_git.not_run` calls planted in part t11, ci-capacity.py's suite ends with rc 4. It prints `t11 | NOT RUN: planted case one — planted` and the same for case two, then `NOT RUN: case 1 of 2 of the parts — its name is on the NOT RUN: line of its part, above` (and 2 of 2), and `2 cases NOT RUN`. Both names stand above the sentence, so it is true. No part of ci-capacity.py calls `not_run` today. Bound, already in row 1111: a red part shows only its last 20,000 characters.

**C, the rest.** 24 changes to `_composed_here`, each run against the three cases under Python 3.14.4 and 3.12.9 with the same results. 22 turn a case red: exit code, output, last line on stderr, name in a refusal, limit, idle stand-ins, other commands, answers kept for too many questions. Two stay green: `.git` looked for only in the folder itself (CL5-3's fix closes it), and a `.git` file not counted (seen only in a linked worktree, and I ran in a clone). The three cases are also green from another working folder with `COLUMNS=20` and `NO_COLOR=1`. The question about a folder in no repository is asked at `/`, so the temporary folder is not used for it. Load was not varied.

**F.** `git grep` over docs/, .claude/ and .agents/ (reviews, asks, specs, plans and explainer pages left out) for SendMessage, foreground and background work, `--watch`, waits on CI, 270 s, and final message or report. The live texts it found agree with rules 1 and 3: `.claude/hooks/agent-long-call.sh`, docs/plugins.md "Bounded wait", the optimization register's row 15 and the memory files. What says otherwise is dated history.

**E.** Each suite prints the count its docstring states: goal-tree.py 1236 (1236/1236, rc 0, in a clone), session-state.py 221 (221/221, rc 0) and ci-capacity.py 1170 (1170/1170, rc 0, in 91 s), the last two in a stage without `.git`.

**The stage control of the other changed scripts,** checked because of CL5-3: green for session-state, explainer-serve, regen-pages, suite_parts, fixture_git, ci-capacity, pre-ci-gates, mkt_isolate, compaction-state, gen-backlog-page, gen-features-page, agent-watchdog, brief-compose, check-stalled-work, check-idle-stop and check-compaction-boundary. check-explain-waves went over the 120 s limit of one suite on this loaded Mac; run directly in a copy without `.git` it is green, 517/517 in 123 s, and master takes 127 s (500/500) there, so that is this machine and not this change. The first run of pre-ci-gates was red in its SIGHUP case only because I had started it under `nohup`; run again without it, 114/114.

## Not checked

- A, B, D, E, F, G: checked, nothing left over. C: checked, except under a varied load; the cases measure no time.
- No mutation was run, here or in the sweep, as the brief says. That CI's sweep fails for goal-tree.py is read from the harness's own control and the code after it.

## Loosening answers
LOOSENING-CHECK 56307464ce03: not a loosening
LOOSENING-CHECK 6f0087c46370: not a loosening
LOOSENING-CHECK 25db9dcba3da: not a loosening
LOOSENING-CHECK fa985d7ded5f: not a loosening
LOOSENING-CHECK 60f457d88103: not a loosening
LOOSENING-CHECK dedac9108258: not a loosening
LOOSENING-CHECK e6fc7bae28d2: not a loosening
LOOSENING-CHECK b5160df08ed9: not a loosening
LOOSENING-CHECK 4b835e8c8f66: not a loosening
LOOSENING-CHECK 48387cfa9c25: not a loosening
LOOSENING-CHECK c6bb1a601ce8: not a loosening
LOOSENING-CHECK b104a1ab0c82: finding: a git log whose text before the first NUL is 1,000 blanks and then something else; master raised ValueError (no way is known for git log to write one)
LOOSENING-CHECK b49c0478aa76: finding: a git log whose text before the first NUL is 1,000 blanks and then something else; master raised ValueError (no way is known for git log to write one)
LOOSENING-CHECK ecb79877c548: finding: a commit time of 1,000 digits with junk behind them; master raised ValueError (no way is known for git log to write one)
LOOSENING-CHECK bd2c380cea17: not a loosening
LOOSENING-CHECK 2892ece2f5f8: not a loosening
LOOSENING-CHECK 58bf24e8d2ed: not a loosening
LOOSENING-CHECK d2957d97a5bb: not a loosening
LOOSENING-CHECK 696cc284fb9f: not a loosening
LOOSENING-CHECK bdbbd307152c: not a loosening
LOOSENING-CHECK ca8929c45215: not a loosening
LOOSENING-CHECK 8aa7ecd2aa6e: not a loosening
LOOSENING-CHECK 04b68a6a5a40: not a loosening
LOOSENING-CHECK b590b1f19b3c: finding: the suite stays green when git is sent SIGTERM 3 s late, the delay written as a loop of short sleeps; master's suite went red
LOOSENING-CHECK 9bcdfdfa5ece: not a loosening
LOOSENING-CHECK a05b02d287ab: not a loosening
LOOSENING-CHECK 08bd5f77caf6: not a loosening
LOOSENING-CHECK db6dc3f46847: not a loosening
LOOSENING-CHECK 836ff821e123: not a loosening
LOOSENING-CHECK a4dc943f21e4: not a loosening
LOOSENING-CHECK d77d2700d02f: not a loosening
LOOSENING-CHECK 9a24c02060ce: not a loosening
LOOSENING-CHECK 829d86f549ad: not a loosening
LOOSENING-CHECK ed1982273668: not a loosening
LOOSENING-CHECK 4e6b35af483d: not a loosening
LOOSENING-CHECK 7e3a9467075b: not a loosening
LOOSENING-CHECK 592b5f8f4e9b: not a loosening
LOOSENING-CHECK 752cba2ec727: not a loosening
LOOSENING-CHECK 264ad2091439: not a loosening
LOOSENING-CHECK 045578f2d698: not a loosening
LOOSENING-CHECK c9b6bdf3c022: finding: the suite stays green when the group of a timed-out refresh is sent SIGTERM 3 s late, the delay written as a loop of short sleeps; master's suite went red
LOOSENING-CHECK 32e8dc209d8c: finding: the suite stays green when the group of a timed-out refresh is sent SIGTERM 3 s late, the delay written as a loop of short sleeps; master's suite went red
LOOSENING-CHECK 80a9019e0fd5: not a loosening
LOOSENING-CHECK 64276e939804: not a loosening
LOOSENING-CHECK a3039e2faf40: not a loosening
LOOSENING-CHECK 6e53e82a85f8: not a loosening
LOOSENING-CHECK e320e2042d78: not a loosening
LOOSENING-CHECK d8077ccf17ac: not a loosening
LOOSENING-CHECK 6dd6c94a3f5f: not a loosening
LOOSENING-CHECK cdac8ed8d78d: finding: the suite stays green when a dead child is reported 6 s late, the delay written as a loop of short sleeps; master's suite went red
LOOSENING-CHECK ba584aef4625: not a loosening
LOOSENING-CHECK 5bf7abcfca68: finding: the suite stays green when a dead child is reported 6 s late, the delay written as a loop of short sleeps; master's suite went red
LOOSENING-CHECK c03548a71ca2: not a loosening
LOOSENING-CHECK 05c3bc6be190: not a loosening
LOOSENING-CHECK baa5e825cb2b: not a loosening
LOOSENING-CHECK c98bbf84f4d2: not a loosening
LOOSENING-CHECK a78785b06da8: not a loosening
LOOSENING-CHECK 474da6d3b16e: not a loosening
LOOSENING-CHECK ead1c18b7f1a: not a loosening
LOOSENING-CHECK 6a72e5a01604: not a loosening
LOOSENING-CHECK f4a824d5c9ae: not a loosening
LOOSENING-CHECK 47f485dda1f2: not a loosening
LOOSENING-CHECK 9cca5742e1eb: not a loosening
LOOSENING-CHECK 54dd0d04b005: not a loosening
LOOSENING-CHECK 826a05c3867b: not a loosening
LOOSENING-CHECK f8d7ff215ac6: not a loosening
LOOSENING-CHECK 1ab0540a97e0: not a loosening
LOOSENING-CHECK a3e933bccd0b: finding: the suite stays green when git is sent SIGTERM 3 s late, the delay written as a loop of short sleeps; master's suite went red
LOOSENING-CHECK ac9dad80ef34: not a loosening
LOOSENING-CHECK 47bfd8bfaa92: not a loosening
LOOSENING-CHECK db4beb8c39ba: not a loosening
LOOSENING-CHECK e01a1154f948: not a loosening
LOOSENING-CHECK df9ca71512cc: not a loosening
LOOSENING-CHECK 59983d7296a9: not a loosening

VERDICT: NOT CONVERGED
