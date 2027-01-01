<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX1-1 — BLOCKER — [scripts/explainer-serve.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-906/scripts/explainer-serve.py:5259), claim G.** The rewritten `#627 r1` case passes a delay that the base revision refused. I planted a two-second `threading.Event().wait(2)` in `CopyFetcher.poke` when a fetch was already running, then ran only the named case on each revision:

```text
HEAD:        ok     ⭐ #627 r1 (Claude F7, Codex 6): a poke never waits on a fetch it did not start; a running fetch is SAID
298c5f2a4:  [FAIL] ⭐ #627 r1 (Claude F7, Codex 6): a poke never waits on a fetch it did not start; a running fetch is SAID
```

The scratch command was `python3 poke_probe.py` followed by `python3 scripts/explainer-serve.py --suite-shard 0/1`, with the shard restricted to that case. The new case observes calls to `thread.join` but misses other blocking work. **Smallest fix:** test the nonblocking decision through a seam that observes every wait the implementation can make, including waits other than `join`.

**CX1-2 — MAJOR — [scripts/explainer-serve.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-906/scripts/explainer-serve.py:9963), claim A.** A later answer does not prove the process was never told to stop. I planted a production defect in `suite_servers` that sends `SIGTERM` to the process named by the record. The test’s stand-in handled that signal by scheduling its exit three seconds later, while continuing to answer HTTP. Running the restricted shard gave:

```text
$ python3 slow_signal.py
$ python3 scripts/explainer-serve.py --suite-shard 0/1
  ok     #863 r1 F1 a start tracks only what it created: a foreign session leader on the port, in the record, running a path that contains the script's, is neither tracked nor signalled — refused start or none
```

The case passed despite the forbidden signal. A separate probe of `_still_echoes` likewise returned `True` after `SIGTERM` was sent to a child with delayed exit. **Smallest fix:** have the stand-ins record receipt of the stop signal and assert that no signal was received; retain an answer or readiness handshake for process state.

**CX1-3 — MAJOR — [scripts/explainer-serve.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-906/scripts/explainer-serve.py:11706), claim D.** The guard accepts both a new shared-module swap and a replacement under an exempted name. In a scratch copy, `python3 probe.py` added `globals()['os'] = replacements[0]` inside a new function:

```text
new swap detected: False
```

`python3 exemption_probe.py` removed the existing exempted `nap` sleep and added a different `nap` containing a sleep:

```text
original exempt occurrence: 1
guard sees change: False
exempt nap count: 1
```

`fair()` treats every subscript value as a restoration, and exemptions count only shape and innermost function name. A common additional spelling the guard misses is `os.kill, saved = fake, os.kill`: the assignment target is a tuple, not an `ast.Attribute`. **Smallest fix:** recognize actual saved-value restorations narrowly, inspect assignment targets recursively, and identify exemptions by their enclosing case and specific occurrence.

**CX1-4 — MINOR — [scripts/gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-906/scripts/gen-features-page.py:3387), claim E.** A non-writable `docs` folder still receives a copy command that cannot work. This behavior predates the reviewed diff, but it is one of the expressly requested refusal trials. With a scratch `docs` directory at mode `0555`, `python3 permission_probe.py` returned:

```text
refusal reason: None
command exit: 1 stderr: cp: …/locked/docs/features.md: Permission denied
```

**Smallest fix:** when the destination folder cannot be written, explain that condition or omit the copy command.

## Held

- **A:** The two priority defects were planted separately in scratch production code. The named `#863 r1 F1` case and `#631 r2 Y3` case each printed `[FAIL]` for their respective mutation. CX1-2 limits what the former proves.
- **E:** In a scratch Git project, the requested command reported `MET` for both `w4-command-text` and `w4-command-followed`, with `2 met, 0 not met, 0 not run`.
- **F:** Counting the three mutation manifests returned 331 for `explainer-serve`, 145 for `gen-features-page`, and 97 for `regen-pages`.
- **G:** **A loosening**, at the `#627 r1` case described in CX1-1.
- Scratch files were removed. No repository file was changed by these trials. A separate untracked review file appeared in `git status` during the review; I did not create or alter it.

## Not checked

- **A:** The remaining converted cases were not each subjected to their named production defect.
- **B:** The requested one-at-a-time one-to-three-second delay trials were not completed.
- **C:** Real start, stop, and refresh behavior was not fully exercised.
- **D:** All three guard shapes and every exemption were not independently tested. CX1-3 establishes failures of the requested guard and exemption properties.
- **E:** The remaining requested filesystem shapes, actual `--all` and `--hook` snapshot trials, and snapshot behavior in a newly installed project were not fully exercised.
- **F:** The four new, three re-bound, and eight affected mutations were not each run through their named cases; the growth-row accounting was not verified.
- **G:** The flagged lines omitted from the section below were not sufficiently checked to certify either answer. Their missing answers leave the merge gate on HOLD.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK 891bfebe92bb: not a loosening
LOOSENING-CHECK ae301f0f8ae3: not a loosening
LOOSENING-CHECK 8a4c408f8dab: not a loosening
LOOSENING-CHECK b0d470a586a9: not a loosening
LOOSENING-CHECK bd7167c6099c: not a loosening
LOOSENING-CHECK 32f293323ffb: not a loosening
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
LOOSENING-CHECK ec7a3ce54b17: not a loosening
LOOSENING-CHECK 95854d3e9c5e: not a loosening
LOOSENING-CHECK 038f1d0549a3: not a loosening
LOOSENING-CHECK efd402e621ef: not a loosening
LOOSENING-CHECK 3f8bc8969376: not a loosening
LOOSENING-CHECK 12c47a19a0d1: not a loosening
LOOSENING-CHECK 9e0e8b2207ac: not a loosening
LOOSENING-CHECK a4dc943f21e4: finding: the case accepts a two-second wait in poke when another fetch is running
LOOSENING-CHECK 9a24c02060ce: finding: the case accepts a two-second wait in poke when another fetch is running
LOOSENING-CHECK 7e3a9467075b: finding: the case accepts a two-second wait in poke when another fetch is running
LOOSENING-CHECK 08521a3c1a94: not a loosening
LOOSENING-CHECK bbeb6943b6a3: not a loosening
LOOSENING-CHECK 51b4297a145c: not a loosening
LOOSENING-CHECK 7b1954458791: not a loosening
LOOSENING-CHECK 7ab1abd3f468: not a loosening
LOOSENING-CHECK d5cbdfaadbe6: not a loosening
LOOSENING-CHECK 669177e3d501: not a loosening
LOOSENING-CHECK 708e41ab0dc2: not a loosening
LOOSENING-CHECK 0312ef9241e1: not a loosening
LOOSENING-CHECK 5797d67e1062: not a loosening
LOOSENING-CHECK b8e6da8a39a2: not a loosening
LOOSENING-CHECK d9400964149e: not a loosening
LOOSENING-CHECK 0effd2b36bdf: not a loosening
LOOSENING-CHECK 390f06b65a80: not a loosening
LOOSENING-CHECK 1950b49f2e44: not a loosening
LOOSENING-CHECK 0245acf53598: not a loosening
LOOSENING-CHECK b1955b070ac7: not a loosening
LOOSENING-CHECK 7d0aa9d71823: not a loosening
LOOSENING-CHECK 8725555b392c: not a loosening
LOOSENING-CHECK 899c06a9709a: not a loosening
LOOSENING-CHECK d913f7aca02e: not a loosening
LOOSENING-CHECK 48881d62a577: not a loosening
LOOSENING-CHECK 5ff26a8e5e1c: not a loosening
LOOSENING-CHECK a7641441291c: not a loosening
LOOSENING-CHECK 16ecf4461e7a: not a loosening

VERDICT: NOT CONVERGED
