Reviewed head: 36c10af3b801c42e15a837f98aca59417a3251c1

Round 1, the Claude half. Subject: `git diff 8c47ba9b2..HEAD`. "Old" is the suite at 8c47ba9b2, "new" the suite at the
head, each run in its own scratch copy, with a failing pull-request command first on PATH unless said otherwise.

## Findings

### CL1-1 — MINOR — A — `scripts/compaction-state.py`, `in_process`
**Claim:** no case lost what it checks; what only a process shows, the kill at the deadline included, is in other cases.
**Instead:** `in_process(cmd, timeout)` ignores `timeout`, so the cases of the #1105/#1106 block no longer check that
their child ends in time. Other cases still prove the kill itself, but not that these paths (a subagent's capture) stay
under it.
**Evidence:** hand mutant, in `_child` after `sid = ...`: `if (payload or {}).get('agent_id'): time.sleep(35)`. In use the
child is killed at `CAPTURE_TIMEOUT` = 11 s, so no subagent's capture is ever published.

```
child-slow    old rc 1 fails 1 237/238   [FAIL] #1105: a subagent's capture goes to a folder of its own, ...
child-slow    new rc 0 fails 0 238/238
```

A child that never returned would hang the new suite until the harness's own limit; that is inferred, not run.
Minor: the shipped script is right, and the shared kill is still witnessed by real processes.
**Fix:** in `in_process`, take the time before `own.main`, and when more than `timeout` has passed return what
`run_capture` returns for a child it killed. That catches a slow child, not one that never ends; say so in the docstring.

### CL1-2 — MINOR — C — `scripts/compaction-state.py`, `_light_scripts`
**Claim:** the cut of `_self_test_body` is safe with decorators.
**Instead:** `body.lineno` is the `def` line, so a decorator on `_self_test_body` stays behind and decorates the next
function, `end`.
**Evidence:** `_light_scripts` run on a small crafted script with a decorated body: `end.__name__` printed `gone` (the
decorator's inner function) where every other form printed `end`. Nothing decorates the body today.
**Fix:** cut from `min([body.lineno, *(d.lineno for d in body.decorator_list)])`.

## Held

- **A, B.** Thirteen hand mutants of production lines, old against new. Eight die in both: `__main__` guard off for the
  print child; exit code of a print child; `SNAPSHOT_CAP`; an uncaught exception and a `sys.exit(3)` in a subagent's
  child; `--now` dropped; `--root` dropped; `--until` in the past. Fewer cases report the first two (15 and 14 old, 3 and
  3 new), the end-to-end case among them in both. Four survive BOTH, so not this change: `os._exit(0)` for a capture,
  `main()` without `started`, `STARTED` 20 s early, a child's `stdin=None`. Only CL1-1's is caught by the old suite and
  missed by the new. (`STARTED` 20 s early failed the 512 MiB case once in the new suite and passed when run again. I
  read that as load; it was not traced.)
- **A, by reading.** `own` is a second module instance, so names a case replaces in the parent do not reach it. The
  interpreter start, `sys.path[0]`, standard error and `os._exit` are still met by the cases with real children: end to
  end, the kill, setpgid, the hook scripts, the warn and handoff hooks. No child starts the shipped file itself any more;
  the suite's own start does.
- **C, the rest.** Comments directly before and after, CRLF, the name in a string before or inside the body, a form feed
  and U+2028 in the text, a nested method of the same name: the text outside the body ran unchanged.
- **D.** Ctrl-C at 0.6, 5 and 14 s, and an interrupt raised inside `_light_scripts`: nothing left in TMPDIR (the light
  folder lies inside the folder `fixture_git.isolated()` removes). Two suites at once: 240/240 twice, nothing left. No
  existing file of `scripts/` changed. In `scripts/__pycache__` the new suite wrote 3 files (check-plan-code,
  coverage_verdict, fixture_git), so "no file there" is not literally true; the old one writes 8, those 3 among them.
- **E.** The old suite gives 238/238 with the machine's own command and with the failing stand-in, at the same CPU cost
  (68.0 s and 67.7 s). S-one and the end-to-end case run before the stand-in and still use the machine's own command.
- **F.** The arithmetic is as the note says. My CPU ratios, new to old, one pair each: 25.5/44.5 = 0.57 and 29.1/67.7 =
  0.43; the first gives 14.3 s on CI, over 12 s. The budget bears that: a worst shard of 1824 s at 12 s holds about 152 of
  these mutations, and the pull-request budget (4080 s, less 60 s setup and the 1200 s tail) is reached at about 18.5 s
  each. `sweep-costs.py --fit` is rc 0 at 12, 14.5, 19 and 25 s. The backlog row's own condition, at most 12 s on a CI
  runner, is NOT yet shown: read it from this branch's CI sweep before the merge.
- **G.** Not a loosening of any gate: production text is unchanged, and no mutation or case was removed. The one weaker
  check is CL1-1, a self-test case, not a gate.

## Not checked

- The time on a CI runner: no run of this branch exists.
- The full set of mutations (the brief excludes it; "203 of 203" is taken from the change).
- `STARTED`, `PATH` and `run_capture` after an exception in the middle of the in-process block: read only.
  `isolated()` restores the environment; `run_capture` has no `finally`, in a process that is then ending.
- State the second instance keeps between in-process calls (the cached session-state module): read, no mutant tried.
- `mutations: 155` in the cost row against 203 entries in the manifest: which of the two the cut uses was not traced.

VERDICT: CONVERGED
