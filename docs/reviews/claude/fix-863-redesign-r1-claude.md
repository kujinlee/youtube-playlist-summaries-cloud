Reviewed head: d39d9561f25d8414494193763ac33555388934e7

# Round 1 — `fix-863-redesign` — Claude half (adversarial, run inline by the coordinator)

Run inline, not by a subagent: the usage hook refuses new agent spawns above 84.6% weekly usage (it read 86%).
So this half is NOT independent of the author. Weigh the Codex half (`fix-863-redesign-r1-codex`) above it.

## Findings

### LOW — the start stamp has one-second resolution
`scripts/explainer-serve.py` `process_stamp`: the stamp is `ps -o lstart=,args=`, and `lstart` is to the second.
Suppose a server dies and its pid is reused within the same second by a process with identical argv (another fork
of the same self-test process). `observe` would then read that process as "alive", and `end_group` would signal its
group. That needs the pid space to wrap within one second, so it was not constructed here. Not folded.

## Attempts that did not break it
- **Signalling something that is not the server.** `end_group` sends `os.killpg(server.pid, sig)` only directly
  after an observation that said "alive" (same pid AND same stamp). A group id is the pid of the leader that created
  it, and a pid is not reused while a group with that id exists. So the signal reaches the server's own group or
  nothing. A server that has not yet run `setsid` gets ESRCH (suppressed), then reads "alive" to the end, and
  `leak_reason` reports it rather than passing. "unknown" (a live pid `ps` cannot stamp) is never signalled.
- **Escaping the finally between fork and claim.** The parent's first act after `os.fork()` is
  `process_stamp(pid)`, which catches every exception and returns "". It then calls `write_claim`, which returns the
  OSError text instead of raising. On either failure the parent reaps the child (`reap_child`, which never raises)
  and returns 1. No path leaves a forked child unclaimed and unreaped.
- **Suite PASS while a server is alive.** `shard_leak_reason` fails on a shard with no summary line, one with an
  unparsable summary or a summary missing `"leak"`, and any non-null leak. A killed shard (it ignored SIGINT past
  the grace period) leaves its servers alive. That is the stated BOUND B2 in `end_shards`, and the run reports
  CANNOT RUN, so it is loud, not silent.
- **Starts that bypass tracking.** Every self-test start found (`_as_script(..., "start")` at the three sites)
  goes through `suite_servers()`'s `start`. Measured: `pgrep -fl explainer-serve | wc -l` was 490 before and after
  each of three full runs. Every one of those processes started Nov 30–Dec 7 from older tmp copies. This
  branch's runs added none.
- **Mutation rows.** I applied each of the 21 changed rows (228–237, 239–249) and the re-anchored row 196 to a copy
  outside the tree. Each turned its named case red, and the unmutated control passed 493/493. The new `observe`
  case was checked the same way: with `observe` mutated to always say "alive", it went red along with the existing
  end_group case.

## Commands run
- `python3 scripts/explainer-serve.py --self-test` ×3: 493/493 each; the explainer-serve process count was unchanged
- the mutation runner on a scratch copy: CONTROL rc 0; rows 196 and 228–249 (except kept row 238) RED
- `check-fixture-variation.py scripts/explainer-serve.py`: OK (after varying `observe.server` and
  `write_claim.path`)
- `check-sweep-growth.py --base origin/master`: OK; `check-reference-namespace.py`: OK; `check-docs.py`: OK;
  `check-ratchet-contract.py`: OK; `check-selftest-counts.py --only explainer-serve.py`: verified (493)

VERDICT: CONVERGED
