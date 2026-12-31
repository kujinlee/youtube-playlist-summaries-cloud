<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX1-1 — MAJOR — [clone page checks](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t13/scripts/check-explain-waves.py:6122) — Claim A.** The clone targets do not establish that the repository’s page still contains its goal tree. In a scratch commit, I changed `render_page` to omit the tree only when the work-lines archive exists. The new-project check and both clone targets passed:

```text
$ python3 scripts/check-explain-waves.py --wave 4 --run --only w4-page-nodes-threads,w4-clone-runner,w4-clone-command --require w4-page-nodes-threads,w4-clone-runner,w4-clone-command
MET: w4-page-nodes-threads — 4 nodes, and the thread under goal-welcome-screen
MET: w4-clone-runner — the command the plain one names built the page, with the archive link and the refresh line …
MET: w4-clone-command — 3 commands, the tree printed, the page built, one command file …
3 met, 0 not met, 0 not run
```

The clone checks look for the archive and refresh strings, page age, and printed command output, but do not inspect the rendered tree. This trial demonstrates that the three named checks miss the defect; it does not establish that every other repository check misses it. **Fix:** check the clone page’s actual goal nodes and threads against the clone’s inputs or a suitable baseline.

**CX1-2 — MAJOR — [fetch_w4_clone_runner](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t13/scripts/check-explain-waves.py:6136) — Claim A.** The age observation starts before the plain command, so a page written by that command can be credited to the named runner. In a scratch commit I made the refusing command build the page first and made the named runner exit 0 without rebuilding an existing page:

```text
$ python3 scripts/check-explain-waves.py --wave 4 --run --only w4-clone-runner --require w4-clone-runner
MET: w4-clone-runner — the command the plain one names built the page, with the archive link and the refresh line …
1 met, 0 not met, 0 not run
```

**Fix:** record the page immediately before the named command and require that command to change it. Apply the same attribution to the follower’s refusal and named command.

**CX1-3 — MAJOR — [wave4_clone](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t13/scripts/check-explain-waves.py:6066) — Claim B.** The scratch environment is not a network or filesystem sandbox. I committed a scratch-only probe in `goal-tree.py` that connected to a listener I started on an ephemeral loopback port, then ran the real clone target:

```text
$ python3 scripts/check-explain-waves.py --wave 4 --run --only w4-clone-runner --require w4-clone-runner
scratch listener connected: True
target exit: 0
MET: w4-clone-runner — the command the plain one names built the page …
1 met, 0 not met, 0 not run
```

The isolation helper itself states `ALWAYS: network access — nothing here captures sockets`. A stand-in `gh` and a scratch `HOME` do not prevent direct socket access or access under the same OS user. **Fix:** enforce the claimed boundary with an OS-level sandbox that denies network and access outside the scratch area, or narrow the isolation claim and do not treat this run as evidence of that boundary.

**CX1-4 — MAJOR — [w4_suites_rule](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t13/scripts/check-explain-waves.py:6037) — Claim C.** `_passed` accepts a tally-shaped suffix in unrelated text. An early-ending suite can therefore be counted as complete:

```text
$ python3 - <<'PY'
import runpy
m = runpy.run_path('scripts/check-explain-waves.py', run_name='review')
obs = {r: (0, f'{n}/{n} passed') for r, n in m['WAVE4_BASE_COUNTS'].items()}
obs['scripts/goal-tree.py'] = (0, 'suite stopped before running any case\nunrelated progress: 1138/1138 passed')
print(m['w4_suites_rule'](obs))
PY
(True, '6 suites, 2194 cases, none fewer than at 024d25dbc')
```

**Fix:** require each suite’s exact, unambiguous final tally format, preferably with a dedicated machine-readable result, and reject incomplete or skipped runs.

**CX1-5 — MAJOR — [verify-2 timeout](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t13/.github/workflows/ci.yml:845) — Claim F.** The step’s 23-minute cap follows its formula, but the enclosing job has insufficient demonstrated capacity for the added work:

```text
$ python3 -c 'print(1.25*883+240, [round(x+883/60,2) for x in (14,21)])'
1343.75 [28.72, 35.72]
```

Using the supplied pre-wave-4 job times and the comment’s 883-second estimate gives approximately **28.7–35.7 minutes** against a 30-minute job cap. These are estimates from different environments, not an observed CI timeout, but I expect the slower runs to be cancelled. **Fix:** move the wave-4 step to a separately capped job or raise the job cap with measured headroom, then measure a CI run.

**CX1-6 — MINOR — [_page_age_faults](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t13/scripts/check-explain-waves.py:5615) — Claim A.** A page timestamp equal to the start is accepted even though the requirement says *newer*:

```text
$ python3 - <<'PY'
import runpy
m = runpy.run_path('scripts/check-explain-waves.py', run_name='review')
print(m['_page_age_faults']('page', {'before': None, 'at': 100, 'after': (b'page', 100)}))
PY
[]
```

**Fix:** reject equality as well as earlier timestamps.

## Held

- **A:** The scratch trials above refute the page and command-attribution claims. The clone output did name the tested commit.
- **B:** The clone target ran from a path containing a space. Its network isolation claim is refuted by CX1-3.
- **C:** The six constants match the case counts declared at `024d25dbc`: 1138, 574, 172, 7, 106 and 197. The count parser is refuted by CX1-4.
- **D:** The rule identifies new mutations by name and documents the replacement-plus-unrelated-addition bound in its docstring. In a shallow scratch checkout, the required target printed `NOT RUN` and exited 2.
- **E:** The current required list is compared with all wave-4 targets, and the CI command is pinned to the script’s list. The existing ratchet rejects an unrequired target that becomes MET.
- **F:** The step calculation is correct: `1.25 × 883 + 240 = 1343.75` seconds, rounded up to 23 minutes. The enclosing-job risk is CX1-5.
- **G:** The merge’s remerge diff resolves the self-test function name and count. An AST comparison found one removed literal case name: the intentionally retired not-yet-required-list case; it found no extra duplicate literal names. The suite reports a denominator of 513.
- **H:** **Not a loosening** in the Task 13 diff: the existing page-age and follower checks were factored into helpers, and the wave-4 required list grew. The flagged paths are answered individually below.

## Not checked

- **A:** I did not break every individual archive, refresh, stale-page and commit scenario through the real targets.
- **B:** I did not independently run the real clone target from a detached HEAD or linked worktree. The implementation’s small-repository cases cover a detached shallow clone; they do not establish OS-level isolation.
- **C:** I did not run all six suites through `w4-suites-here`.
- **D:** I did not run the mutation sweep or verify that each new mutation is killed by its named case.
- **E:** I did not start CI or introduce a future target to exercise the ratchet end to end.
- **F:** No CI timing was observed. The estimate in CX1-5 needs confirmation on a runner.
- **G:** The clean scratch self-test reported `505/513`, not a pass. One space-path failure was reproduced on both `298c5f2a4` and HEAD: both split paths on whitespace in the same pre-existing world case. I did not independently diagnose the other seven failures. I inspected backlog #1125’s four results in code, but did not run each associated mutation.
- **H:** The individual answers below concern the flagged paths; they are not a fresh review of all Tasks 3–12.

The scratch folder was deleted. An untracked review file appeared in the shared worktree during this review; I did not create or modify it.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK 891bfebe92bb: not a loosening
LOOSENING-CHECK ae301f0f8ae3: not a loosening
LOOSENING-CHECK 8a4c408f8dab: not a loosening
LOOSENING-CHECK b0d470a586a9: not a loosening
LOOSENING-CHECK bd7167c6099c: not a loosening
LOOSENING-CHECK 32f293323ffb: not a loosening
LOOSENING-CHECK 0555abcd03f0: not a loosening
LOOSENING-CHECK 8e8341dc64b2: not a loosening
LOOSENING-CHECK cf73899a6e33: not a loosening
LOOSENING-CHECK b0c03c175500: not a loosening
LOOSENING-CHECK d747dc7c1b47: not a loosening
LOOSENING-CHECK ddb5bdef08c1: not a loosening
LOOSENING-CHECK 42beb9bcb97c: not a loosening
LOOSENING-CHECK f97d37d4ed9c: not a loosening
LOOSENING-CHECK a75c4d23ed82: not a loosening
LOOSENING-CHECK fbf83759ad7e: not a loosening
LOOSENING-CHECK 34618ab169c1: not a loosening
LOOSENING-CHECK 8be5b0ef258a: not a loosening
LOOSENING-CHECK f06a69b6dd0c: not a loosening
LOOSENING-CHECK 184c4765f15f: not a loosening
LOOSENING-CHECK d64149c7f733: not a loosening
LOOSENING-CHECK aca89ba668aa: not a loosening
LOOSENING-CHECK fd9ace6d06ac: not a loosening
LOOSENING-CHECK c31cebe3d0a6: not a loosening
LOOSENING-CHECK ec7a3ce54b17: not a loosening
LOOSENING-CHECK 95854d3e9c5e: not a loosening
LOOSENING-CHECK 038f1d0549a3: not a loosening
LOOSENING-CHECK efd402e621ef: not a loosening
LOOSENING-CHECK 3f8bc8969376: not a loosening
LOOSENING-CHECK 12c47a19a0d1: not a loosening
LOOSENING-CHECK 9e0e8b2207ac: not a loosening
LOOSENING-CHECK 08521a3c1a94: not a loosening
LOOSENING-CHECK bbeb6943b6a3: not a loosening
LOOSENING-CHECK 51b4297a145c: not a loosening
LOOSENING-CHECK 7b1954458791: not a loosening
LOOSENING-CHECK 7ab1abd3f468: not a loosening
LOOSENING-CHECK d5cbdfaadbe6: not a loosening
LOOSENING-CHECK 669177e3d501: not a loosening
LOOSENING-CHECK 708e41ab0dc2: not a loosening
LOOSENING-CHECK 0312ef9241e1: not a loosening
LOOSENING-CHECK 5797d67e1062: not a loosening
LOOSENING-CHECK b8e6da8a39a2: not a loosening
LOOSENING-CHECK d9400964149e: not a loosening
LOOSENING-CHECK 0effd2b36bdf: not a loosening
LOOSENING-CHECK 390f06b65a80: not a loosening
LOOSENING-CHECK 1950b49f2e44: not a loosening
LOOSENING-CHECK 0245acf53598: not a loosening
LOOSENING-CHECK b1955b070ac7: not a loosening
LOOSENING-CHECK 7d0aa9d71823: not a loosening
LOOSENING-CHECK 8725555b392c: not a loosening
LOOSENING-CHECK 899c06a9709a: not a loosening
LOOSENING-CHECK d913f7aca02e: not a loosening
LOOSENING-CHECK 48881d62a577: not a loosening
LOOSENING-CHECK 5ff26a8e5e1c: not a loosening
LOOSENING-CHECK a7641441291c: not a loosening
LOOSENING-CHECK 16ecf4461e7a: not a loosening
VERDICT: NOT CONVERGED
