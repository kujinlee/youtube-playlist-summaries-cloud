Reviewed head: b7485eb95b5332917a65c9b705bfac6ef72ee1c7

# Round 3 — `fix-863-redesign` — Claude half (adversarial, run inline by the coordinator)

Subject `3b739554..b7485eb9`, the round-2 fold. It ran inline, not as a subagent, because the usage hook refuses new
agent spawns above 84.6% weekly usage (it read 86%). So this half is NOT independent of the author, and it
reviews the author's own fold. Weigh it accordingly.

## Findings

### MEDIUM — `reap_child`'s interrupt path can SIGKILL a pid it already reaped
`scripts/explainer-serve.py` `reap_child`. The round-2 fold added `except BaseException:` around the wait loop,
which sends SIGKILL to the pid and waits. It is justified as "the pid is our UNREAPED child". That is false for
one interleaving. Suppose `os.waitpid(pid, os.WNOHANG)` returns the reaped child, and the interrupt lands at the
bytecode boundary before `if done: return`. The `except` then signals a pid that is free, and that may already
belong to another process. This needs an interrupt in a one-instruction window plus a pid reuse, so it is not
reproduced live. It is constructed instead, by a recorder `os` whose `waitpid` reaps and then raises: on
`b7485eb9` the recorder sees SIGKILL after the reap.

**Caused by the previous round's fix.** The `except` path is code the round-2 fold added.

## Attempts that did not break it
- **`fork_claimed`'s mask in the child.** The child returns `(0, None)` through the same `finally`, so its mask
  is restored before it serves. The case's child sleeps and is killed by its parent, never left over.
- **A pending SIGINT after the claim.** It is delivered when the mask is restored, so `KeyboardInterrupt`
  rises from `fork_claimed` with the claim already written. `start` never reaches `after_fork`, but the claim
  is on disk, and `suite_servers()` ends that server in its `finally`. The case asserts the claim names the child
  and the child was alive until the probe ended it.
- **`ps` under a blocked SIGINT.** `process_stamp`'s `ps` inherits the blocked mask across exec. It runs to
  completion either way, and the stamp case still passes.
- **"unreadable" sweep entries.** `leak_reason` counts every `found != "gone"`, and "unreadable" is one of
  them, so a malformed claim fails the run.
- **No claims root (a shard run alone).** Kept claims go to a `mkdtemp` that nothing sweeps. But the shard's own
  last check still reports the live server, so the failure is loud, not silent.

## Commands run
- `python3 scripts/explainer-serve.py --self-test`: 498/498 on `b7485eb9`, and 499/499 with the fold
- the mutation runner on a scratch copy: CONTROL rc 0; row 253 (re-anchored) and the new row 256 RED
- `check-fixture-variation.py scripts/explainer-serve.py`: OK after a second `reap_child` call site (a plain
  exited child that the reap must leave ECHILD)

VERDICT: NOT CONVERGED
