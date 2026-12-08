Reviewed head: 0c50ed7470372b72af151083d19359c9e963dcba

# Architecture review (Phase 6) — the explainer-serve self-test's server teardown (backlog #863)

Convened 2026-12-07 on THRASHING by `docs/reviews/coordinator/fix-863-serve-teardown-r3-coordinator.md`. Subject:
branch `fix-863-serve-teardown` at the head above (code identical to the round-3 reviewed head `79e51ccb`; the later
commit adds review records only). Component, all in `scripts/explainer-serve.py`: `suite_servers()`, the claim
(`CLAIM_ENV`, `_CLAIM_TLS`, `claim_path`, `claim_env`, `write_claim`, `read_claim`, `drop_claim`), `start()`'s
post-fork claim write, `stop_started` / `stop_identity`, `tracked_state` / `tracked_alive`, `leaked_servers`,
`end_tracked`, `track_server`, `settle_leaks`, `ledger_entries`, `shard_server_count`, `_leak_check`,
`_final_leak_case`, and the self-test cases tagged backlog #863. No code is changed by this review. `CONTEXT.md` and
`docs/adr/` were read: no ADR decides this component, and none is reopened. ADR-0014 (a guard's world is a parameter)
is followed by the seam recommended in section c. Every edit and run was made on `git archive` copies under the
session scratchpad (`.../scratchpad/p6-863/`), never in the repository.

## Verdict — REDESIGN, a small one: finish two moves the folds each made halfway

1. **It is thrashing, and it has two roots.** (i) What the suite knows about a server it started was assembled from
   several LATER reads. Each fold moved one more field to the fork: round 1 the pid, round 2 the token. The stamp is
   still read later. (ii) Liveness grew from two states to three, but every caller still consumes a boolean
   (`tracked_alive`), so each new state needed a second read to be reported.
2. **A third root is structural:** the verdict is computed in a different process from the facts (the ledger), so
   the channel between them needed its own evidence rules.
3. **The redesign has fewer parts.** 19 functions, 2 environment variables and 2 module registries today become 14
   functions, 1 environment variable and 1 registry. It closes findings R3-1, R3-2 and R3-3 by construction and
   R3-4 as a stated bound. The core was prototyped outside the repository and run against real servers (E6).
4. **One new finding from this review (P6-1):** an interrupted suite leaves servers alive today, ledger or not (E4).

## a. The defect classes behind three rounds

Finding names are those of the round documents (`docs/reviews/{claude,codex}/fix-863-serve-teardown-r*-*.md`).

| Class | What it is | Instances |
|---|---|---|
| **A. Identity observed after the fact** | A field that says WHICH process the start made is read from the world after the start (a port listener, a command line, the record, `ps`), where another writer or another process can stand | Claude R1-1 and Codex R1-1 (listener, command-line substring); R2-1 (a changed record); R2-2 (a record not yet written); R3-3 (the stamp, read after the whole launch) |
| **B. A three-state fact consumed as a boolean, re-read per decision** | "alive / gone / cannot say" is collapsed to yes or no, and each decision reads `ps` again. Two decisions then disagree about one server, or "cannot say" lands in whichever boolean the caller chose | Codex R1-2 and Claude R1-3 (unstamped is dropped); R2-3 (a failed `ps` reads as gone); R3-1 (two reads build two lists, an entry falls between them) |
| **C. The verdict is in another process than the facts** | The last case reads a ledger the shards fill. A lost, empty or damaged channel reads as "nothing leaked" | Claude R1-2 and Codex R1-3 (missing or empty ledger passes); R2-4 (an undecodable line raises); the count cross-check and `shard_server_count` exist only to guard this channel |
| **D. A case forces its condition through a mechanism, not at the decision** | The refused-stop case made the stop fail by rewriting the record. When the fold stopped reading the record, the condition silently stopped holding and the case stayed green | R3-2 (manifest row 229 survives); latent in any case that corrupts state to steer a branch |
| **E. Two teardown sequences** | The block exit (`stop_started`) and the last check (`settle_leaks`) each classify, wait and end, in separate code | Codex R1-4 (one mode detected but did not end); R3-1 sits in the second copy |
| **F. A comment states a property the code does not have** | | R3-4 (`end_tracked`: the group "holds the runners"); R3-2's stale comment; the G1 decision text "stamped at once" (R3-3) |

Fix-induced findings map onto A, B and C only: each fold moved ONE instance. R1-1 to R2-1 to R3-3 is one field of the
identity at a time (class A). Unstamped, then unknown, then R3-1 is one state at a time (class B).

Two things that are NOT causes, measured: speed (50 `ps` calls in a whole run, 0.59 s in total, median 11.4 ms: E3),
and the claim itself (round 3's probes a and b held; nothing here reopens the G1 decision).

## b. Can a redesign remove each class?

| Change | Removes | Costs |
|---|---|---|
| **The claim carries the stamp.** `start()`'s parent runs `process_stamp(pid)` right after `os.fork()` and writes pid, token and stamp. A stamp it cannot take is handled like a claim it cannot write: reap the child, rc 1 | Class A entirely: no field of the identity is read later. The UNSTAMPED state disappears (every tracked server has a stamp), and with it `track_server`'s stamping, the unstamped branches and `drop_claim` (a claim naming a reaped child is harmless: its stamp can never match again) | One `ps` per claimed start, 11.0 to 14.6 ms measured (E5). Only when a claim is named, so the product's start is unchanged. A `ps` failure at a start is now a failed start (loud, nothing left running) instead of a tracked server nothing may signal |
| **Parent-side, not child-side.** The parent takes the stamp while it still holds the child unreaped | The pid cannot be reused in that window, so the stamp is certainly the child's. A child-side stamp would wait for the child to run and reopen R2-2 | none |
| **One observation per decision.** `observe(server)` is the only reader; every function returns the state it last observed and its caller branches on that value | Class B: an entry is in exactly one branch, because there is one value. The verdict becomes a PURE function over (found, left) pairs, testable by table with no process | The verdict wording changes. A transient `ps` failure at the last check is still red by the G3 decision; a gone pid costs no `ps` at all (`tracked_state` answers from `pid_alive` first, `scripts/explainer-serve.py:1764`) |
| **One teardown function.** `end_server(server, ask)` serves the block exit (`ask` = the signed stop) and the last check (`ask` = None) | Class E | none |
| **The refusal is injected.** `suite_servers(ask=...)`; the refused-stop case passes a function that answers "refused" | Class D for this case: its condition cannot be lost by a change in how identity is carried, and it asserts the answers it gave | One keyword parameter |
| **No ledger.** Each process runs the last check over its own registry; a shard reports the reason (or null) in its summary line; the suite's last case is a pure check over the summaries | Class C: `ledger_entries`, `shard_server_count`, `_leak_check`, `SUITE_LEDGER_ENV`, `_SUITE_LEDGER`, the count comparisons, and 8 mutation rows. The summary line already has "missing is not a pass" (`merge_shards`, `scripts/explainer-serve.py:5763`) | One case is lost: a shard that dies without unwinding while the suite survives. Its servers are no longer reaped (bound B2). The suite is still not green |
| **The registry is a parameter** of `suite_servers()` | `_scratch_registry` and its swap of two module globals | none |

The ledger covers less than its comment says. It is read only on the suite's normal path: `_leak_check` sits after the
`try/finally` in `_run_shards` (`scripts/explainer-serve.py:5873`), and that `finally` SIGKILLs the shards, which
defeats their own watchdog unwind. Measured (E4): SIGINT to the suite's parent 15 s into a run left 2 servers alive
and printed no leak case. That is finding P6-1, and it exists with or without the ledger.

## c. The recommended design

A tracked server is ONE immutable value made from the claim: `{pid, token, stamp, root, port}`.

| Function | Single responsibility |
|---|---|
| `process_stamp(pid)` | unchanged: what `ps` says, or "" |
| `write_claim` / `read_claim` | the claim is `pid`, `token`, `stamp` (one JSON line); written by `start()`'s parent right after the fork, O_EXCL |
| `claim_path` / `claim_env` | unchanged: how a start learns its claim path |
| `observe(server)` | ONE read: "alive", "gone" or "unknown". The only reader of `ps` for a tracked server |
| `await_gone(server, seconds)` | poll `observe` until "gone" or the deadline; return the LAST observation |
| `end_group(server)` | SIGTERM then SIGKILL to the group, each only directly after an observation that said "alive"; return the last observation |
| `end_server(server, ask)` | observe; if not gone, ask (when given), wait, then `end_group`; return `(found, left)` |
| `stop_identity` | unchanged: the signed stop. The default `ask` signs with the server value's token |
| `suite_servers(ask=signed stop, registry=the process's list)` | issue a claim per start, append the claimed server to the registry, and on every exit run `end_server(s, ask)` for each |
| `leak_reason(results)` | PURE: `(pid, found, left)` triples from the last check; None only when every `found` is "gone" |
| the last check (today's `_final_leak_case`) | `end_server(s, None)` over the registry, then `leak_reason`. Runs in every process that started servers |
| `shard_leak_reason(results)` | PURE: the suite's last case over the shard summaries; a missing field or a non-null reason fails |

Removed: `tracked_state`, `tracked_alive`, `leaked_servers`, `end_tracked`, `track_server`, `drop_claim`,
`stop_started`, `settle_leaks`, `ledger_entries`, `shard_server_count`, `_leak_check`, `SUITE_LEDGER_ENV`,
`_SUITE_LEDGER`, `_scratch_registry`.

Also recommended, each small:
- **P6-1:** in `_run_shards`' `finally`, send a live shard SIGINT and wait `SHARD_WATCHDOG_GRACE` before the kill, so
  an interrupted suite lets each shard's `suite_servers()` blocks unwind.
- **One CLI launcher.** Four sites build a child environment by hand and add `**claim_env()`
  (`scripts/explainer-serve.py:3755`, `:5191`, `:8245`, `:8491`). Route them through one helper (see bound B3).

| Invariant | The case that pins it | The mutation that turns it red |
|---|---|---|
| **I1** What is tracked is exactly what the fork made | kept: the round-1 F1 case, the round-2 G1 and G2 cases | kept: rows 241 and 243 |
| **I2** The identity is complete at the fork | NEW: a launch that starts AND stops its server still yields an entry with a non-empty stamp. NEW: a claimed start whose `ps` fails returns 1 with nothing running | "the stamp is taken after the launch"; "a start writes a claim with an empty stamp" |
| **I3** One observation per decision | NEW: `ps` fails on the FIRST read only, and the last check is red (E6 T2). NEW: `leak_reason` over all 9 (found, left) pairs passes only when found is "gone" (E6 T1) | "`leak_reason` ignores an unknown"; row 245's successor |
| **I4** A signal follows only an "alive" observation | kept: the `end_tracked` group case (a wrong stamp is spared), the G3 case (`ps` always fails: never signalled) | kept: rows 230, 232, 244 |
| **I5** The signed stop goes first, under the claimed token | kept: the G1 case with the group end swapped for a recorder (E6 T4) | kept: row 242 |
| **I6** A server that REFUSES the signed stop is ended by the group end | REWRITTEN: the refused-stop case injects `ask` answering "refused", asserts the answers were `["refused"]`, and that the server is gone (E6 T3) | row 229's successor: "`end_server` never calls `end_group`". Run on the prototype: the server stays alive and the case is red (E6 T3m) |
| **I7** The last check fails when a server is not gone on arrival, and ends it | kept: the leak case (row 228), the F4 case (row 237) | kept |
| **I8** A shard's verdict reaches the suite, or the suite is not green | NEW: `shard_leak_reason` by table: all null passes; a missing field fails; a reason fails | "skips a shard that gave no field"; "the shard omits the field" (red on the leak case) |

The refused-stop case CAN fail, and the reason is structural: with `ask` answering "refused" the server never
receives a signed stop, so nothing but the group end can end it. Its companion is I5's case, where the group end is a
recorder and only the signed stop can end the server. Each case removes the other path.

## d. What this closes

| Finding | Status under the design | Evidence |
|---|---|---|
| R3-1 (HIGH) | CLOSED by construction: the verdict has no reads, and each server yields one `found` | E1 reproduces it on the head; E6 T2 and T1 on the prototype |
| R3-2 (HIGH) | CLOSED: the refusal is injected at the decision; row 229's successor is red | E2 shows row 229 surviving on the head; E6 T3 and T3m |
| R3-3 (LOW) | CLOSED by construction: the stamp is taken by the parent while it holds the child | E5: the at-fork stamp equals the server's stamp later, 3 of 3 runs |
| R3-4 (LOW) | The docstring is corrected in `end_group`; the property stays a bound (B4) | `run_in_group`, `scripts/explainer-serve.py:265` (`start_new_session=True`) |
| P6-1 (new, MEDIUM) | CLOSED by the SIGINT-then-wait in `_run_shards`' `finally`; not prototyped | E4 |

Still open, stated as bounds:
- **B1** (existing): a start whose parent dies between the fork and the claim leaves a child nothing claims.
- **B2:** a shard that ends without unwinding (SIGKILL, a crash, the watchdog's hard exit after
  `SHARD_WATCHDOG_GRACE`) leaves its servers alive and unreaped. The suite is not green (`merge_shards`: no summary
  is CANNOT RUN). Today's ledger reaps that case only when the suite's parent survives to its normal end. If the
  owner wants that case kept, keep the ledger as a REAP LIST ONLY: the parent ends what it lists and it never feeds
  the verdict, so a damaged ledger cannot make a run green. That keeps about 25 lines and no evidence rules.
- **B3:** a launch that runs the CLI without the claim path starts a server nothing tracks, and it reads exactly like
  a refused start (E7). One launcher reduces this to one site; it does not remove it.
- **B4:** a runner the server started through `run_in_group` has its own session; neither the signed stop nor the
  group end reaches it. It ends at its own timeout.
- **B5:** `ps` failing persistently is a red last check by the G3 decision, and such a server is never signalled.
- **B6:** a stamp is the start time to the second plus the command line. A reused pid with both equal is not told
  apart.

Cost of the fold, estimated and not measured: about 250 changed lines in `scripts/explainer-serve.py`; mutation rows
233 to 236, 239, 240, 245 and 246 retire with their subjects and about 6 are added; the pin in
`scripts/mutations/expected_mutations.py` and the sweep-growth row move with them.

## e. What was decided in this component that is not written down

1. **The last check does not run when the suite is interrupted** (P6-1, E4). The component comment says the suite can
   tell "after its shards exit, a shard that died included"; that holds only on the parent's normal path.
2. **A zombie counts as gone.** `ps` stamps it `<defunct>`, so its stamp differs. Round 3's probe c relied on it; no
   comment says it, and the G2 case's in-process fork depends on it.
3. **A missing claim means "this start forked nothing".** That is also what a forgotten `claim_env()` looks like
   (E7). The rule that every CLI launch adds it is a convention over four sites.
4. **The teardown's time budget is larger than the watchdog's grace.** One server can take the signed stop's 2 s
   port wait, `SUITE_STOP_WAIT` 5 s and two 3 s signal waits, about 13 s, against `SHARD_WATCHDOG_GRACE` 3 s. A shard
   interrupted during a slow stop is hard-exited mid-teardown.
5. **`CLAIM_ENV` outlives the start it was issued for.** The daemon inherits it (round 3's probe a). A second start
   under it fails by O_EXCL, loudly. Clearing it in the child after the fork would remove the question.
6. **"Cannot check" was chosen to be red, at the price of a flake.** The G3 decision records the rule, not the
   trade: one `ps` timeout on a loaded runner fails the suite. The price is small only because a gone pid needs no
   `ps`.
7. **Three mutation rows name one case.** Rows 229, 230 and 231 all expect the refused-stop case. A case that covers
   three properties hides the loss of one: it stayed green for rows 230 and 231 while row 229 died.
8. **A killed run is out of the goal.** The backlog row says "pass, fail, or a case raising". The measured orphans
   also came from killed runs (the mutation harness's `subprocess.run(..., timeout=...)`,
   `scripts/check-plan-code.py:1467`, kills only the suite's parent). The shard watchdog covers that, within its
   3 s grace. Nothing states that the watchdog, not the ledger, is the mechanism for that case.

## Commands run (rc)

All under `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/p6-863/`; probes in `probes/`.

| # | Command | rc | Result |
|---|---|---|---|
| | `git rev-parse HEAD`, `git log --stat origin/master..HEAD`, the seven round documents, source reads | 0 | |
| | `git archive HEAD` into `head/`; APFS clones `inst/`, `m229/`, `sigint/`, `stampfork/` | 0 | |
| E0 | `head`: `python3 scripts/explainer-serve.py --self-test` | 0 | 489/489, 43.6 s; 0 processes of the copy left |
| E1 | `python3 probes/e1.py head/scripts/explainer-serve.py` | 0 | `settle_leaks -> None`, process alive, 2 `ps` calls (R3-1) |
| E2 | `python3 probes/mut.py m229/scripts/explainer-serve.py 229`, then `m229` `--self-test` | 0, 0 | 489/489, no FAIL line: row 229 SURVIVES (R3-2) |
| E3 | `inst` (`process_stamp` and `track_server` logged) `--self-test` | 0 | 489/489; 19 servers tracked; 50 `ps` calls, 0.59 s total, median 11.4 ms, max 21.6 ms |
| E4 | `python3 probes/e4.py sigint 15` (SIGINT to the suite parent this probe started) | 0 | parent rc -2, no leak case printed, 2 servers of the copy alive after 6 s. Both then ended by this review (`kill -TERM` to their own groups, argv checked first) |
| E5 | `python3 probes/e5.py stampfork/scripts/explainer-serve.py` | 0 | 3 runs: at-fork stamp non-empty, equal after the start returned and 1.2 s later; `ps` 11.7, 11.0, 14.6 ms |
| E6 | `python3 probes/proto.py head/scripts/explainer-serve.py` | 0 | T1 9 combos, passes only when found is gone. T2 `('unknown', 'gone')`, verdict red. T3 answers `['refused']`, one SIGTERM, server gone. T3m server alive (case red), then cleaned by its signed stop. T4 `('alive', 'gone')`, no signal. T5 `('unknown', 'gone')`, no signal |
| E7 | `python3 probes/e7.py head/scripts/explainer-serve.py` | 0 | start rc 0, tracked `[]`, server alive after the block; cleaned by its signed stop |
| | `ps -axo pid=,args= \| grep p6-863` after every run | 0 | 0 processes left |

Not run: the full redesign (not implemented, by the brief), the P6-1 remedy, mutation rows other than 229, and Codex.
The 75 `explainer-serve.py` processes alive before this review started were not touched.
