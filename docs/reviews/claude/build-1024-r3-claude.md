Reviewed head: 621c9618f8bb57f9aa369fad321f9bdba4c1477b

# Backlog #1024, round 3, Claude half: `scripts/pre-ci-gates.py`

Everything below was run on a scratch copy, with a temporary HOME and stub scripts, unless it says "read".
The unchanged self-test gave `106/106 cases passed` (99 s, at a load average near 300).

## Findings

### CL3-1 (MAJOR): a step whose dash stands alone on its line is neither run nor listed
- Symbol: `steps_of` (a step opens only at `      - `, with the space) and `_one` (the `excluded` and `uses:` answers come before any line is checked).
- Exact input, valid YAML, placed after `      - uses: actions/checkout@v4`; `bad.py` exits 1:

```yaml
      -
        name: broken
        run: python3 scripts/bad.py
```

- Actual: `3 passed · 0 failed · 3 NOT RUN here`, exit 0. The word `broken` is nowhere in the output. The step was joined to the checkout step, whose line says "a `uses:` action: checkout, setup or cache".
- The same happens after an `excluded` step: that row says only "slow", exit 0. After a plain step, the plain step becomes "not a shape this script reads"; the new step is still not named.
- Control, with `      - name: broken`: `FAIL (rc 1)`, exit 1.
- Expected: its own line, or a refused plan. The docstring says a new step is "either plainly runnable or visibly absent". `steps_of` says a line that belongs to no step lands in the one above, "which `STEP` then refuses"; for a `uses:` or `excluded` step above, `STEP` is never asked.
- Evidence: the real `main` on a fixture repository. Ruby's YAML parser reads this form as two steps.
- Reach: ci.yml has no bare dash today. Backlog #1021 round 2 (C2-1, MAJOR) was the same shape in other readers of this file.
- Origin: the round 1 fold (933fb8ffa), which wrote this splitter. The round 2 fix did not cause it and did not close it.

### CL3-2 (MAJOR): a command whose script name does not end at `.py` is reported PASS
- Symbol: `python_command`, through `PY_RUN` in `scripts/gates-for-pr.py` (`(scripts/[\w.-]+\.py)(.*)$`, no space required after `.py`).
- Exact input, as the `run:` of a normal named step:

| `run:` | the shell | `main --only one` |
|---|---|---|
| `python3 scripts/ok.py--self-test` | exit 2, no such file | `1 passed`, exit 0 |
| `python3 scripts/ok.pyc` | exit 2 | `1 passed`, exit 0 |
| `python3 scripts/ok.py.bak` | exit 2 | `1 passed`, exit 0 |
| `python3 scripts/ok.py/../two.py` | exit 2 | `1 passed`, exit 0 |

- Actual: the command is cut after `.py`. `scripts/ok.py` runs with the rest as its argument, and the step is PASS.
- Expected: NOT RUN, or the red that CI gives. The docstring promises "one `python3 scripts/<x>.py ...` with plain arguments".
- Evidence: a fixture repository of stubs, the real `main`, and `bash -e -c` on the same text.
- Reach: no step of today's ci.yml has this form. One missing space in a new step is enough.
- Origin: there from the start (4a904ab14). `PY_RUN` itself is older and on master. Not caused by the round 2 fix.
- Possible fix, not run: compare the second word of `shlex.split(command)` with the matched script.

### CL3-3 (MINOR): the interpreter step is PASS here where CI's own check would refuse, and its warning is lost
- Symbol: `step_env` (`ENV_KEPT` drops `GITHUB_ACTIONS`) and the report in `main`.
- Exact input: `python3 scripts/pre-ci-gates.py --only 'The Python pin took effect'` on this machine, Python 3.14.
- Actual: `| The Python pin took effect | PASS | 0.3 |`, exit 0, with no note. In this mode the script only advises. It prints "ADVISORY — this machine runs Python 3.14; CI runs 3.12. Treat a local green as PROVISIONAL". The log is deleted after a full pass, so nobody sees that line.
- With `GITHUB_ACTIONS=true` the same script on the same machine exits 1.
- Expected: a note on that row, or a bound that names it. The bounds mention `env:` in the workflow and "this machine's tools", not the variables the runner sets.
- Origin: from the start.

### CL3-4 (MINOR): a job with a quoted id is run as part of the last half
- Symbol: `plan`, through `job_blocks` in `check-python-pin.py`.
- Exact input: `  "other":` with one step `intruder`, placed between `verify-2` and `verify`.
- Actual: `intruder` runs and is `PASS`. The job has no line of its own.
- Expected: one NOT RUN line. `plan` says "Every job outside `verify`'s halves is one NOT RUN line".
- Origin: from the start; the job reader is shared and older.

### CL3-5 (MINOR): a changed tracked file that is not UTF-8 ends the command in a traceback with exit 1
- Symbol: `_git` (`text=True`, strict decoding), called by `worktree()` in `main`.
- Exact input: a tracked `latin.txt` holding the byte `\xe9`, then modified.
- Actual: `UnicodeDecodeError`, exit 1. If the author changed the file, no step runs. If a step changed it, the step has run and the final line is missing.
- Expected: exit 2, CANNOT RUN. Exit 1 is documented as "a step FAILED".
- Reach: 0 tracked text files in this repository are non-UTF-8 today.
- Origin: the round 1 fold (933fb8ffa), which added `git diff HEAD`.

### CL3-6 (MINOR): a closed terminal (SIGHUP) or SIGQUIT leaves every running step alive, without a limit
- Symbol: `main`, which handles SIGTERM only.
- Exact input: two steps, each with one child in its group and one in its own session, `--jobs 2 --timeout 15`; then SIGHUP to the command.
- Actual: 6 of 6 processes alive after 1 s, and 6 of 6 still alive about 21 s later, past the 15 s limit. The `pci-` folders stay too. SIGQUIT gives the same.
- Expected: the same cleanup as SIGTERM, or a stated bound. The code comment says "no step is left running".
- Origin: from the start. The round 1 fold added SIGTERM only.

### CL3-7 (MINOR, text): a new file in an already untracked folder is not reported, and the bound does not say so
- Symbol: `worktree()` and "BOUND, writes" in the docstring.
- Exact input: an untracked `scratchdir/` exists; the step writes `scratchdir/new.txt`.
- Actual: the final line says DIRTY, but not that the worktree changed during the run. git shows `?? scratchdir/` before and after.
- Expected: the bound names it. It names only "an untracked file that was there before", and this file is new.
- Origin: the round 1 fold (933fb8ffa).

## Held

- **The round 2 fix, for repeats.** A repeated setup step is dropped only when its text and command both match. About 30 odd step shapes and 12 workflow or setup variants went through `plan`: quoted keys and names, comments, block scalars with blank, comment and second lines, a step with no name, a duplicate key, a merge key, repeats in one half and across halves. CL3-1, CL3-2 and CL3-4 are the only failures I found among them.
- **Round 1 and round 2 fixes undone, one at a time.** 23 mutants, every one red; the unchanged control beside them gave 106/106.

| Finding | Fix undone | Case that went red (first one) |
|---|---|---|
| CX2-1 | skip by name alone | a step under a setup step's name that differs has its own line |
| CX2-1 | skip by text, not command | a repeat is setup by its command too |
| CX2-1 | counts step scoped by name | another command under the counts step's name runs as written |
| CL-1 | trailing lines ignored; quoted keys skipped (2) | any other shape does not run |
| CX-2, CX-3 | replayed text not compared; compared as a prefix (2) | a replayed step whose text changed anywhere does not run |
| CX-1, CL-6 | old `gh` patterns (2) | `gh` or github.com in any string counts |
| CX-4, CL-5 | no protocol limit; no empty helper (2) | git refuses https; a credential helper gives a step nothing |
| CX-5, CL-4 | change ignored; only the count compared (2) | a step that writes to the worktree is reported |
| CL-2 | sweep reason | the sweep's reason says that nothing of it runs here |
| CL-3, CX-6 | PR body dropped; `shell:` accepted; only a pipe refused (3) | the case for each |
| CL-7 | handler removed; interrupt cleanup removed (2) | a SIGTERM kills the running step |
| CL-8 | limit unread; limit unused (2) | a step's own `timeout-minutes` is its limit; it comes before the run's |
| CL-10 | missed replayed steps not named | the final line gives the counts |
| kill tree | own-session groups not killed | a child in its OWN session is killed at the limit |

- CL-9 deleted a function, so there is nothing to undo.
- **The three `gh` exceptions (read).** `check-fixture-variation.py` starts no process; its `gh` strings are parameter names. `check-page-links.py --sources` holds one github.com string, in a self-test case. `check-reference-namespace.py --base` starts only `git`, and its github.com string is in a self-test case. A pattern search found no absolute path to `gh` in a selected script, except as test text.
- **Cleanup.** Timeout, SIGTERM and SIGINT: 6 of 6 processes gone after 1 s, own-session children included. A step that ends normally leaves no child in its group. Its child in an own session lives on; `_kill_tree` states that as a bound.
- **Exit codes.** 0 on a pass, 1 on a failed step and 2 on a timeout, as documented. The exceptions are CL3-5, and an interrupt, which ends by signal with a traceback.
- "106 cases" is true. Every excluded self-test's script is in `check-selftest-counts.POPULATION`, as the "still run when the branch changes ITS script" sentence needs.
- `--list` in the worktree: 114 would run, 42 would not, nothing ran.

## Not checked

- The command over its whole plan, and therefore the real result and time of the 114 steps.
- The real `gh`: whether one started by an absolute path could find a login in the macOS keychain with an empty HOME.
- The repository's own mutation run (`--mutate`) and its manifest entries. The mutants above are my own.
- A second Ctrl-C during the cleanup.
- Whether each "slow: N s" figure is right.
- Linux behaviour of `ps` and of the signals.
- The sweep price files.

VERDICT: NOT CONVERGED
