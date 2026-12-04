# Round 2 — `serve-signed-stop` — coordinator — ✅ CONVERGED (Claude half)

```yaml
round: 2
fixes_nontrivial: false
subject: serve-signed-stop
halves:
  codex: skipped
  claude: ran
findings:
  - {id: L1, severity: Low, aim: deliverable, fix_induced: true, component: selftest-cleanup, disposition: filed}
  - {id: L2, severity: Low, aim: deliverable, fix_induced: true, component: stop-handshake, disposition: filed}
  - {id: L3, severity: Low, aim: deliverable, fix_induced: false, component: record-removal, disposition: filed}
```

REVIEW GAP: codex — alternation (rounds 2+ run one half; the Codex half ran round 1).

Claude: `docs/reviews/claude/serve-signed-stop-r2-claude.md`. It reports no finding above Low, so the round converges.
All three Lows are filed as backlog #797 rather than folded. None changes what a stop does, and none can stop a server
that should keep running.

- **L1:** the AST case that bans signalling a bare pid in cleanup catches only a literal `os.kill` inside a `finally`.
  It missed six other shapes the reviewer planted: an alias, `from os import kill`, a helper, `getattr`, `try/except*`,
  and a kill under `with suppress`. The two non-`finally` SIGKILLs left in the self-test (`:3638`, `:6771`) hit
  children the test started itself, not a pid found by `lsof` or by port.
- **L2:** when a stop gets no answer and the port is not released, two messages can be wrong. If a restart takes the
  port in that window, the line says "refused" for a stop that was accepted. The NO ANSWER line still ends with "may be
  older code / another program".
- **L3 (predates the branch, but the fold's delivery-doc wording now leads to it):** "re-run `--stop`" after a removal
  failure hits `forget()`'s unguarded unlink. The reviewer measured it: a `PermissionError` traceback and rc 1.

**The six REFUTE questions all held, tested on a live copy.** A wrong MAC, `{}`, a non-JSON body and a foreign `Origin`
were all refused, and the server kept running. A valid stop whose asker hung up before the answer still shut the server
down and removed its record. Two of the six new mutations, applied by hand, each went red on only their named case
(431/432).

**XH2, timing:** 124 s and 123 s for 432/432. That is 3–4 s over `SUITE_TIMEOUT = 120` on this machine under load, and
master took 128 s in round 1. The headroom note goes on row 748 as round 1 said. The branch does not change the timeout.

**The decision-log bet held:** round 2 found no High.
