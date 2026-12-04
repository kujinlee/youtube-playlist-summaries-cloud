Reviewed head: 92c8bfb263cfc54df1bb1556c038527a65048ddc

# serve-signed-stop — adversarial review, round 1 (Claude half)

Backlog #748. Range `origin/master..HEAD` (a677ed23, 92c8bfb2). Every live experiment ran in a `git archive HEAD`
copy under `mktemp -d`, on an ephemeral port (asserted not 7391/7395/7493), with `EXPLAINER_SERVE_ROOT`, `HOME` and
`EXPLAINER_SERVE_COPY` all pointed into a fresh temp dir: the state dir is `ROOT` (`scripts/explainer-serve.py:155`,
from `EXPLAINER_SERVE_ROOT`, else `~/explainers`), so the copy could not read the real records. Nothing in the
worktree was edited except this file and its verdict.

## Findings

### M1 (Medium) — the new record-write-failure cleanup can only ever SIGKILL a recycled pid

`scripts/explainer-serve.py:7556-7560` (`_record_write_fails`, `finally`):

```python
forked = re.search(r"forked pid (\d+)", locals().get("out") or "")
if forked and pid_alive(int(forked.group(1))):
    os.kill(int(forked.group(1)), signal.SIGKILL)
```

The comment says this touches "the one OUR start named as its own fork, and only while it lives". But the pid is
read from the output of a `--start` CLI process that has already EXITED, and that process's `after_fork` always calls
`reap_child(pid)` (`:3190`) before printing the FAIL line: `reap_child` SIGTERMs, `waitpid`s, and SIGKILL +
`waitpid`s if needed (`:3199-3216`). So by the time this `finally` runs, the forked child is dead AND reaped; its pid
is free for the OS to hand out. `pid_alive(...)` true therefore means exactly one thing — the pid was recycled to an
unrelated process — and the line SIGKILLs it. It is the same class backlog #748 M was filed for (a cleanup signalling
a pid whose identity is stale), newly written in this branch. Probability is small (reuse inside ~0.3 s), but there
is no state in which the kill hits our own server. Fix: delete the kill; the case already asserts the child is gone
(`gone`), so a surviving child is a red case, not something cleanup should silently kill.

### L1 (Low) — delivery doc: the `kill <pid>` hint is narrower than "when one program holds the port"

`.agents/skills/shared/explainer-delivery.md:293-296` says a refused `--stop` is exit 3 "with the same `kill <pid>`
hint when one program holds the port". The code (`scripts/explainer-serve.py:3262-3264`) offers it only when
`listening_pids(PORT) == {pid}` — the RECORDED pid is the sole listener — and the restart branch (`:3255-3258`) never
prints it. One foreign program holding the port with a different pid gets no hint from `--stop` (it does from
`start`/`status`, via `holder_phrase`). Fix the wording: "with a `kill <pid>` hint when the OS names the recorded pid
as the port's only listener".

### L2 (Low) — the newly documented meaning of start's "ANOTHER program holds the port" line is not always true

The doc (`explainer-delivery.md:298-300`) now tells the caller this line means "the port was taken". In `after_fork`
(`:3188-3194`), `held = port_busy(HOST, PORT)` is evaluated BEFORE `reap_child(pid)`, so when our OWN child bound the
port but did not answer `/__whoami` with a valid proof within `AFTER_FORK_WAIT` (2 s — e.g. a loaded machine), `held`
is true and the line says "ANOTHER program holds the port, and it was left alone" while the program holding it was
our child, which was then killed. Pre-existing code (same lines on origin/master), but this branch is the first to
give the line a documented meaning. Fix: measure `held` after the reap, or word the line "the port was held when the
wait ended".

### L3 (Low) — an accepted stop whose ack does not arrive reads as "not proven ours"

`request_stop` (`:1580-1592`) returns "refused" for no answer at all, and `stop()` then prints (`:3265-3268`) that the
pid "did not accept a stop signed with this root's token — it may be an explainer-serve started by code older than
`/__stop`, or another program — so it is NOT proven ours". Two ways the server DID accept: (a) the reply took longer
than the 3 s client timeout — the server still shuts down after `--stop` exited 3; (b) `self._send` of the ack raised
(client gone) in `_stop` (`:3077-3079`) — the nonce is spent, no shutdown thread starts, the server keeps running.
Both outcomes are safe (no signal, re-running `--stop` works), but the message misattributes them. Fix: distinguish
"no answer" from "refused (403/409)" in `request_stop` and say "no answer within 3 s — re-run `--stop`" for the first.

### Info — self-test duration vs the harness's 120 s control budget (question 7)

Measured locally, same machine, load average ~4.2: HEAD `--self-test` 139 s (427/427); origin/master in a
`git archive` copy 128 s (416/416). So this branch adds ~11 s (+8.6%, 11 cases), and master ALREADY exceeds
`SUITE_TIMEOUT = 120` (`scripts/check-plan-code.py:114`, the flat bound every control run gets, `control_parts`
`:445`) on this machine — the builder's local control timeout is not caused by this branch. Whether CI's control fits
is NOT measured here (no CI timing read; the sweep-growth row prices it at 85 s/mutation, which would leave ~25 s
headroom after this growth). Not a finding against the branch; recorded because the headroom is shrinking.

## What was checked and held

1. **Replay.** Live, on the copy: a valid captured `POST /__stop` stopped its server (200, ack carries neither the
   word `token` nor the token); replayed to the same server after it exited → connection refused; replayed to a
   RESTARTED server on the same root and port → 403, that server kept running (`--status` 0); replayed to a server
   on a DIFFERENT root on the same port → 403. A `whoami` proof sent as a stop MAC → 403 (purpose prefix, `_mac`
   `:1518-1522`). A MAC bound to another root → 403. Single-use within one server: `accept_stop` spends the nonce
   under `_STOP_LOCK` (`:1574-1577`); the hand-applied manifest mutation "#748 a stop nonce is not single-use" goes
   red on its named case (rc 1, 425/427, both `accept_stop` replay cases FAIL). Nonce store: only nonces with a VALID
   MAC are added, and the first one shuts the server down, so it is bounded by the token holder.
2. **Malformed bodies** (live): bad JSON 400, JSON array 400, `{}` 403, non-hex MAC 403, short MAC 403, non-ASCII MAC
   403, integer MAC 403, upper-case nonce 403, nonce with a trailing newline 403 (`_NONCE_RE.fullmatch`), 70 KB body
   413, `Content-Length: -5` 413, valid MAC with a foreign `Origin` 403. Timing: `macs_equal` short-circuits only on
   type and ASCII-ness of the attacker's own input, then `hmac.compare_digest`; a length mismatch leaks only length.
3. **`os.kill` from `--stop`.** `stop()` (`:3223-3270`) calls `read_identity`, `pid_alive` (signal 0),
   `request_stop`, `forget`, `listening_pids`, `pid_command` — no signal. `reap_child` has ONE caller, `after_fork`
   (`:3190`), reached only from `start()`. The remaining `os.kill`/`killpg` sites are `pid_alive`, `_signal_group`
   (Refresh runner group), and self-test code.
4. **Token exposure.** Token file and pidfile mode 0600 (live), created 0600 by `mkstemp` before `os.replace` (no
   mode race). `/__whoami` body does not contain the token (live); `.serve.log` does not contain it; it is not in argv
   or env (a module global set before `fork`); `.gitignore:181` ignores `.serve.*.token`.
5. **Shutdown.** The ack is written (unbuffered `wfile`) before the shutdown thread starts; `serve_forever` returns,
   `forget_own` (never raises) removes only records carrying this start's token, then `server_close` and `os._exit(0)`.
   Live: records gone after the stop. A refused stop removes a record only through `forget`, which requires the pid
   dead (`:3245-3247`); a restarted server's records are kept (the F1 branch).
6. **Exit codes of the stop path:** 0 "not running", 0 "stopped pid N", 1 FAIL (accepted, still holds port/record,
   names `.serve.log`), 3 restart, 3 not proven. All five match the delivery doc apart from L1's hint wording.
7. **Self-test cleanups.** Every server cleanup now goes through `stop_by_record`; `lsof` is used only for messages and
   cases. Remaining signals: M1; `_no_runner_get_root` (`:3339-3341`, pre-existing, unchanged) SIGKILLs a
   pidfile-read pid if alive after `--stop` — same stale-pid shape but not lsof/port, and not introduced here; Popen
   handles' own `.kill()` (safe: Popen tracks reaping).
8. **Mutations.** All 191 manifest anchors resolve exactly once at HEAD (scripted check). One new mutation run by hand
   (above). The rest are the builder's hand runs, not re-verified here.

## rc table

| Command | rc | Result |
|---|---|---|
| `explainer-serve.py --self-test` (worktree, HEAD) | 0 | 427/427, 139 s |
| `explainer-serve.py --self-test` (origin/master archive copy) | 0 | 416/416, 128 s |
| `check-selftest-counts.py --only scripts/explainer-serve.py` | 0 | 1 of 99 pinned suites verified (scope --only): explainer-serve.py |
| `check-explainer-delivery.py` | 0 | 1 shared description, 1 skill cites it, 0 restatements |
| `check-shipping-sets.py --map docs/marketplace/components.json` | 0 | 0 gaps |
| live replay/malformed-body experiment (archive copy, ephemeral port) | 0 | as in "checked and held" 1-2, 4-5 |
| mutation "#748 a stop nonce is not single-use", hand-applied | 1 | 425/427, its named case FAILs |
| manifest anchors resolve once (191 entries) | 0 | 0 unresolved |

## NOT RUN

- The full mutation sweep and the `check-plan-code.py --mutate` harness (by design; CI runs it). Only one of the six
  new mutations was applied by hand here.
- CI timing of the explainer-serve control run (no CI log read) — the 120 s headroom question is answered for this
  machine only.
- `check-sweep-growth.py`, `check-docs.py`, `gen-backlog-page --self-test`, integration/e2e suites.
- No experiment touched ports 7391, 7395 or 7493.

VERDICT: NOT CONVERGED
