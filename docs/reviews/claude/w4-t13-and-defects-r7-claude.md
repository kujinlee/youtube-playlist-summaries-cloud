Reviewed head: ccc3e00c0351f46f2b5de9f33dc70c79969749eb

# w4-t13-and-defects, round 7, Claude half

## Findings

None. No Blocker, no Major, no Minor.

## Loosening answers

LOOSENING-CHECK 535887668e55: not a loosening
`scripts/ci-capacity.py:69`: A docstring line of scripts/ci-capacity.py; the text was extended by the time limit, which refuses.

LOOSENING-CHECK 42d78c42a698: not a loosening
`scripts/ci-capacity.py:389`: The same Popen call and the same CannotRun in scripts/ci-capacity.py, re-indented with the alarm's ring held off while the child starts.

LOOSENING-CHECK 46dbe2cc123c: not a loosening
`scripts/ci-capacity.py:390`: The same Popen call and the same CannotRun in scripts/ci-capacity.py, re-indented with the alarm's ring held off while the child starts.

LOOSENING-CHECK dc775836412c: not a loosening
`scripts/ci-capacity.py:391`: The same Popen call and the same CannotRun in scripts/ci-capacity.py, re-indented with the alarm's ring held off while the child starts.

LOOSENING-CHECK e3ee778b206b: not a loosening
`scripts/ci-capacity.py:392`: The same Popen call and the same CannotRun in scripts/ci-capacity.py, re-indented with the alarm's ring held off while the child starts.

LOOSENING-CHECK 0173ad5eb8cf: not a loosening
`scripts/ci-capacity.py:395`: The timeout is now caught as BaseException: the child is killed, a timeout is still CannotRun, and anything else is raised again after the kill.

LOOSENING-CHECK c648c288bf22: not a loosening
`scripts/ci-capacity.py:3219`: Input that is not JSON still gives ok False and is read as text; a space put for the `\n` and `\t` escapes makes more words read as a trigger, not fewer.

LOOSENING-CHECK 5f56868f2edd: not a loosening
`scripts/ci-capacity.py:3226`: Input that is not JSON still gives ok False and is read as text; a space put for the `\n` and `\t` escapes makes more words read as a trigger, not fewer.

LOOSENING-CHECK ce3a3674db63: not a loosening
`scripts/ci-capacity.py:3465`: Signature, docstring and first step of `hook()`, moved into `answered()` under a 50 s limit whose end is a refusal.

LOOSENING-CHECK 28c10c99c678: not a loosening
`scripts/ci-capacity.py:3466`: Signature, docstring and first step of `hook()`, moved into `answered()` under a 50 s limit whose end is a refusal.

LOOSENING-CHECK 33c4bd841418: not a loosening
`scripts/ci-capacity.py:3467`: Signature, docstring and first step of `hook()`, moved into `answered()` under a 50 s limit whose end is a refusal.

LOOSENING-CHECK 0b742401bb13: not a loosening
`scripts/ci-capacity.py:3468`: Signature, docstring and first step of `hook()`, moved into `answered()` under a 50 s limit whose end is a refusal.

LOOSENING-CHECK 54e18fa63539: not a loosening
`scripts/ci-capacity.py:3469`: Signature, docstring and first step of `hook()`, moved into `answered()` under a 50 s limit whose end is a refusal.

LOOSENING-CHECK e4b39f603c51: not a loosening
`scripts/ci-capacity.py:3470`: Signature, docstring and first step of `hook()`, moved into `answered()` under a 50 s limit whose end is a refusal.

LOOSENING-CHECK 892d03cc82d0: not a loosening
`scripts/ci-capacity.py:3471`: The search for one override in unread text became `_text_override`, which needs every trigger overridden, so it is stricter.

LOOSENING-CHECK 8bfa26a95b45: not a loosening
`scripts/ci-capacity.py:3473`: The same test, moved into `answered()`.

LOOSENING-CHECK 857a81ca3c3c: not a loosening
`scripts/ci-capacity.py:3781`: A docstring line of `post_hook`, which runs after the command and refuses nothing.

LOOSENING-CHECK 25f6a3b99e17: not a loosening
`scripts/ci-capacity.py:4064`: The self-test's alarm helper became the production function `_alarm_bounded`; its (False, None) is turned into a refusal by `hook()`.

LOOSENING-CHECK 096ab173916c: not a loosening
`scripts/ci-capacity.py:4069`: The self-test's alarm helper became the production function `_alarm_bounded`; its (False, None) is turned into a refusal by `hook()`.

LOOSENING-CHECK 20bca5527f13: not a loosening
`scripts/ci-capacity.py:4071`: The self-test's alarm helper became the production function `_alarm_bounded`; its (False, None) is turned into a refusal by `hook()`.

LOOSENING-CHECK b1cfd10161e2: not a loosening
`scripts/ci-capacity.py:4072`: The self-test's alarm helper became the production function `_alarm_bounded`; its (False, None) is turned into a refusal by `hook()`.

LOOSENING-CHECK 1502670b3b3b: not a loosening
`scripts/ci-capacity.py:4073`: The self-test's alarm helper became the production function `_alarm_bounded`; its (False, None) is turned into a refusal by `hook()`.

LOOSENING-CHECK 398509008a10: not a loosening
`scripts/ci-capacity.py:4074`: The self-test's alarm helper became the production function `_alarm_bounded`; its (False, None) is turned into a refusal by `hook()`.

LOOSENING-CHECK e0549f985c41: not a loosening
`scripts/ci-capacity.py:7248`: The self-test helper `hk` gained a `seconds` argument; no production path.

LOOSENING-CHECK 83725e2081e9: not a loosening
`scripts/ci-capacity.py:7250`: The self-test helper `hk` gained a `seconds` argument; no production path.

LOOSENING-CHECK a62bbd84ed3e: not a loosening
`scripts/ci-capacity.py:7501`: A local `import threading` is now at the top of the file.

LOOSENING-CHECK b104a1ab0c82: not a loosening
`scripts/compaction-state.py:708`: A line shown at session start by scripts/compaction-state.py (the change ruled on as CL5-2); it decides no change, push, merge, CI start or stop.

LOOSENING-CHECK b49c0478aa76: not a loosening
`scripts/compaction-state.py:709`: A line shown at session start by scripts/compaction-state.py (the change ruled on as CL5-2); it decides no change, push, merge, CI start or stop.

LOOSENING-CHECK ecb79877c548: not a loosening
`scripts/compaction-state.py:711`: A line shown at session start by scripts/compaction-state.py (the change ruled on as CL5-2); it decides no change, push, merge, CI start or stop.

LOOSENING-CHECK b590b1f19b3c: not a loosening
`scripts/explainer-serve.py:4657`: Self-test only: the helper of scripts/explainer-serve.py returns the bound each wait was asked for in place of the elapsed time (the kind ruled on as CL5-1).

LOOSENING-CHECK c9b6bdf3c022: not a loosening
`scripts/explainer-serve.py:9263`: Self-test only: the planted child sleeps 60 s and its pid must be gone, in place of a marker written late.

LOOSENING-CHECK 32e8dc209d8c: not a loosening
`scripts/explainer-serve.py:9264`: Self-test only: the planted child sleeps 60 s and its pid must be gone, in place of a marker written late.

LOOSENING-CHECK cdac8ed8d78d: not a loosening
`scripts/explainer-serve.py:10195`: Self-test only: the wait for a dead child is judged by its number of turns, in place of `< 5 s`; production gained only a `sleep=time.sleep` parameter.

LOOSENING-CHECK 5bf7abcfca68: not a loosening
`scripts/explainer-serve.py:10239`: Self-test only: the wait for a dead child is judged by its number of turns, in place of `< 5 s`; production gained only a `sleep=time.sleep` parameter.

LOOSENING-CHECK a78785b06da8: not a loosening
`scripts/goal-tree.py:6939`: The refusal is now asked through `_same_page`, which is true wherever the old comparison of scripts/goal-tree.py was.

LOOSENING-CHECK 474da6d3b16e: not a loosening
`scripts/goal-tree.py:6982`: The test is now `os.path.isfile`; where the old one refused, this one refuses.

LOOSENING-CHECK ead1c18b7f1a: not a loosening
`scripts/goal-tree.py:10844`: Self-test only: the same calls inside a try, so a raise is the named case's FAIL.

LOOSENING-CHECK 6a72e5a01604: not a loosening
`scripts/goal-tree.py:10845`: Self-test only: the same calls inside a try, so a raise is the named case's FAIL.

LOOSENING-CHECK f4a824d5c9ae: not a loosening
`scripts/goal-tree.py:10846`: Self-test only: the same calls inside a try, so a raise is the named case's FAIL.

LOOSENING-CHECK 47f485dda1f2: not a loosening
`scripts/goal-tree.py:12520`: Self-test only: a planted clock in place of a real sleep.

LOOSENING-CHECK 9cca5742e1eb: not a loosening
`scripts/goal-tree.py:12589`: Self-test only: a planted clock in place of a real sleep.

LOOSENING-CHECK a3e933bccd0b: not a loosening
`scripts/regen-pages.py:2004`: Self-test only: scripts/regen-pages.py's helper returns the waits' bounds in place of the elapsed time (the kind ruled on as CL5-1).

LOOSENING-CHECK 0ff40191ae0c: not a loosening
`scripts/session-state.py:1767`: Self-test only: stand-ins of scripts/session-state.py that raise on a command no case chose, which is stricter.

LOOSENING-CHECK e08d974c27d1: not a loosening
`scripts/session-state.py:2443`: Self-test only: stand-ins of scripts/session-state.py that raise on a command no case chose, which is stricter.

## Held

**1. scripts/ci-capacity.py lets no new start through, in what was tried.** `origin/master`'s version and this head's judged the same commands, in two trials.
- 1952 commands (about 100 wrappers by 16 starts, about 90 variable and option forms), each also as text that is not JSON: 4 parsed and 0 raw commands went from refused to let through; 16 parsed and 48 raw went the other way. The 4 are `gh pr merge` as the condition of a `while` (the plain command passes on master too) and three `gh api` calls with an explicit GET.
- 4181 commands (files written and then run, pipes into a shell, arithmetic, loops, variables): 113 went from refused to let through, read one by one, and none starts a run. They are text piped into `tr`; `push` or `git push` as an argument of `grep`, `sed`, `tr` or `sort`; `gh api` with GET; and a quoted `$(...)` inside `[ ]`. That last form was run with an `echo` in /bin/bash and /bin/zsh: nothing inside it ran. `[[ ]]`, where bash does run it, stays refused.
- `gh api --method GET -H 'X-HTTP-Method-Override: POST' <pulls>` is let through now. Without `--method` master lets it through as well, so it is no new hole.

**2. The last fix.** No mutation was found that ends its suite outside every case or turns no named case red.
- The run over scripts/mutations/session-state.json made elsewhere (`mut-ss.txt`) ended with 204 lines, all `ok`. I read that file; I did not run it.
- 16 doubtful mutations of scripts/mutations/goal-tree.json, chosen by reading, were run with mutrun.py: `selected 8, measured 8, not ok 0`, twice. They are the ones around the in-process composer, the tray, the ask pass's clock and deadline, the seed page, the lock and the owner file.

**3. What round 6 left.**
- Merge 7711501be: in a comparison of line counts over 162 files against both parents and their base, the only differences are the joined lines (row 1141, the case and mutation counts 393 and 305) and one `expect` line of session-state.json that was dropped on purpose. No manifest lost or doubled a name.
- `hook()` of scripts/ci-capacity.py: the refusal's words and the BOUND agree with the code, by reading.
- Case R2-2 of scripts/check-stalled-work.py: both planted deadline faults (`backlog #1104 r1`) are caught: `selected 2, measured 2, not ok 0`. By its own formula the 20 s delay could pass on a machine that needs many seconds only to start the hook; the case's text states that it allows for a slow machine.
- Row 1131, run with two scratch projects, one scratch HOME, a stub `gh` and local origins: the first build writes `goal-tree.project`; the second project's direct run is refused (exit 2, page unchanged by checksum); the first printed way out builds the page in its own folder (exit 0); with the owner file moved away the page is replaced and the file then names the second project; the first project is then refused.
- Row 1132, `_prompt_text` of scripts/compaction-state.py called with ten texts: only the harness's form becomes `/name args`; a name alone, a message that differs, text before or after, and a doubled command stay as typed; a typed record is never changed.
- Row 1135: the code says what the Result says, by reading; the (1) part is stated as unchanged.

## Not checked

- The other 1229 mutations of goal-tree.json, and any mutation of ci-capacity.json, were not run. A check that every mutant still compiles was started and stopped by me because it was too slow.
- Row 1131: that two builds at the same moment wait for one lock was not tried with two processes; two mutations about it (the owner asked again under the lock, a build that does not wait) are caught.
- Row 1131: the second printed way out (removing the page) was not run.
- Row 1135 was not tried apart from the suite, and R2-2 was not tried under heavy load.
- The commands in the two trials are a chosen set, not a proof about every shell form.

VERDICT: CONVERGED
