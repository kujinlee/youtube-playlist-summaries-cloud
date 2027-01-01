Reviewed head: 4f9a582f2ab0a019909820a310924fa865e67dbe
## Findings

How each plant was run: a scratch copy of `scripts/` at this head, and one at 298c5f2a4; one edit to production code (or, where said, to the value the case sets); then `--self-test` cut to the cases named. "Green" means the case passed with the defect in place.

### CL1-1 (MAJOR): the converted cases no longer check how long a bound is, though their names state it

Place: `scripts/explainer-serve.py` self-test (`_bounded` for backlog #627, `_drip` for X8, the R3-F3 kill case, the X3 group case, `_hung_shard_stops`) and the R3-F3 kill case in `scripts/regen-pages.py`.
Claim refuted: A, "no converted case lost what it checks". The backlog #906 row says these cases "now check state".

| Case (name) | Plant | This head | 298c5f2a4 |
|---|---|---|---|
| #627 "a slow fetch never holds the page load past its bound" | `t.join(wait)` -> `t.join(wait * 25)`, a page load held 5 s, not 0.2 s | green, rc 0 | red |
| #631 r1 X8 "NO answer within the deadline" | deadline of `_http_exchange` `+ timeout * 8` | green, rc 0 | red |
| R3-F3 "drained for a BOUNDED time" | the short SIGTERM grace x10; separately the drain x10 (0.5 -> 5 s) | green, green | red, red |
| the same case in `regen-pages.py` | the drain the case sets, 0.5 -> 5 s | green, 175/175 | red, 173/174 |
| #822 r1 R1-CL-M1 "stops within seconds of its suite's death" | the shard's watchdog 9 s late | green | red |
| r1 X3 "the runner's whole process group is gone" | first signal sent to the runner alone (`p.terminate()`, not the group) | green, 18.5 s | red |

What is true instead: a bound that is removed is still seen (unbounded join, unbounded drain, a deadline renewed at each byte, and a watchdog never started are all red). A bound that grows 8 to 25 times is not. In the X3 row the child outlives the runner until the 15 s grace runs out and the fallback kill ends the group, so the case is satisfied late.
Production is right today; what is lost is the check. It was given up to remove the clock, but it can be kept without one.
Smallest fix: assert the bound that was ASKED FOR, as the F7 case and `after_fork`'s counted turns already do: record the timeout handed to `join`, `settimeout`, `wait` and `communicate`, and compare it with the constant. For X3, record the first signal's target (the group).

### CL1-2 (MINOR): the growth row is 28 s short if the branch below lands first

Place: the last row of `scripts/sweep-growth.jsonl` (162 s).
`check-sweep-growth.py --base 298c5f2a4`: `growth 189.7 s ... allowance 162 s ... REFUSED`, rc 1. Against `origin/master` (02e051ed6): growth 1,664.7 s, allowance 1,665 s, `OK`, rc 0.
So the row holds only when it lands together with the wave 4 commits below it, on their slack, with 0.3 s to spare. If those land as their own pull request first, CI's "sweep growth ratchet" step refuses this one.
Smallest fix: 190 in place of 162.

### CL1-3 (MINOR): a build of all pages that logged a snapshot can still not say so

Place: `report()` in `scripts/regen-pages.py`, against the "Fails if" of backlog #1136 (2).
`goal-tree.py` exits 1, with the snapshot logged and the page written, when its agenda log is malformed (`rc = 1`, then `goal tree: snapshot logged`). `report()` repeats the line only for rc 0; for rc 1 it prints the last 200 characters. Calling `report()` with such an output, long paths and a "not linked" line gave one line, `goal-tree NOT rebuilt (exit 1) — its page is STALE: ith-a-name/...`, without the snapshot line. I built the output by hand from the code's own print statements; I did not produce it with a real build.
Smallest fix: keep the `goal tree: ` line for a failed page too, or narrow the row's sentence.

### CL1-4 (MINOR): one converted case is still red on a slow machine

Case: `#748 a captured signed stop stops ITS server ...` (`_replay_to_a_later_server`).
With a wait between `serve_forever` returning and `finish_stopped`: 1 s passes, 2 s and 3 s are red (`ConnectionRefusedError`). The same three results at 298c5f2a4, so it is not new, but the row says these cases no longer race.
Likely cause, inferred and not shown: the case waits on `not port_busy(...)`, and each poll leaves a connection in the queue of a socket nobody accepts on; when the queue is full the port reads as free while server A still holds it.
Smallest fix: wait until A's record is gone and its pid has ended, not on the port.

### CL1-5 (MINOR): `docs` without write permission is still answered with a command that cannot work

Place: `_no_copy` in `scripts/gen-features-page.py`. In a scratch project with `chmod 500 docs`, the refusal prints `cp -n ... docs/features.md`; obeyed, it says `Permission denied`. With `chmod 000 docs` it says that `docs/features.md` "is missing", which it cannot know. Older than this change, and the backlog #1136 row does not promise it.
Smallest fix: one more condition, `os.access(wanted.parent, os.W_OK | os.X_OK)`.

## Held

- **A.** The two the builder had not seen red are red. #863 r1 F1: tracking by the record, 5.2 s; ending whatever listens on the port, 5.4 s. #631 r2 Y3: write failure ignored, 5.8 s; ignored and not reaped, 5.8 s; child slow to exit and not reaped, 25.2 s.
  Also red: `os.kill` planted in `stop()` (the four `_stop_sends` cases, UNRELATED, X2, X1/X4, X9, X6, OLDER, Y1) and in `start()`'s "not ours" branch (X2 mention, Y1, F1); the pidfile of a live foreign pid removed (X7); a dead child not seen, and ECHILD read as alive (#861, R1-3); a shutdown on a refused stop (#748 replay and Handler); a lost ack that cancels the shutdown (XM1); #627 F7; SIGTERM and SIGKILL swapped or dropped (R3-F3, X3).
  A process told to stop but slow to end: a refused stop that starts its shutdown 0.15 s late passes the replay case (red there at 298c5f2a4), but the Handler case is red, so the suite still sees it.
- **B.** Green with waits put in one at a time: 3 s in the fake git's start and in its trap (both files); 3 s in the runner's start and trap; 3 s in the shard child's start, and before and after its marker; 3 s in the start and each answer of the echo processes; 3 s in the stand-in listeners' start; 3 s before a server binds and before it writes its record; 1.5 s in the answer to a signed stop; 3 s in the recorded shutdown. The one red is CL1-4.
- **C.** Compared as syntax trees, the only changed functions outside the suites are `after_fork`, `_no_copy` and `report`. `after_fork` gains `sleep=time.sleep` and calls `sleep(0.1)`. The real start, stop, status and refresh ran inside the cases above.
- **D.** The guard's reading of the file equals its exemption list today. A second sleep under the exempted name `nap`, and a new function named `watch` that sleeps, both change the count, so the equality is red; an exemption no longer needed is red for the same reason.
  Missed beyond the three the row states. Commonest: `threading.Event().wait(0.2)`; `time.time()` or `time.perf_counter()` in place of `time.monotonic()`; `from time import sleep`; `mock.patch("os.kill", ...)`; `globals().update({"os": fake})`. Also: `for _ in range(1): time.sleep(1)`, `import time as t`, `time.monotonic() < t0 + 2`, `not (... >= 2)`, `vars()["os"] = `, `os.kill, x = ...`, `_module_with(time, monotonic=...)`. A search of the suite for the commonest of them found none in use that races.
- **E.** (1) `docs` a file, or a broken link: `gen-features-page.py` and `goal-tree.py --out` both name the folder, print no command, rc 2. `docs` a link to a folder: the command is printed and, obeyed, works. `docs/explainers` a file: the features page is built, rc 0. (2) The line is repeated for "logged" and "unchanged" from this run's own output, never from the log, so not for an old snapshot; `--hook` and `--all` use the same `report()`. The words of `goal-tree.md` are true, in a new project too. `w4-command-text` and `w4-command-followed`: MET, "2 met, 0 not met, 0 not run".
- **F.** By hand, not by the sweep: all 28 mutations of `explainer-serve.json` that name a case this change touches (found by the words of the case names), among them its 2 new and the 3 re-bound, plus the new one of `regen-pages.json` and of `gen-features-page.json`: each red through the case it names. `check-plan-code.py --anchors .`: every anchor resolves once and every count equals its pin (331, 145, 97). Case counts, each suite run whole in the worktree: 577/577 (43 s), 136/136 and 176/176. The growth row: CL1-2.
- **G.** Not a loosening of any gate: no hook, CI step, threshold or pin is relaxed, and one check is added (the clock guard). Within the self-test, CL1-1 is a loosening: six places accept a defect that 298c5f2a4 refused.

## Not checked

- Any suite on Linux.
- #631 r2 Y4 (two concurrent starts): my one plant, a loser that writes its record before its bind, passes on both heads, so I did not see this case red by a plant of my own.
- `regen-pages.py --hook` and `--all` with real builds from an origin; read in the code only.
- The cause given in CL1-4.

VERDICT: NOT CONVERGED
