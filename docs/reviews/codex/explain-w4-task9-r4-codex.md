<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX4-1 — MAJOR — [gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t9/scripts/gen-features-page.py:3348) — claims B, C**

When `docs` is a file, `_no_copy` treats `docs/features.md` as absent and prints a command that cannot repair the refusal. I copied the scripts into a temporary project, made `docs` a file, ran the generator with a scratch home and page root, and ran its printed command:

```text
$ python3 <scratch>/project/scripts/gen-features-page.py
exit: 2
CANNOT RUN — <scratch>/project/docs/features.md is missing. Treat this as NOT RUN.
mkdir -p <scratch>/project/docs && cp -n <scratch>/project/scripts/features-template.md <scratch>/project/docs/features.md

$ <printed command>
copy exit: 1
mkdir: <scratch>/project/docs: File exists
```

The same parent-path condition affects the other callers of `_no_copy`, including a broken `docs` link. Check the parent before offering the command; refuse with the parent’s actual condition when `mkdir -p` cannot make the destination.

**CX4-2 — MAJOR — [gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t9/scripts/gen-features-page.py:3358) — claims B, C**

A nonempty `REGEN_MAIN_CHECKOUT` is treated as proof that the process is running in the runner’s clone. In a scratch project run directly, with the variable set to that project, the command was:

```text
$ REGEN_MAIN_CHECKOUT=<scratch>/project python3 <scratch>/project/scripts/gen-features-page.py
exit: 2
CANNOT RUN — docs/features.md is not on origin's branch, which this page is built from: add it there, from scripts/features-template.md, and merge that first. Treat this as NOT RUN.
```

That project had no runner or origin; copying the template locally would repair the missing input. The refusal’s statements and remedy are therefore false in this world. Distinguish an actual runner clone from an arbitrary inherited variable, and give the local remedy when appropriate.

**CX4-3 — MINOR — [goal-tree.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t9/.claude/commands/goal-tree.md:23), [regen-pages.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t9/scripts/regen-pages.py:607) — claims A, F**

A successful `regen-pages.py --all` build can log a snapshot while hiding the line the command file requires as proof of freshness. The `--all` path passes results through `report`, which discards successful generators’ output. This read-only invocation demonstrates that behavior:

```text
$ PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import importlib.util
s = importlib.util.spec_from_file_location('regen', 'scripts/regen-pages.py')
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
r = {'page': 'goal-tree', 'rc': 0, 'secs': 0.1,
     'tail': 'goal tree: snapshot logged -> .claude/goal-tree-log.jsonl'}
print('\n'.join(m.report([r], 0.1)))
PY
↻ pages rebuilt: 1 of 1 in 0.1s (goal-tree 0.1s)
```

If that is the last build, the instruction says to label the resulting fresh tree OLD. Preserve the goal-tree freshness line in the `--all` report, or make the instruction explicitly account for that build path.

## Held

- **A:** The named single-page runner path prints its generator’s captured output; the `--all` counterexample is CX4-3.
- **G:** The four requested isolated targets reported MET. Their exit 1 was the expected ratchet because they were outside `--require`:

  ```text
  $ python3 scripts/check-explain-waves.py --wave 4 --run --only w4-missing-input-R1,w4-command-shipped,w4-command-text,w4-command-followed
  MET: w4-missing-input-R1
  MET: w4-command-shipped
  MET: w4-command-text
  MET: w4-command-followed
  4 met, 0 not met, 0 not run
  ```

  The command-text target explicitly says it does not read the four rules’ content; its MET does not refute CX4-3.
- **H:** `python3 scripts/check-plan-code.py --anchors .` exited 0: “every mutation anchor resolves exactly once” and all manifest counts equal their pins.
- **I:** The repair itself is **not a loosening** of a master gate. The separately approved Task 2 change permits direct served-page builds when no runner is registered; the flagged answers below describe that path literally.

## Not checked

- **A:** I did not reproduce every failure-after-snapshot or malformed-log path.
- **B:** Beyond the two reported reproductions, I did not execute every requested file, link, permission, empty-variable, and empty-threads variant.
- **C:** I did not measure every refusal through an actual 200-character failure marker.
- **D:** I did not execute every reading mode with unreadable threads or test a non-UTF-8 locale.
- **E:** I did not run the installed-alone configuration.
- **F:** I did not follow the complete command file in both requested projects; CX4-3 concerns the `--all` freshness instruction.
- **G:** I did not independently rebuild each target’s full observation beyond the isolated target run.
- **H:** I did not apply all five mutations and run their named cases, or independently verify the growth-row cost.
- **I:** The flagged lines were compared in the change; no mutation sweep was run.

## Loosening answers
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
LOOSENING-CHECK 51b4297a145c: not a loosening
LOOSENING-CHECK 7b1954458791: not a loosening
LOOSENING-CHECK 7ab1abd3f468: not a loosening
LOOSENING-CHECK d5cbdfaadbe6: not a loosening
LOOSENING-CHECK 10e4d3fc6018: finding: a direct served-page build without a registered runner now proceeds where master refused it
LOOSENING-CHECK 2ee3a62ea535: finding: a direct served-page build without a registered runner now proceeds where master refused it
LOOSENING-CHECK ba6e3033008f: finding: a direct served-page build without a registered runner now proceeds where master refused it
LOOSENING-CHECK e625d61f4336: finding: a direct served-page build without a registered runner now proceeds where master refused it
LOOSENING-CHECK 10f1d57f7a89: finding: a direct served-page build without a registered runner now proceeds where master refused it
LOOSENING-CHECK 8725555b392c: not a loosening
LOOSENING-CHECK 899c06a9709a: not a loosening
LOOSENING-CHECK d913f7aca02e: not a loosening
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
