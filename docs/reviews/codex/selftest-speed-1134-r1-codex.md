<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX1-1 — Major — [scripts/compaction-state.py:1702](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-speed-1134/scripts/compaction-state.py:1702) — claims A and B.** An in-process child does not execute the script’s entry point. I changed the entry point in a scratch copy to `raise SystemExit(42)`, built its light folder, and compared starting that script with calling the loaded module’s `main`:

```text
mutated entry process rc: 42
in-process main rc: 0
```

The commands were `python <light>/compaction-state.py --help` and `own.main(["--help"])`, with `own` loaded from that same light script. Thus the old process for each affected case would show this entry-point change, while that case’s new in-process call cannot. Other cases still start real light-script processes, so this trial does not establish that the *whole suite* lets the mutant survive. It does establish that the affected cases no longer exercise the same child execution path.

The smallest fix is to retain real children for cases whose coverage includes the entry point, or add explicit process coverage for the entry-point behavior that those cases previously exercised.

**CX1-2 — Minor — [scripts/compaction-state.py:1640](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-speed-1134/scripts/compaction-state.py:1640) — claim C.** The AST cut begins at `body.lineno`, leaving a decorator behind. In a scratch file I put `@lambda f: None` immediately before `_self_test_body`, followed by an ordinary `end` function, and ran the original and the result of `_light_scripts`:

```text
decorator original: 0 end works
decorator cut: 1 TypeError: 'NoneType' object is not callable
```

The decorator attaches to the production function following the removed body. Cut from the first decorator’s line when decorators exist, and test that adjacent code retains its behavior.

**CX1-3 — Minor — [scripts/compaction-state.py:1616](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-speed-1134/scripts/compaction-state.py:1616) and [scripts/compaction-state.py:2538](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-speed-1134/scripts/compaction-state.py:2538) — claim D.** Cleanup does not cover all failures. In a scratch run, I replaced `py_compile.compile` with a function raising `OSError` and called `_light_scripts`:

```text
setup failure: compile failed leaked folders: 1
```

The `finally` in `self_test` has not been entered when `_light_scripts` raises. Separately, I injected an exception just after replacing `run_capture` in a scratch copy and called `self_test`:

```text
after suite exception: file restored True PATH restored True run_capture restored False
```

`fixture_git.isolated()` restores the environment, and the outer `finally` restores `__file__`, but neither restores `run_capture`. Put light-folder creation under its own cleanup guard and restore `run_capture` in a `finally` around each replacement.

## Held

**A.** The first linked-worktree capture and print, the deadline and late-worktree cases, and the shell-hook cases still use real processes. Those can exercise actual exit, process lifetime and `os._exit` behavior. For the A/B interleaving and the later #1105/#1106 cases using `in_process`, a real child also supplied a separate interpreter and globals, its own `sys.path[0]`, child traceback and stderr, and an actual exit status. The replacement discards stdout and stderr, translates exceptions to status 1, skips `end`, shares the suite’s working directory and environment, and reuses `own` globals across calls. See CX1-1. I did not establish that every individual assertion in that group loses a distinct check.

**B.** The light code retains production text outside the cut, including module-level code and the entry-point text; real light processes execute that entry point. The in-process form does not execute it, as CX1-1 demonstrates. The suite’s source-reading checks were redirected to the original `script` path.

**C.** The current undecorated body is removed by its AST line span. The decorator counterexample is CX1-2. A name occurring in a string does not select the body because selection uses the AST node name.

**D.** `__file__` and the environment were restored in the injected body-exception trial. The two cleanup failures are CX1-3.

**E.** The substituted `gh` fails consistently; the changed later cases do not assert its successful output. The warmed stand-ins still run as real executables in the deadline cases, but their first-start latency is no longer part of those trials.

**F.** The arithmetic in the note is consistent: `23.6 / 56.1 ≈ 0.42`, and `25 × 0.42 = 10.5`, rounded to 12. With that price, `PYTHONDONTWRITEBYTECODE=1 python3 scripts/sweep-costs.py --fit`, using a scratch HOME and TMPDIR, reported:

```text
11456 mutations in 144 shards: worst shard 1824 s, best 1725 s
FITS — schedule: ... 7713 s against a 8280 s budget ... 7% to spare
FITS — other: ... 3887 s against a 4080 s budget ... 5% to spare
```

That is a fit at the **assumed** price; it does not validate 12 seconds on CI.

**G.** The production gate paths in the flagged `agent-watchdog.py` and `check-idle-stop.py` lines are unchanged by this diff. The suite’s in-process substitution is a weakening of the execution-path coverage described in CX1-1; it is not evidence that a production gate now accepts something it previously refused.

## Not checked

**A.** I did not run every converted case separately against mutants for stderr, `sys.path[0]`, working directory, environment, uncaught exceptions, `os._exit`, and persistent globals.

**B.** I did not run the full mutation sweep or establish that a mutant survives the entire new suite. The entry-point trial compares the two child invocation forms directly.

**C.** I did not trial comments immediately before or after the body, or Windows line endings.

**D.** I did not test Ctrl-C during each setup stage, simultaneous suites, or writes through every sibling link. The trials used one disposable scratch directory and removed it afterward; `git status --short` showed no worktree changes.

**E.** I did not compare against the machine’s real `gh`, or measure a cold executable start.

**F.** I did not obtain a CI measurement of the new suite. The old 24.5-second CI measurement and a Mac speed ratio alone do not prove that 12 seconds is a defensible CI price or that backlog #1134’s 12-second criterion holds.

**G.** I did not run every repository gate. The answers below concern the flagged paths in the submitted diff.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK ec7a3ce54b17: not a loosening
LOOSENING-CHECK 95854d3e9c5e: not a loosening
LOOSENING-CHECK 038f1d0549a3: not a loosening
LOOSENING-CHECK efd402e621ef: not a loosening
LOOSENING-CHECK 3f8bc8969376: not a loosening
LOOSENING-CHECK 12c47a19a0d1: not a loosening
LOOSENING-CHECK 58bf24e8d2ed: not a loosening
LOOSENING-CHECK 9e0e8b2207ac: not a loosening
VERDICT: NOT CONVERGED
