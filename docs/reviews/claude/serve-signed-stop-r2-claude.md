Reviewed head: 783728588c8ab0697fa87ebb43e1fc8447dfc0e3

# serve-signed-stop — adversarial review, round 2 (Claude half)

Backlog #748. Subject: the round-1 fold, 78372858 (`scripts/explainer-serve.py`, the delivery doc, the manifest).
Codex is skipped this round (alternation). Every live experiment ran in a `git archive HEAD` copy under a fresh
`mktemp -d` in the scratchpad. The state dir is `ROOT` (`scripts/explainer-serve.py:155`, from
`EXPLAINER_SERVE_ROOT`, else `~/explainers`). `EXPLAINER_SERVE_ROOT`, `HOME` and `EXPLAINER_SERVE_COPY` all pointed
into that temp dir. Ports were ephemeral (53749, 53761), checked against 7391/7395/7396/7493 before use. Nothing in the
worktree was edited except this file and its verdict.

## Findings

### L1 (Low, fix_induced: true) — the XH1/CM1 AST case checks a narrower shape than the fold claims

`scripts/explainer-serve.py:7695-7712` (`_finally_signals`). The case matches only a literal `os.kill(...)` or
`os.killpg(...)` call inside the `finalbody` of an `ast.Try`. I fed it six plants. It found NONE of them:

| plant | hits |
|---|---|
| `k = os.kill` … `finally: k(1, 9)` | [] |
| `from os import kill` … `finally: kill(1, 9)` | [] |
| `finally: cleanup(1)` where `cleanup` calls `os.kill` | [] |
| `finally: getattr(os, "kill")(1, 9)` | [] |
| `try … except* … finally: os.kill(1, 9)` (`ast.TryStar`, 3.11+) | [] |
| `with contextlib.suppress(OSError): os.kill(pid, 9)` (cleanup outside a `finally`) | [] |

Two self-test cleanups outside a `finally` still SIGKILL a pid that was read back from a file:
- `_stop_kill`, at `:3638-3642`
- `_escaped_timeout`, at `:6771-6786`

Both pids belong to children the test itself spawned. Neither was found by lsof or by port, and neither is recycled
in practice, because the kill runs within seconds while the child is still alive. So no live defect exists today.
The commit message and the case name still say "no cleanup signals a bare pid", but what the case actually checks is
"no literal `os.kill` call inside a `finally`". It guards the exact pre-fold shape and the XH1/CM1 mutation, and
nothing more. Fix: word the case and the claim to match what is checked, or widen the detector to catch aliases and
`ast.TryStar`. Not a blocker.

### L2 (Low, fix_induced: true) — after the lost-answer branch falls through, two messages can misname what happened

`stop()` at `:3293-3330`. When the outcome is "no answer" and `_released` returns False:
- (a) **Restart race.** A lost-ack stop shuts the server down, and a new start rebinds the same port inside the
  wait. The record then differs, so the restart branch (`:3312-3315`) prints "the stop signed for pid X was
  refused". It was accepted.
- (b) **Wrong closing sentence.** In the NOT STOPPED line, the new NO ANSWER `why` (`:3320-3323`) is followed by the
  old closing sentence "it may be an explainer-serve started by code older than `/__stop`, or another program — so
  it is NOT proven ours". For a server that is merely slow, the correct advice is the `why`'s own "re-run `--stop`".

Both paths send no signal and remove no record from a live pid, and both exit 3, so they are safe. Only the wording
is wrong.

### L3 (Low, fix_induced: false; the doc now routes into it) — "Re-run `--stop`" after an XM2 failure raises a traceback

The fold's doc line (`.agents/skills/shared/explainer-delivery.md`, "Exit 1 after `--stop`… a server that could not
remove its own record says why. Re-run `--stop`.") sends the reader back to `--stop`. On the re-run the pid is dead,
so `stop()` calls `forget(ROOT, PORT, pid)` (`:1768-1782`), whose `unlink`s are not guarded.

Measured on the copy: a record for a dead pid in a `chmod 500` root makes `--stop` exit 1 with an uncaught
`PermissionError` traceback, and the files stay. It is loud, not silent, and it needs an unwritable state dir.
`forget` is unchanged by this branch, but the fold's new wording now points a reader into this path. Fix:
`forget` should report the failure the way `forget_own` now does, or the doc should say to remove the files by hand,
as the child's FAIL line already does.

### Info — XH2: self-test wall time against the harness's 120 s control budget (measured twice)

| run | load avg (1/5/15 min) before | result | wall time |
|---|---|---|---|
| 1 | 6.12 / 8.33 / 7.63 | 432/432 passed | 124 s |
| 2 | 3.43 / 6.59 / 7.04 | 432/432 passed | 123 s |

Both runs exceed `SUITE_TIMEOUT = 120` (`scripts/check-plan-code.py:114`), which is the flat bound for the
control run. The headroom on this machine is −3 to −4 s, even at load ~3. r1 measured master at 128 s and the r1 head
at 139 s, both under load ~4.2. That r1 head had 427 cases, and this fold adds 5 more, so the fold's own increase is
small and the excess predates it. I agree with the coordinator's rejection of XH2 as a finding against this branch.
I did not read a CI timing, so CI headroom is NOT measured here. On this machine a local `--mutate` control can time
out, and that is a CANNOT RUN, not a pass. Backlog row 748's headroom note should carry these numbers.

## REFUTE questions — what was checked and held

1. **The `finally` cannot be reached by an unauthenticated or malformed stop.** `_stop` (`:3108-3124`) returns
   403/409 before the `try`. `do_POST` (`:3126-3148`) returns 404, 403 (cross-site), 400 (length or JSON) or 413
   before it calls `_stop`. The `finally` wraps only the `_send` of the 200, after `accept_stop` returned "ok", which
   requires a MAC under this start's token and an unspent nonce. `stop_ack` is computed outside the `try` from a
   nonce that was already checked against the regex, so it cannot raise.
   - Live, on the copy: a valid-shape nonce with a wrong MAC gave 403, `{}` gave 403, non-JSON gave 400, and a
     foreign `Origin` gave 403. After all four, `--status` said "yes (ours)", and `--stop` then stopped it (rc 0).
   - Live, lost ack: I sent a correctly signed stop and closed the socket with an RST (`SO_LINGER` 0) without
     reading. The server logged `BrokenPipeError` and then "stopped on a signed /__stop". The port was free and the
     record was gone within 1.5 s, and `--stop` afterwards said "not running" (rc 0).
2. **"no answer" cannot turn a refusal into success.**
   - `request_stop` (`:1583-1604`) returns "no answer" only when no `HTTP/` status line arrived. Any 403, 409 or 404
     carries one and returns "refused".
   - Even "no answer" reads as stopped only after `_released` (`:3267-3274`) sees BOTH the port free AND the record
     no longer equal to `ident`. A live server holds its port, so a live unstopped server can never satisfy that.
   - The wait is bounded: there is a `STOP_WAIT` deadline check each iteration, `port_busy` has a 0.4 s timeout, and
     the file read is bounded.
   - A restart on the same port keeps `port_busy` true, so the wait ends False and the restart branch runs (see L2(a)
     for its wording).
3. **forget_own's failure path is reachable, and its codes agree with the doc.** The chmod case reaches it, and the
   hand-applied XM2 mutations are named in the manifest. The child calls `finish_stopped`, then `os._exit(1)`, and
   its FAIL line goes to `.serve.log` (stdout was dup2'd there, `:1457-1461`).

   Every `return` on `stop()`'s path:

   | return | when |
   |---|---|
   | 0 | not running |
   | 0 | stopped (acked, or no answer + released) |
   | 1 | FAIL (acked, not released) |
   | `RC_NOT_OURS` (3) | restart |
   | `RC_NOT_OURS` (3) | NOT STOPPED (refused, NO ANSWER or no token) |

   `start()` ends with `os._exit(code)`, where `code` is 0 or 1. `after_fork` returns 1 and appends the removal
   failure to its FAIL line. All of these match the delivery doc. The exception is L3's re-run.
4. **No self-test cleanup signals a pid it got from lsof or the port.** `_no_runner_get_root` and
   `_record_write_fails` now use only `stop_by_record`. The alias and other shapes are in L1.
5. **No round-1 property regressed.**
   - Replay and single-use nonces: `accept_stop` is unchanged.
   - The token is never served: `whoami_body` is unchanged, and the live 200 path works.
   - `--stop` sends no `os.kill`: `stop()` calls only `read_identity`, `pid_alive`, `request_stop`, `_released`
     (which calls `port_busy` and `read_identity`), `forget`, `listening_pids` and `pid_command`. The B3/B1 cases
     with `os.kill` spied on pass, and so does the new CL3 case (`sent == []`).
   - `_http_json` behaves as before over the new `_http_exchange`. The listener-identity cases pass.
6. **Mutations.**
   - The manifest has 197 entries, and every anchor resolves exactly once at HEAD (scripted check).
   - Two of the six new mutations were applied by hand in archive copies, and the full self-test was run on each.
     Each went red on exactly the case it names, and on nothing else:
     - "#748 r1 XM1 the Handler shuts down only when its ack was written": rc 1, 431/432, the only FAIL is
       "#748 r1 XM1: a valid stop whose ack cannot be written…".
     - "#748 r1 CL3 --stop treats a lost answer as not ours": rc 1, 431/432, the only FAIL is
       "#748 r1 CL3: --stop whose answer was LOST…".
   - The XH1/CM1 mutation plants `os.kill` inside an `if False:` inside the `finally`. It proves the detector reads
     the `finally` body. It does not prove any of the shapes in L1.

## rc table

| Command | rc | Result |
|---|---|---|
| `explainer-serve.py --self-test` (worktree, run 1) | 0 | 432/432, 124 s |
| `explainer-serve.py --self-test` (worktree, run 2) | 0 | 432/432, 123 s |
| `check-selftest-counts.py --only scripts/explainer-serve.py` | 0 | 1 of 99 pinned suites verified (scope --only) |
| `check-explainer-delivery.py` | 0 | 1 shared description, 1 skill cites it, 0 restatements |
| `check-shipping-sets.py --map docs/marketplace/components.json` | 0 | 0 gaps |
| `check-guard-coverage.py` | 0 | every SEQUENCE guard reconciles and is mutation-covered |
| mutation "#748 r1 XM1 …", hand-applied (archive copy) | 1 | 431/432, only its named case FAILs |
| mutation "#748 r1 CL3 --stop treats a lost answer …", hand-applied | 1 | 431/432, only its named case FAILs |
| manifest anchors resolve once (197 entries) | 0 | 0 unresolved |
| live: RST-hangup signed stop (copy, port 53749) | 0 | server stopped, record gone, `--stop` "not running" |
| live: wrong MAC / `{}` / non-JSON / foreign Origin | — | 403 / 403 / 400 / 403, server kept running |
| live: `--stop` on an unremovable record of a dead pid (port 53761) | 1 | traceback (`PermissionError`), L3 |
| `_finally_signals` on 6 plants | — | 0 of 6 found, L1 |

## NOT RUN

- The full mutation sweep and `check-plan-code.py --mutate` (not run, by design). Four of the six new mutations
  (CL3 request_stop, both XM2, XH1/CM1) were not applied by hand. I only checked that their anchors resolve.
- CI timing of the explainer-serve control run. Headroom is measured for this machine only.
- `check-sweep-growth.py`, `check-docs.py`, `check-review-rounds.py`, integration/e2e suites.
- No experiment touched ports 7391, 7395, 7396 or 7493.

VERDICT: CONVERGED
