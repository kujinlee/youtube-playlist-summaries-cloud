Reviewed head: 6c31ecadab6a8f5c87914e174fcaa6a0d4d65816

# Backlog #1023 and #1027, round 1, Claude half

Subject: `git diff e185bb004 HEAD -- scripts/`. The suite ran: `--self-test` in this worktree gave `310/310 self-test
cases passed`, rc 0. Mutants and killed runs used a scratch copy outside the repository. Every leftover below was
attributed to my run by its working directory inside my own temporary folder.

## Findings

### CL-1 — MAJOR — a killed suite still leaves servers alive; most server starts have no lifeline

- **Where:** `scripts/check-explain-waves.py`, `served()` as called by the `fetch_*` cases in `_self_test_body`, and
  `real_server` in `_tray_accept_cases`. `STANDIN_LIFELINE` is set in only three places: `failed_stop`,
  `standin_claim` and `suite_killed`. The claimer daemon gets its lifeline by argument.
- **Input:** start `--self-test`, wait until a server runs, send the suite SIGKILL or SIGTERM.
- **What happens:** the server lives on with parent pid 1.

| Run | Signal | Left alive |
|---|---|---|
| head, server of a `fetch_*` case | SIGKILL | `.../explain-wave1-…/ctx-…/t/scripts/explainer-serve.py --serve`, ppid 1, still there 70 s later |
| head, server of a `fetch_*` case | SIGTERM | a server in `.../explain-wave1-…/ctx-…/t`, ppid 1, 6 s later |
| head, `step 10: the shipped server` run alone | SIGKILL | `scripts/explainer-serve.py`, ppid 1, still there 64 s later |
| base e185bb004, server of a `fetch_*` case | SIGKILL | the same leak |

- **What should happen:** the server exits when the suite dies. The commit title says "no self-test case leaves a
  server alive", and its body says the daemon exits when "the case, or a killed suite, lets go". That holds only for
  the starts that carry a lifeline. In one traced run, 9 of the 10 servers a process sampler saw were `fetch_*` ones,
  without it.
- **The new case does not show the gap:** `backlog #1023: a stand-in server whose suite was killed …` passes the
  lifeline itself, so it proves the mechanism, not that the suite's servers have it.
- **Seen in practice:** an orphan of this shape (pid 49991, not mine, left alone) has run on this machine since
  2026-12-10. Its tree still exists, which fits a killed run. I did not establish its cause.
- **Predates this diff:** yes. The diff narrows the leak and claims to close it.
- **Fix to consider (not run):** one suite-wide lifeline handed to every stand-in start. The shipped server cannot take
  one without a production change, so state that bound. Otherwise narrow the claim.

### CL-2 — MINOR — "the directory is never made" is no longer checked

- **Where:** both `--world inside this repository` cases (behaviour 5 and behaviour 10), now on `UNMAKEABLE`.
- **Input:** in `world_refusal`, before the refusal, add
  `with contextlib.suppress(OSError): wd.mkdir(parents=True, exist_ok=True)`.
- **What happens:** all three `--world` refusal cases stay green (`3/3`, rc 0). With a makeable path this mutant would
  create a directory in the tree. The old cases read `inside.exists()` and wanted False, so by reading they would go red.
- **What should happen:** the name of behaviour 5 still says "and the directory is never made", and behaviour 10 says
  "nothing is made". Either drop those words for the in-repository path, or say in the comment that a mkdir whose error
  is swallowed is not seen.
- **Bound:** a plain `mkdir` before the refusal does turn both cases red. Only a swallowed error escapes.
- **Predates this diff:** no.

### CL-3 — MINOR — `Lifeline.end`'s docstring says more than EOF proves

- **Where:** `Lifeline.end`: "True when every process that held it is gone (EOF)".
- **What happens:** EOF proves that every holder closed the socket, not that it exited. The diff's own `lifelines` case
  shows it: the holder of `left` is the suite process, which is alive, and `end()` returns True.
- **What should happen:** "when nothing holds it any more". `interrupted` already treats it that way, since it calls
  `_gone_soon(pid)` as well.
- **Predates this diff:** no.

## Held

1. **A normal end leaves nothing.** Full runs of head and base left no process and no file in their temporary folders.
   Failing cases left nothing either: the five new mutations, the "raising start skips the teardown" mutation, and my
   mutants "`end_claimed` does nothing" and "the stand-in ignores its lifeline".
2. **Start timeouts.** I cut the 60 s start timeout in `real_claim` to 12 values from 0.2 s to 2.0 s. Ten timed out.
   None left a process.
3. **The lifeline works where it is used.** SIGKILL during `step 6: a start interrupted AFTER its claim`: the daemon was
   gone 4 s later. The start process itself lived on until its own `sleep(60)` ended; it was gone at 64 s.
4. **It does not end a daemon early.** The "dies" case reads the daemon alive and its port answering before the cut.
   With `end_claimed` disabled, the "claims" case reads the daemon alive, so the lifeline does not do the teardown's job.
5. **An inherited socket does not spread.** By reading: Python sockets are not inheritable by default, and only the
   daemon's own `Popen` passes the descriptor. The stand-in's one child, `RUNS_RUNNER`, uses the default `close_fds`.
6. **Production is unchanged.** An AST comparison of top-level definitions found changes only in the module docstring,
   `STANDIN_SERVER`, `UNMAKEABLE`, `Lifeline`, `_gone_soon`, `_stop_if_up` and the three case functions. `served`,
   `start_owned` and `end_claimed` are identical.
7. **No litter in the tree.** The two manifest mutations that drop the `--world` refusal, and a plain mkdir before it,
   each went red and left `git status` clean.
8. **The five new mutations.** Over the 13 changed or related cases, the control was 13/13. Each mutation turned exactly
   one case red, the one it names.
9. **Running time.** Side by side under the same load: head 138 s, base 135 s. Both scratch runs had the same four red
   cases, caused by the scratch copy (missing files, no git, a long path).

## Not checked

- The new mutations against all 310 cases; I ran them against the 13 changed or related ones.
- The old `--world` cases under the CL-2 mutant; that half is by reading.
- A kill at every moment. I killed at the first, second and ninth server, and inside two single cases.
- Linux, where CI runs. The reset on a closed listener was observed on macOS only.
- What caused the orphans already on this machine.
- `sweep-growth.jsonl`'s 150 s against a real sweep.

VERDICT: NOT CONVERGED
