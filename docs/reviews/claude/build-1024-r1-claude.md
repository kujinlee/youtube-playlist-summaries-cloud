Reviewed head: 33524c5bd7114e150459555e7eed25e0546a9077

Subject: `git diff 8fcbbffba 33524c5bd`, backlog #1024, mainly `scripts/pre-ci-gates.py`. Round 1, Claude half. Every step executed for this review was either a stub writing markers in a scratch folder, or a real step run with `--only`: check-fixture-variation, the self-test counts, and the two check-review-recorded steps.

## Findings

### CL-1 · MAJOR · `scripts/pre-ci-gates.py` `commands_of`, `_one` (through `gates-for-pr.py` `step_keys`): some valid YAML is read wrongly, and the step is reported PASS

None of these shapes is in today's `ci.yml`: a scan for continued `run:` lines, quoted keys, wide dashes and a space before the colon found 0 of each. It is MAJOR by the round's rule (a false green), and because the docstring promises the opposite for the future: "a step added to ci.yml tomorrow is either plainly runnable or visibly absent".

**Input A, a plain `run:` continued on a deeper line:**

```yaml
      - name: gate
        run: python3 scripts/gate.py --go
          --strict
```

- YAML folds this to `python3 scripts/gate.py --go --strict`. The runner starts only `gate.py --go`.
- Run through `main` on a fixture repository, with a stub that exits 1 under `--strict`: the runner printed `gate | PASS` and exited 0. The full command exits 1.
- With `&& gh issue create` or `&& python3 scripts/alert.py` (a never-list script) as the second line, the step is also selected. The second command is dropped without a word. It is not executed.

**Input B, keys the reader does not see.** Each of these steps is selected, although the docstring says a step with `env:` or `shell:` does not run:

- `"env":`, `"shell":` and `"if": github.event_name == 'push'` (quoted keys);
- `env :` (space before the colon);
- `env:` or `if:` under a wide dash (`-   run: ...`).

The quoted `"env":` case was also run through `main`: PASS, exit 0.

**Input C, a step listed with a false reason.** A quoted `"run":`, a wide-dash `name:` followed by `run:`, an alias step (`- *s`) and a flow step (`- {name: x, run: ...}`) are listed as "a `uses:` action: checkout, setup or cache".

**Should happen:** any step whose lines are not fully understood is NOT RUN, or refuses the plan.

**Proposed fix, in `plan` or `_one`, where the raw lines are already available:**

1. Refuse the plan when a non-blank, non-comment line of a step, outside a `run: |` body and outside a known mapping such as `with:` or `env:`, is not a plain `key:` at indent + 2.
2. In `commands_of`, return no command when a non-block `run:` is followed by a deeper line.
3. Give the "`uses:` action" reason only when `uses` is among the keys; otherwise say "the reader found no `run:` or `uses:` here".

### CL-2 · MINOR · `plan`, reason taken from `gates-for-pr.py` `OTHER_JOBS`: one NOT RUN reason is false in today's real output

- **Input:** `python3 scripts/pre-ci-gates.py --list` on this head.
- **Happens:** it prints "every step of the job `mutation-sweep` — the FULL mutation sweep, on CI's shards; locally only the slices for moved files run". That is true of `gates-for-pr.py`. This script runs no mutation slice at all. An author who reads the line will believe the slices for the moved files were run.
- **Fix:** override that one reason here: "the mutation sweep; nothing of it runs here, `gates-for-pr.py` runs the slices for moved files".

### CL-3 · MINOR · self-test: six behaviours can be broken and all 84 cases stay green

Each mutant was built in memory and run through the script's own self-test. The unmodified control passed 84/84. Two kill controls went red (76/84 and 82/84), so the method can detect a break.

| Behaviour broken | Result |
|---|---|
| `main` passes `None` instead of the PR body to `plan` (the PR #796 path) | 84/84 |
| the interrupt handler in `run_all` does nothing: no stop flag, no kill | 84/84 |
| `max(dirty, after)` becomes `dirty`, so dirt made by a step is not reported | 84/84 |
| `shell:`, `working-directory:` and `continue-on-error:` count as plain keys | 84/84 |
| only the pipe counts as shell syntax (`&&`, `;`, `$X`, `>` are allowed) | 84/84 |
| `'gh'` in single quotes is not seen | 84/84 |

- The first row matters most. `--pr-body-file` can stop reaching the step, and the only test of the flag through `main` uses a missing file.
- The case "after an interrupt nothing new starts" sets `_STOP` by hand, so it does not test an interrupt.
- "a step that sets `env:` does not run" is driven only with `env:`, and "shell syntax does not run" only with a pipe.
- **Fix:** one `main` run with a body file and a `check-review-recorded` stub that records its arguments; one interrupt raised inside `run_all`; one step that writes to a clean tree; a table of inputs for `SHELL_META`, `PLAIN_KEYS` and `CALLS_GH`.

### CL-4 · MINOR · `main` (`dirty_paths`): most changes a step makes are not reported, and the docstring states no such bound

`main` compares only the number of `git status --porcelain` lines before and after. Shown with stub steps:

- **The author's file is already modified and a step overwrites it.** The count stays 1. The author's edit is gone, and the output only says that the tree is dirty.
- **A step writes outside the worktree,** into its parent folder. Nothing is printed. By reading, an ignored file such as one in `node_modules` is the same case; I did not run that.
- **The tree was clean and a step writes a file.** The final line does say DIRTY, but it only warns about what "a push would not send". It does not say that a step did it.

A mutant of this script's own fixture has already emptied a real `node_modules` (the comment above `WF_MAIN`), so the bound is worth stating.

**Fix:** keep the status text plus a hash of the listed files, compare before and after, and print "a STEP changed: <paths>" when they differ. Add a BOUND line: changes to ignored files and to other checkouts are not detected.

### CL-5 · MINOR · `step_env`: "git given no credential helper" is false for a helper in the repository's own config

- **Input:** a fixture repository with `git config --local credential.helper` set to a stub, and a step that runs `git credential fill` for `example.invalid` (no network).
- **Happens:** the step received `username=u password=FAKE-SECRET`. `GIT_CONFIG_NOSYSTEM` and an empty HOME remove the system and global files only. `.git/config` is still read, which by reading also covers `http.extraheader`.
- **Today:** this clone's local config holds no credential helper or header, so nothing leaks now. Its worktrees share that config.
- **Fix:** add `GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0=credential.helper` and an empty `GIT_CONFIG_VALUE_0`, which resets the helper list, or narrow the sentence.

### CL-6 · MINOR · `CALLS_GH`: the documented rule "a script that does not call `gh`" misses common spellings

- **Input:** scripts in a non-self-test mode containing `"gh issue create"` (a shell string), `"gh issue create".split()`, or `["/opt/homebrew/bin/gh", ...]`.
- **Happens:** all three are selected to run (plan only; none was executed). The BOUND in the docstring mentions only imported files, not these.
- **Harm is limited:** the first two reach the refusing `gh`. The third would start the real `gh`, with no token in the environment and an empty config folder. I searched the 47 scripts selected in a non-self-test mode and found no real `gh` call.
- **Fix:** match `["'](?:[\w./-]*/)?gh[\s"']`, or name the limit in the BOUND.

### CL-7 · MINOR · `run_all` / `main`: SIGTERM to the runner leaves its steps running with no limit

- **Input:** a stub step that sleeps 12 s with `--timeout 3`; SIGTERM sent to the runner once the step had started.
- **Happens:** the step was still alive 5 s after the runner died, so the 3 s limit no longer applied. Only an exception such as Ctrl-C reaches the cleanup, and each step is in its own session, so a signal to the runner does not reach it.
- **Fix:** install a SIGTERM handler in `main` that raises `KeyboardInterrupt`, or state the bound.

### CL-8 · MINOR · `narrow` and `DEFAULT_TIMEOUT`: on this very branch the default limit is too short to finish with exit 0

- **Input:** `python3 scripts/pre-ci-gates.py --only check-fixture-variation.py` on this head, at a load average of about 7 to 9. The text also matches the narrowed counts step's arguments.
- **Happens:** "Declared self-test counts match the suites (ONLY the 10 suite(s) …)" ended TIMEOUT at 240.1 s, exit 2. `batch-ci.py` was still running at 210 s.
- **Why:** the narrowed step runs the changed scripts' own self-tests, including ones `excluded` leaves out as slow (check-fixture-variation, ci-capacity). It is loud, not a false green. But a branch that edits several gate scripts is a likely user, and it gets a non-zero exit caused by the limit.
- **Fix:** give this step its own, larger limit, or print the `--timeout` to use.

### CL-9 · NIT · `LIVE.gh_is_data`: the rule does nothing today

Emptying it changes no line of today's plan. Its one script, `check-publishability.py`, appears only as a self-test and as a scan, and both are already in `excluded`. It could go, with its case, its mutation and its branch in `stale_rules`.

### CL-10 · NIT · `main`: a green run does not point out that the PR #796 check was left out

Without `--pr-body-file`, `check-review-recorded` is one of about 42 NOT RUN rows and does not affect the exit code. The docstring gives PR #796 as a reason the script exists. One extra line before the final one would do: "check-review-recorded was NOT RUN: pass --pr-body-file".

### The three questions

**(a) Is it worth its size?** 578 lines come before the self-test and 483 are the self-test, plus an 809-line manifest. The value is real (see b), but it overlaps `gates-for-pr.py`: both derive steps from the same halves, start each in its own session with a log and a limit, and print a tally through the same `status_of` and `exit_code`.

- It could be a `--fast` mode of `gates-for-pr.py`. `run_gate` would take an `env` and a pool, and `ci_gates` would take the exclusion list.
- What is really new is `step_env`, `_kill_tree`, `narrow`, the exclusion list, the one-command blocks and the PR body.
- Code that could go now without losing a stated behaviour: `gh_is_data` (CL-9). `replayed` and `serial` serve one step each, and `needs` two.
- This is a design preference, not a defect. I would not block on it.

**(b) Would it have caught the two failures?**

- **PR #795: yes, by default.** The real plan's step, run by `run_step` on the scripts of `089e7c201^` (the red tree), ended FAIL, rc 1, in 37 s. It named `check-explain-waves.py` parameters and the dead `served.tree` exemption.
- **PR #796: only with `--pr-body-file`.** On this worktree a body without a waiver gave FAIL, rc 1; a body with a `NO-REVIEW:` line gave PASS, rc 0. This shows the same kind of failure, not PR #796's own tree. Without the flag the check is only listed. One part no local run can catch: commit `9eaa60301` says a CI re-run replays the frozen PR body, while the local run reads the file it is given.

**(c) Which fast, safe steps are left out?** 114 steps would run and 42 would not. Apart from CL-2 I found no false reason in the real list.

- The slow reasons rest on timings taken at loads from 10 to 76, which the file says openly. The most doubtful are `check-rc-contract self-test` (40 s at load 57), `check-main-drivable self-test` (52 s at load 72) and `check-fixture-variation self-test` (over 60 s at load 68). They may be fast enough on a quiet machine. I did not re-time them.
- Typecheck, the confinement guard and the two markdown-it steps are left out here only because this worktree has no `node_modules`, which is what the output says.

## Held

- **Claim 1, on today's file.** I found no selected step that breaks the rule. `sweep-red-alert.py` is never selected, also when planted in a half of `verify` (a self-test case). In the probe, folded two-line blocks, `if:`, and `working-directory:` steps were refused.
- **Claim 2, on today's file.** I found no step of either half missing from the list. The only false reason is CL-2.
- **Claim 3, statuses.** Exit 0, 1, 2 and 3, a time-out, a failed start and an empty selection all give the documented status and exit code. The kill controls confirm the suite notices a broken status.
- **Claim 4, the rest.** No parent token reaches a step, HOME and TMPDIR are the step's own and are removed, and `gh` is the refusal.
- **Claim 7.** `ci.yml` gains one self-test step. The edits to `check-plan-code.py`, `check-fixture-variation.py`, `check-selftest-counts.py` and `shipping-sets.json` add this script to lists and pins. Nothing I read loosens a check. The three new EXEMPT entries concern only this script's `main`.
- **Runs on this head.** `--self-test` 84/84 in 16 s. `check-plan-code.py --anchors .` passes (123 manifests, 9,965 entries). The live check-fixture-variation step passes (80 s).

## Not checked

- The bare command, all 114 steps together, was never run: forbidden for this round. So interference between parallel steps is unverified, including whether the one `serial` entry is enough.
- `check-plan-code.py --mutate` was not run (forbidden). The 73 manifest entries were read by name, not executed.
- The self-test counts step never finished here (CL-8), so the declared counts are unverified by me.
- Claim 8 was checked sentence by sentence only where a finding above names the sentence; I found no other false one by reading.
- Three of my shell commands were refused by the repository's push hook because their text mentioned a push beside shell syntax. None was a git push. I narrowed one, and saved the other two as files with the Write tool, the route `builder-rules.md` gives for this case.

VERDICT: NOT CONVERGED
