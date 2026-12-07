Reviewed head: 6ec1d0ec9816050e457eb8284ad68da20a4e7bda

# backlog #861 fix, round 1, Claude half (adversarial)

Branch `fix-861-serve-flake` at 6ec1d0ec against origin/master 17267682 (`git diff 17267682...HEAD`: 6 files, +71/-29).

## Gates run

| Check | Result |
|---|---|
| `python3 scripts/explainer-serve.py --self-test` | `self-test: 473/473 passed`, 39.8 s wall |
| `python3 scripts/check-fixture-variation.py` | `fixture variation OK — 2956 parameter(s) ... 113 exempt with a written reason` |
| Manifest mutation (`if exited := False:`) on a copy | killed: `[FAIL] #861 after the fork: a child that already EXITED ...`, 472/473, 83.5 s wall |
| Counter-mutation: `child_exited` always `return True` | killed: `#631 r1 X3 ... racer ...` and `#631 the parent's OWN token decides ...`, 471/473 |
| Counter-mutation: `except ChildProcessError: return False` | **survives**, 473/473 (R1-3) |

## Answers to the brief's questions

1. **`child_exited` / `waitpid`.** The server is daemonised with ONE fork and `os.setsid()` (`start`, scripts/explainer-serve.py:3292-3296); the child IS the server, and `child_exited` has one caller, `after_fork`, which receives `os.fork()`'s return value, so the pid is always this process's own child. Nothing in `start`/`after_fork` installs a SIGCHLD handler or calls `waitpid(-1)` (grep: no `SIGCHLD` in the file); `subprocess`'s `_cleanup` reaps only pids of its own `Popen` objects. An inherited `SIGCHLD = SIG_IGN` was probed on this Mac: `waitpid(pid, WNOHANG)` on a live child returned `(0, 0)`, on the auto-reaped dead child `ECHILD`, so `child_exited` answers correctly there too. After a reap (`exited` True), `reap_child` is skipped and `forget_own` (1810-1832) only compares the pidfile's number with `pid`; no path signals or probes the pid again. `--status`/`--stop` are untouched: they act on the detached server via the record and a signed `/__stop`, and only a FAILED start's child is reaped. No defect found.
2. **10 s ceilings vs callers.** Every subprocess caller of the CLI passes `timeout=60` (self-test `_cli` x2, the Z1 `run`, `_no_runner_get_root`'s `run`, `check-explain-wave1.py:745/756/765`); no hook starts the server. The mutation harness's suite limit is `max(120, 20 x control)` (`check-plan-code.py:116,132,1443`). Nothing now times out. The skill's instruction (`explainer-delivery.md:282`) is unaffected except that a genuinely racing start now takes up to 10 s to say FAIL.
3. **Ambient passes / weaker assertions.** Each converted wait polls the post-action condition (`not pid_alive(pid)` after `--stop`, `not port_busy` after `--stop`), exactly as the `range(40)` loops did, and the final assertion re-reads it after the wait, so a 15 s ceiling cannot turn a red into a green. `_equal_or_say` returns True or raises, and the runner's `except` arm prints `[FAIL] <name>: got ...` (8912-8915); the message (~160 chars) fits the 200-char cut. No assertion got weaker.
4. **New case and mutation.** The `expect` is the full case name, character for character. The mutant is killed for the right reason: the case's elapsed-time element goes False (the wait runs to the 30 s ceiling). An early exit that is present but wrong (live child read as exited) is killed by the two `#631 r1 X3` cases (counter-mutation above), not by the new case, which uses only dead children. The `ECHILD` branch is unwitnessed (R1-3).
5. **The builder's two claims.** The 0.2 s "sleep then assert still alive" cases (e.g. `_stop_spares` 8002, `_foreign_named` 8175, `_replay_to_a_later_server` 8374) can only fail OPEN (a late signal not yet delivered), never flake red, so "safe from flaking" holds. The `listener_verdict` claim does not hold (R1-1).

## Findings

### R1-1 — MED — scripts/explainer-serve.py:1707, 1945-1950 (used by `start` 3284 and `status` 3461)
**The Z1 case's rc2 and rc3 still pass through a single 1.5 s `/__whoami` probe, the same order of bound the fix raised elsewhere, so the fix may not close the flake it was filed for.** `listener_verdict` makes ONE `listener_identity` call with its default `timeout=1.5`; any miss (the server thread not scheduled in time) classifies as "foreign", so `run(other)` returns 3 and `run(other, "--status")` returns 3. The fix's own premise is that a loaded runner stalls this path by ~2 s (it raised three 2 s bounds to 10 s), and the original CI failure never recorded WHICH tuple element flipped, so the 1.5 s probe is as likely a culprit as the waits that were changed.
Scenario: a server descheduled for 1.8 s while the second `start` asks who it is -> rc 3 "NOT this server", so the Z1 tuple would be `(0, 3, False, 3, 0, True, False)`.
Evidence (ephemeral port, scratch root; SIGSTOP stands in for a starved runner):
```
python3 scripts/explainer-serve.py                       -> serving ... (pid 72088)
kill -STOP 72088; (sleep 1.8; kill -CONT 72088) &
python3 scripts/explainer-serve.py                       -> NOT STARTED — NOT this server: port 52622 ... held by pid 72088 ... rc=3   (1.93 s)
python3 scripts/explainer-serve.py                       -> already serving ... (pid 72088)  rc=0
```
Fix direction: retry the identity probe until a short ceiling (a non-answer from a listener that holds the port is the slow path anyway), or raise its timeout; then mark this element in the case's diagnosis. At minimum the backlog row should not be ✅ on the claim that every bound on the path was handled. The new `_equal_or_say` means a recurrence will name the element, which is why this is MED, not HIGH.

### R1-2 — LOW — scripts/explainer-serve.py:8366-8370 (`_replay_to_a_later_server`)
**A sixth fixed-count stop wait of the same class was left unconverted.** `for _ in range(60): if not port_busy(HOST, port): break; time.sleep(0.05)` is a 3 s bound on a stop completing, and `a_gone` is asserted True right after. On a runner that stalls the stop past 3 s (the fix's premise), the case reds with `a_gone False`. Evidence: `grep -n "for _ in range(" scripts/explainer-serve.py` -> 3374 (`reap_child`, escalates to SIGKILL, fine), 3510 (polls after a successful start, each try `timeout=10`), **8366**. Fix: `_wait_until(lambda: not port_busy(HOST, port))`. (`stop_by_record`'s 2.0 s bound at 1701 is cleanup-only and asserts nothing; not a finding.)

### R1-3 — LOW — scripts/explainer-serve.py:3331-3332 (`child_exited`'s `except ChildProcessError: return True`)
**The ECHILD branch has no witness.** Replacing `return True` with `return False` passes 473/473 (counter-mutation run on a copy). Its behaviour matters only under an inherited `SIGCHLD = SIG_IGN` (auto-reap), where it is what lets a dead child end the wait at once instead of after the 10 s ceiling. Fix: a case that runs `after_fork` on a dead child with `SIGCHLD` set to `SIG_IGN` in a forked helper (or a monkeypatched `os.waitpid` raising `ChildProcessError`) and asserts the under-5 s exit, plus a manifest entry.

### R1-4 — LOW — scripts/explainer-serve.py:8251 (the new case's `AFTER_FORK_WAIT = 30.0`) and scripts/sweep-growth.jsonl (new row)
**The new mutant costs about twice a normal suite run by construction, which the sweep-growth row does not show.** Under the mutation, each of the case's two calls waits the full 30 s ceiling, so the mutant's suite took 83.5 s against 39.8 s unmutated (both measured here, `/usr/bin/time -p`). A ceiling of ~10 s still separates "under 5 s" from "waited the ceiling" and would cut the mutant to ~20 s extra. Not a correctness defect; the row's "unchanged price" wording should at least say the mutant itself runs ~60 s longer.

VERDICT: NOT CONVERGED
