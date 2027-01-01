<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX4-1 — Major — drip deadline case, [explainer-serve.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1127/scripts/explainer-serve.py:9881)**

**Claims C and E:** The case detects a probe whose total wait exceeds its deadline, and backlog #906 says a longer limit is still seen.

The case checks that the individual socket limits are within the original timeout and decrease. Those facts do not establish that the *total* deadline is correct. In a scratch copy, I lengthened the deadline by 1.5 and scaled the individual socket limits down by the same factor. The drip case passed, while a separate one-second probe took 1.413 seconds.

The scratch trial changed the selected case and probe as follows:

```python
s = s.replace(
    'selected = _shard_of(list(enumerate(cases)), shard)',
    'selected = [(i, c) for i, c in enumerate(cases) if '
    '"#631 r1 X8 listener_identity: a drip-feeding" in c[0]]',
)
s = s.replace(
    'deadline = time.monotonic() + timeout\n    try:\n        with socket.create_connection',
    'deadline = time.monotonic() + timeout * 1.5\n    try:\n        with socket.create_connection',
    1,
)
s = s.replace(
    's.settimeout(max(deadline - time.monotonic(), 0.01))\n            s.sendall',
    's.settimeout(max((deadline - time.monotonic()) / 1.5, 0.01))\n            s.sendall',
    1,
)
s = s.replace(
    's.settimeout(remaining)\n                chunk = s.recv',
    's.settimeout(remaining / 1.5)\n                chunk = s.recv',
    1,
)
```

Running the selected case and timing the altered probe produced:

```text
$ python3 scripts/explainer-serve.py --suite-shard 0/1
  ok     #631 r1 X8 listener_identity: a drip-feeding listener is NO answer within the deadline, in headers and in body

$ python3 <scratch timing probe>
timeout=1.0 result=None elapsed=1.413
```

**Smallest fix:** Drive the deadline with an injected clock and assert that the probe stops once the original total budget is spent. Keep the connection-count assertion.

## Held

- **A:** A line-multiset comparison found no parent-added lines absent from the join in `docs/backlog.md`, `scripts/goal-tree.py`, `scripts/gen-features-page.py`, `scripts/check-explain-waves.py`, or `scripts/sweep-growth.jsonl`. This is narrower than verifying the meaning of every resolution.
- **C:** Changing only `deadline = … + timeout` to `deadline = … + timeout * 1.5` made the selected case red: its recorded limit exceeded the requested timeout. CX4-1 shows that this does not hold for every longer total wait.
- **F:** The two watchdog lines answered below retain the `CannotRun` path and its exit 2.

## Not checked

- **A:** I did not complete the parent-addition audit for every file under `scripts/mutations/`, or independently validate every named backlog result and `W3_SUITE_LISTS` entry.
- **B:** I did not run the payload corruption, truncation, and omission trials. The NUL case refers to the literal `-t 2 payload`, but I did not establish by trial whether it holds the hook’s two-second limit.
- **C:** I did not run the two-connection mutation or establish the slow-machine claim.
- **D:** I did not complete the filesystem-state matrix on either Python version or through `goal-tree.py`.
- **E:** Apart from CX4-1, I did not validate every named Result sentence or the clock guard’s docstring.
- **F:** I did not establish answers for the remaining flagged IDs. Their missing answers leave the merge gate on HOLD; they must not be treated as “not a loosening.”

The scratch directory was deleted and `git status --short` produced no output. The scratch sweep-growth check could not run because that copy had no `origin/master`.

## Loosening answers
LOOSENING-CHECK 62abfec5391e: not a loosening
LOOSENING-CHECK 0189b5001933: not a loosening

VERDICT: NOT CONVERGED
