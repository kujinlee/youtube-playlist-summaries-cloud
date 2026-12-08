Reviewed head: 79e51ccb3a634671a08888ff93750e42ea35061e

Round 3, Claude half, backlog #863. Subject: the round-2 fold c40547a6..79e51ccb (decisions G1-G4).

## Findings

### R3-1 — HIGH — a `ps` that fails ONCE still gives a green last check with the server alive (G3 is not closed)

`scripts/explainer-serve.py:1929-1936` (`settle_leaks`). The state of each entry is read TWICE with separate `ps`
calls: first via `leaked_servers` -> `tracked_alive` -> `tracked_state` (line 1929), then again for the `unknown`
list (line 1933). If the first `ps` fails, the entry is "unknown", so it is NOT in `leaked` and is NOT ended. If the
second `ps` then succeeds, the entry is "alive", so it is NOT in `unknown` either. Both lists are empty and the check
returns None (a pass) while the server is still running.

Evidence (probe P1, `r3probe/probe.py`): a `sleep 60` session leader this probe started, stamped correctly; then
`process_stamp` swapped for one that returns "" on its first call and the real stamp after that:
`settle_leaks([entry], 1) -> None`, process alive afterwards: True, `ps` calls: 2.

The G3 case (`#863 r2 G3 ...`) passes because its stub fails EVERY `ps` call, so both reads agree. A failure on one
read only is never tested.

Fix: classify each entry ONCE (`states = [(e, tracked_state(e)) for e in entries]`). End every "alive" entry, then
re-classify only those entries after `end_tracked`. Report "unknown" from that single classification. Add a case
whose stub fails only the FIRST `ps` call.

Caused by the round-2 fold? **Partly.** The vacuous pass is R2-3, which predates the fold. The fold's fix added the
second, separately-read classification, and that left this window open.

### R3-2 — HIGH — the round-2 fold made the "REFUSED stop" case unable to fail: manifest row 229 now SURVIVES

`scripts/explainer-serve.py:8711-8731` (`_refused_stop_still_ends`), and `stop_started` at `:1871-1877`. The case
gets its "refused" signed stop by rewriting the root's record with a wrong token. G1 changed `stop_started` to sign
with the token captured at the spawn and never to re-read the record. So the signed stop is now ACCEPTED
(`stopped`), and the group end (`end_tracked` in `stop_started`) is never needed. The case still passes, but it no
longer tests the property its name states. The comment at `:8711-8714` ("so `stop_by_record` cannot stop it ... only
the stamp-checked group end can") is now false.

Evidence:
- Probe P4: the case's setup run through `suite_servers` with `stop_identity` and `end_tracked` wrapped. Signed-stop
  answers: `['stopped']`. Server alive when `end_tracked` ran: `[False]`.
- Manifest row 229 ("stop_started relies on the signed stop alone and never ends the process group of a server that
  outlived it"), applied to a copy of 79e51ccb: **rc 0, 489/489, its named case NOT red.** The mutant survives.
- The same row applied to a copy of c40547a6 (before the fold): rc 1, its named case red, together with the leak
  case.

So after the fold, no case covers `stop_started` ending the group of a server that outlived a refused signed stop.
The PR-mode sweep selects this manifest, so CI's mutation sweep should go red on row 229.

Fix: make the case's signed stop really refused again. For example, swap `request_stop` (or `stop_identity`) in the
case for one that returns "refused", or have the server refuse `/__stop`. Then assert the group end ended the
server. Update the comment to say the record is no longer what refuses the stop.

Caused by the round-2 fold? **Yes** (G1). This is the second consecutive round whose finding comes from the previous
round's fix in this component (see the coordinator's thrashing watch).

### R3-3 — LOW — "stamped at once" is not literal: the claimed pid is stamped only after `launch()` returns

`scripts/explainer-serve.py:1903-1906`. `track_server(got[0])` runs in `start`'s `finally`, after the whole launch.
Some launches do several commands after the start (`_as_script(..., "start", "status", "stop")` at `:8451`). If such
a launch ever stops the server it started, the pid is free by stamp time:
- the entry is unstamped, and the last check fails loudly (not silently);
- or, in the narrow case where the pid is reused within that window, the stamp names an unrelated process. That
  process could then be group-ended by `stop_started` after a refused signed stop.

No current launch stops the server it started, so this is latent.

Fix: write the stamp into the claim. The start's parent runs `process_stamp(pid)` right after `os.fork()` and writes
`<pid> <token> <stamp>`. Alternatively, document the bound in the docstring.

Caused by the round-2 fold? **No.** Round 1 also stamped after the launch. The G1 decision text ("stamped at once")
claims more than the code does.

### R3-4 — LOW — `end_tracked`'s docstring says the server's group "holds the runners it started"; it does not

`scripts/explainer-serve.py:1779-1782` versus `run_in_group` at `:266-267`, which starts every runner with
`start_new_session=True`. A runner therefore has its own session and group, so `os.killpg(server_pid, ...)` does not
reach it.

Fix: correct the docstring and state the bound. Or, if runners must be ended too, track them.

Caused by the round-2 fold? **No.** The docstring dates from the original #863 change.

### Probes that HELD (what was tried and could not be refuted)

- **a. The claim file.**
  - `write_claim` refuses a path that already exists (`File exists`) and leaves its content alone. It refuses an
    unwritable directory (`Permission denied`). A fresh claim is mode 0600 and contains `<pid> <token>`.
  - A CLI start whose `EXPLAINER_SERVE_CLAIM` names an existing file: rc 1, "could not write its claim ... reaped
    it", the port is free, and the claim is unchanged (P3).
  - The server daemon inherits `EXPLAINER_SERVE_CLAIM` (seen in `ps eww`). A nested start that reuses that env on
    another port: rc 1, the claim is unchanged, the port is not busy (P7). `O_EXCL` stops a nested start from
    overwriting a claim or adding one.
  - Every CLI start call site inside a `start(...)` launch adds `claim_env()`: `:3755`, `:5191`, `:8245`, `:8491`.
    In-process starts (`_as_script` at `:8451` and `:8968`) run on the thread that set `_CLAIM_TLS`. Concurrent
    starts (`:9467`) each run `start` on their own thread, so each gets its own claim path.
- **b. Gaps beyond the stated bound.** The daemon does not exec or re-fork after the claim (it calls `setsid`,
  binds, and writes its record), so the claimed pid is the server. One other gap: a write that fails partway leaves a
  partial claim. `read_claim` then RAISES from `start`'s `finally` (the child was already reaped). That fails loudly
  and is acceptable.
- **c. `tracked_state`.**
  - A zombie (an in-process fork left unreaped) is stamped `<defunct>`, so the stamp differs and the state is "gone"
    (P5).
  - A pid freed between `pid_alive` and `ps` is re-checked and reads "gone".
  - Only "alive" reaches `end_tracked`'s `killpg`.
  - The one hole found is R3-1.
- **d. `ledger_entries` (P6).**
  - A partial last line is reported as malformed, and the valid entries before it are still returned.
  - CRLF line endings parse cleanly.
  - An empty file gives `[]` and no reason. `settle_leaks` then fails it on the count ("got 0 ... want 3", or the
    "0 servers registered" failure).
  - A missing file is named as missing.
  - A blank line is reported as malformed.
  - A final line with no trailing newline is accepted.
- **e.** No remaining reader of the server's record decides what `suite_servers` tracks or how it stops it: the
  `started_server` and `record_token` helpers are gone, and `stop_started` uses the captured token. The one
  regression found is R3-2.
- **f. Mutations.** The manifest has 247 rows, equal to the pin in `expected_mutations.py`. Each row below was
  applied to a fresh `git archive` copy of 79e51ccb outside the repository, and the full self-test was run on it:

  | Row | rc | Result |
  |---|---|---|
  | 228 | 1 | named leak case red |
  | 230 | 1 | named case red |
  | 242 | 1 | named G1 case red |
  | 243 | 1 | named G2 case red (and the leak case) |
  | 244 | 1 | named G3 case red |
  | 246 | 1 | named G4 case red |
  | 229 (not a fold row) | 0 | **SURVIVES** (R3-2) |

- **g.** `--self-test` was run twice on 79e51ccb: 489/489 both times, rc 0. Afterwards, 0 explainer-serve processes
  had argv or cwd in this worktree or in the mutant copies (`r3probe/left.py`).

## Commands run (rc)

- `git rev-parse HEAD`, the coordinator r2 review, the Codex r2 review, `git diff --stat` (both ranges),
  `git diff c40547a6..HEAD -- scripts/explainer-serve.py`, and source reads with sed/grep: rc 0.
- `python3 scripts/explainer-serve.py --self-test` (run 1): rc 0, 489/489, 52.6 s.
- `python3 r3probe/probe.py` (P1-P7, scratchpad): rc 0. P1 reproduced R3-1, and P4 showed the cause of R3-2.
- `python3 r3probe/mut.py 229 242` (HEAD): 229 rc 0 (survives), 242 rc 1 (named case red).
- `python3 r3probe/mut2.py 243 244 246` (HEAD): each rc 1, its named case red.
- `REV=c40547a6 python3 r3probe/mut2.py 229`: rc 1, named case red (the pre-fold control).
- `python3 r3probe/mut2.py 228 230` (HEAD), with 228 re-run alone: each rc 1, its named case red.
- `python3 scripts/explainer-serve.py --self-test` (run 2): rc 0, 489/489.
- `python3 r3probe/left.py`: rc 0. Leftover explainer-serve processes in this worktree or the mutant copies: 0.

(`r3probe/` is `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r3probe/`. No process outside the
ones these probes started was signalled, and none of the owner's ports were touched.)

VERDICT: NOT CONVERGED
