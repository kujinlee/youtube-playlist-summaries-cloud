# backlog #863 round 1 — coordinator

Subject: origin/master..46a8ba01 (1a1a2bdd code, 46a8ba01 backlog tick). Both halves ran concurrently on detached
worktrees at 46a8ba01. Both: **NOT CONVERGED**. Filed: `docs/reviews/codex/fix-863-serve-teardown-r1-codex.md`,
`docs/reviews/claude/fix-863-serve-teardown-r1-claude.md` (the coordinator added its `Reviewed head:` first line and the
closing `VERDICT:` line, which the brief's format omitted; both restate the reviewer's own first-line verdict).

## Decisions (every finding is ACCEPTED; one fold)

| # | Finding (halves) | Severity | Fix to make |
|---|---|---|---|
| F1 | Ownership is inferred: a start "claims" any session leader found by the record's pid or a port listener whose command CONTAINS the script path (codex R1-1 BLOCKER; claude R1-1 MEDIUM; both reproduced a kill of a process the helper did not start) | BLOCKER | Track only identities this start CREATED: the pid the start command itself reports/spawned (Popen child, or the pid in a record carrying the token THIS start wrote), never a port listener or a substring match. A refused start claims nothing. A case: a foreign session leader on the port / in the record with a matching path is NOT tracked and NOT signalled |
| F2 | An unstampable server (ps fails/times out/no stamp) is silently dropped: no signed stop, no group kill, invisible to the leak check (codex R1-2 HIGH; claude R1-3 LOW) | HIGH | Always send the signed stop to every tracked start; skip ONLY the group kill when no stamp; record the unstamped server as a failure the leak check reports |
| F3 | The leak check passes on missing/unreadable/malformed/empty ledger, and ledger-write errors are suppressed (codex R1-3 HIGH; claude R1-2 MEDIUM, reproduced: ledger path dropped from the shard env, leak stays alive, case green) | HIGH | Missing/unreadable/malformed ledger = FAIL; each shard reports how many servers it registered and the parent's ledger count must match; ledger-write failure is visible. Add mutation rows: drop the ledger path from the shard env; suppress the ledger write — each red on the leak case |
| F4 | Non-sharded mode's final case detects a leak but does not end it (codex R1-4) | MEDIUM | One shared final check + reap for both modes |
| F5 | Stand-in helpers: `Popen` then `stdout.readline()` before the handle reaches the caller's `finally` (codex R1-5) | MEDIUM | Kill and wait the child in a local handler before re-raising |

Held up (both halves ran it): every start site is on the helper; a raise after a start leaves nothing; the leak case goes red
and reaps on a one-site break; 233 manifest rows = the pin; the new rows go red on their named cases; no measurable slowdown.

Round 2: ONE half (alternation), after the subject's decision-log row.
