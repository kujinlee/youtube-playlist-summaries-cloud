<!-- codex-review: model=gpt-6.1-terra -->

**HIGH — A failed second merge-base lookup can reopen the restored-bytes hole.** [check-review-recorded.py:1420](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-883-restored-bytes/scripts/check-review-recorded.py:1420) treats `onto=None` as “master moved nothing.” The earlier lookup in `changed_paths` does not guarantee that the separate lookup at [line 1764](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-883-restored-bytes/scripts/check-review-recorded.py:1764) succeeds. If it fails after a branch merges master and restores either the code file or the log to the round’s bytes, `after` and `moved` both omit that path, so the new check does not ask about it. This is a failure-injection case; I did not reproduce it through the full CLI. The failure-to-empty conversion is directly observable with:

```sh
python3 -c 'import runpy, subprocess; m=runpy.run_path("scripts/check-review-recorded.py"); print(m["merge_onto"]("base", git=lambda *a: subprocess.CompletedProcess(a, 128, "", "fatal"))); print(m["_master_moved"]("review", None))'
```

It prints `None` and `[]`. The fork-lookup and diff failures inside `_master_moved` otherwise raise `CANNOT RUN`.

**HIGH — The required sweep-growth gate refuses this branch.** The new mutation entries in [check-review-recorded.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-883-restored-bytes/scripts/mutations/check-review-recorded.json:1372) add predicted sweep cost without an allowance. `python3 scripts/check-sweep-growth.py --base 21cc64a0` exits 1: growth is 10.2 seconds, with zero allowance; the gate requests an 11-second ledger entry or an equivalent cost reduction.

Verification:

- `python3 scripts/check-review-recorded.py --base 21cc64a0` exits 1 because this branch has no recorded review round; it identifies the three guarded changed files. That refusal is expected before this review is recorded.
- Both requested self-tests pass **335/335**, under `python3` and `/usr/local/bin/python3.12`.
- In a scratch copy outside the repository, the unmodified suite was green. Removing `moved` from the candidate union made its named case red, **328/335**; removing the dirty-overlay `moved` guard made its named case red, **330/335**.
- Existing `diff_argv` callers retain the default `HEAD` endpoint. The new `to` argument is used by `_master_moved`.
- I found no separate false refusal for ordinary no-merge or multiple-merge histories.

## Loosening answers
LOOSENING-CHECK aaf31c45917d: not a loosening
LOOSENING-CHECK 310f0d015957: not a loosening
LOOSENING-CHECK 086521c531df: not a loosening
LOOSENING-CHECK c07b04ed90c7: not a loosening
LOOSENING-CHECK bf03d82db5f0: not a loosening
LOOSENING-CHECK 41f5df146e3d: not a loosening
LOOSENING-CHECK 0f42de057223: not a loosening
LOOSENING-CHECK 37c10fd441c2: not a loosening
LOOSENING-CHECK 91efcf007363: not a loosening
LOOSENING-CHECK b64b7c1c6f0a: not a loosening
LOOSENING-CHECK 1b0ee63dc27e: not a loosening
LOOSENING-CHECK c699425e03de: not a loosening
LOOSENING-CHECK 0fb250c27424: not a loosening
LOOSENING-CHECK 33dc264f2c90: not a loosening
LOOSENING-CHECK dc1aae130f8d: not a loosening
LOOSENING-CHECK 817c64551d3b: not a loosening
LOOSENING-CHECK 8215ba5b60e7: not a loosening
LOOSENING-CHECK b1d917b48070: not a loosening
LOOSENING-CHECK a5a8bd115fd1: not a loosening
LOOSENING-CHECK 8121e685925e: not a loosening
VERDICT: NOT CONVERGED
