Reviewed head: 905bab20d804cc70b2f3e373baf2a1548cf6d5e4

# Build tool lows (backlog #938, #893, #927, #928): round 1, Claude half

Range: `ab5a8ba71..905bab20d`. Machine: macOS, Python 3.14.4, with a temporary HOME. Extra runs on 3.12 and 3.10 are named where they were made.
Suites, each rc 0: push-command 354/354, strace-measure 44/44, check-usage-pace 449/449, mkt_isolate 106/106, explainer-serve 573/573.
Also run, rc 0: check-explain-waves 307/307, and explainer-serve on Python 3.12, which has no `os.waitid`, 573/573.

## Findings

### CL-1 MAJOR: the reworked `request_stop` deadline case stays green when `request_stop` waits three times its deadline

- File and symbol: `scripts/explainer-serve.py`, `_ask_silent` and the case "#748 request_stop keeps the deadline it is given: a silent listener is 'no answer' within it, at two deadlines".
- FIX-INDUCED: no (round 1).
- Input: in a scratch copy, `request_stop` repeats its `_http_exchange(...)` call up to two more times while the answer is None. A silent listener then costs three full deadlines.
- What happens: the case passes. The whole suite shows no red beyond the scratch copy's own control reds. The case from `ab5a8ba71` goes red on the same change.
- What should happen: the case goes red, because "within it" is the property in its name.
- Cause: `allowed` is judged one wait at a time (`all(0 < a <= timeout)`), so any number of full waits passes. The only bound on the total is the listener's 20 s hold. The old upper clock limit was the only thing that saw the total.
- A second break shows the same loss: `time.sleep(3)` after the exchange is red in the old case, green in the new one, and adds no red in the whole suite.
- Possible fix, not tried: count connections and require exactly one. That needs no upper clock limit, so a pause still costs nothing. It would catch the retry, not the plain sleep.
- Severity: the case can still fail for other breaks (see Held). It is MAJOR because it lost the property it is named for, the old case had it, and nothing else in the suite covers it.

### CL-2 MINOR: "the open that made it is its own event" is not true for every descriptor, so some outside listings leave no foreign path

- File and symbol: `scripts/mkt_isolate.py`, `SITECUSTOMIZE` `_hook` (the comment on descriptors), and the `read_audit` docstring ("a listing of a host directory cannot be recorded and then missed").
- FIX-INDUCED: no (round 1).
- Evidence: each input below ran in a real world on Python 3.14, 3.12 and 3.10. Each printed the host directory's names, and `foreign_paths` returned `[]`.
  1. `p = os.open('..', os.O_RDONLY); f = os.open('..', os.O_RDONLY, dir_fd=p); os.listdir(f)`, with the cwd one level inside the world's root. The second open is recorded against the cwd, not against `p`, so the recorded path is inside the world. `glob.glob('../*', dir_fd=p)` does the same.
  2. `sh -c 'exec 3<HOSTDIR; python3 -c "import os; os.listdir(3)"'`. The shell made the descriptor, so there is no open event. The record holds only the general line that `sh` is a non-Python process.
  3. `os.symlink(HOSTDIR + '/sub', 'l1'); os.listdir('l1/..')`. `abspath` removes `l1/..` as text, so the recorded path is the cwd.
  4. `os.symlink(HOSTDIR, 'l2'); os.listdir('l2'); os.unlink('l2')`. The link is resolved only when the leak check runs, and by then it is gone.
- What should happen: either these are recorded, or the comment and docstring state the limit. The true sentence is that a descriptor's open is recorded when Python made it by a path that was not relative to another descriptor.
- Severity: `open` already had weaknesses 1 and 3 before this change, and all four inputs are contrived. A descriptor inherited from a Python parent is recorded, by the parent's open.
- Related, not a separate finding: `os.listdir(x)`, where `x` is an object with only `__index__`, raises TypeError from the hook. It works without the hook.

### CL-3 MINOR: when the kill is refused for a live group, the timeout is no longer a bound

- File and symbol: `run` in `scripts/strace-measure.py`, `floor` in `scripts/push-command.py`, `held_open` in the self-test of `scripts/check-usage-pace.py`.
- FIX-INDUCED: no (round 1).
- Input: `strace-measure.run([python, '-c', 'time.sleep(5)'], limit=1)` with `os.killpg` replaced by one that raises PermissionError and kills nothing.
- What happens: it returned after 5.1 s, with `timeout: True` and `rc: 0`. PermissionError is now ignored, and the `communicate()` that follows has no limit, so the call waits as long as the group lives. Before this change the same input raised at the limit.
- What should happen: a bounded read after the kill, and a different answer for a group that is still alive.
- `floor` and `held_open` have the same shape by reading (an unbounded `communicate()`; an unbounded `wait()` and `read()`). I did not run this input on those two.
- The three comments say the group "is already dead". PermissionError also means "alive and not mine to signal".
- Severity: I found no real way for these three commands to make such a group. The timeout is still reported as a timeout, so nothing passes that should fail.
- Older and unchanged: a descendant outside the group that holds the pipes also delays the return. With a 1 s limit and a 6 s holder, `run` came back after 6.2 s.

### CL-4 MINOR: the history comment beside the mkt_isolate pin stops at 93

- File and symbol: `scripts/mutations/expected_mutations.py`, the `"scripts/mkt_isolate.py": 97` line.
- FIX-INDUCED: no (round 1).
- What happens: the comment on that line explains every earlier step and opens with "92 -> 93". Nothing explains 93 to 97, or the one re-anchored entry.
- What should happen: a "93 -> 97 (backlog #893: +4, 1 re-bound)" step, like the others.
- Evidence: read in the diff. The number 97 itself is right.

## Held

- **A, zombie group on macOS.** I drove the real `strace-measure.run` and `push-command.floor` with a child killed and left unreaped just before the real `os.killpg`. macOS answered PermissionError both times. `run` returned `timeout: True`, rc -9, in 0.34 s. `floor` returned `floor-not-run`. No traceback.
- **A, second copy.** Each of the three scripts has one product `killpg`, and each is fixed.
- **B, ways to list.** The host directory was reported for listdir, scandir, bytes, PathLike, no argument, relative after chdir, fchdir, `..`, walk, fwalk, glob (recursive, `root_dir`, `dir_fd`), pathlib (iterdir, glob, rglob, walk), a descriptor from a recorded open, a link that still exists, rmtree, a child process, a fork and a thread. Same result on 3.14, 3.12 and 3.10, except that `Path.walk` does not exist on 3.10.
- **B, other readers.** The only code that reads `.opened` is `check-explain-waves.py`. A real `--wave 1 --acceptance` run with the new entries ended "rc 0, every step MET", step 7 (the leak check) included.
- **D, breaks caught by both the new and the old case.** Each ran on a scratch copy holding only the four cases. The unbroken control was 4/4 for both.
  - request_stop: the given timeout ignored; the read unbounded; giving up at once.
  - Overlapping clicks: the deadline taken after the lock; the rebuild given the full bound; no lock.
  - Escaped descendant: the drain unbounded; a read to EOF before the drain; the grace wait unbounded.
  - Child already exited: `child_exited` never asked, or its answer ignored; rc 0 for a dead child.
- **D, breaks only the new cases catch.** An unbounded lock wait, and an unbounded `wait` in `_reap_killed`. The old cases passed both.
- **D, one more loss, not counted as a finding.** A plain `time.sleep(10)` in the timeout path of `run_in_group` was red in the old "review r2 F4" case. It is now green there and in the whole suite. An added wait on the process would change the recorded list and go red, so only a bare sleep escapes.
- **D, no hang.** No break above hung. The slowest took 45 s.
- **E.** The suite's own process was stopped for 1 s again and again (after every 0.15, 0.33 and 0.6 s of running) while the cases ran. New cases: 4/4 in 6 of 6 runs. Old cases: red in 6 of 6.
- **F.** All six new entries go red through the case they name. The re-anchored `read_audit` entry does too. Two of the six (listdir, and "keeps it out of `opened`") also turn one other #893 case red. The scratch copy has three control reds in mkt_isolate, caused by its links, and I subtracted them.
- **F, pins.** The manifests hold 226, 109 and 97 entries, equal to the pins.
- **F, seconds.** 11.124 + 18.308 + 4 x 9.787 = 68.6, so 69 is right.
- **strace-measure has no mutation entry.** With its fix reverted, its own #938 case goes red (43/44).
- **G.** Apart from CL-2, CL-3 and CL-4, I found no false sentence in the changed text I read.

## Not checked

- Linux. Nothing was run there. That a zombie group gives no error on Linux, and that the `/proc` listing in `transcript_browser._proc_stats` does not change an acceptance answer there, are not verified.
- A real group that may not be signalled. CL-3 used a stand-in for `os.killpg`.
- `check-usage-pace.held_open` with a real zombie. It is an inner function of the self-test, so only its own case and the mutation were run.
- Other scripts that call `killpg` (compaction-state, gates-for-pr, ask_answerer, check-merge-ready, check-plan-code, session-state) were seen and not examined.
- `check-plan-code.py --mutate` was not run, as the brief requires. The mutations were applied by hand.

VERDICT: NOT CONVERGED
