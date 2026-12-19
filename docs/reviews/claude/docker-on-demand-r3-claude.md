Reviewed head: d704fc36fc2e3ed0b0e57641a25886d71f36e208

# Round 3 — `docker-on-demand` — Claude half — NOT CONVERGED (1 BLOCKER, fold-caused)

Subject: `scripts/with-db.py` at `d704fc36f` (fold `4c3b548a5`), reviewed whole, hardest on
`git diff 38eb27f9f..HEAD -- scripts/`. Adversarial mandate: refute that no path stops an instance the wrapper did
not start, and that the round-2 fold left the wrapper working.

Every reproduction below was RUN; scripts are in the reviewer's scratchpad (`dod/r3c/repro*.py`). No Docker or
Supabase container was started or stopped; the only real Docker calls were read-only (`docker volume ls`,
`docker ps -a`, `docker inspect`).

## Findings

### C3-1 — BLOCKER — `scripts/with-db.py:127` (`stack_identity`'s default command) — CAUSED BY THE ROUND-2 FOLD

**Once the stack has been stopped once, the wrapper can never start it again: every `npm run test:integration`
and `npm run test:e2e:cloud` is CANNOT RUN (rc 2).**

`supabase stop` keeps data, i.e. it removes the containers and keeps the VOLUME — and the Supabase CLI names the
database volume exactly like the database container: `supabase_db_<project_id>`. The default inspection is
`docker inspect -f '{{.State.Running}} …' supabase_db_<proj>` with no `--type`, so when the container is gone
`docker inspect` resolves the name to the volume and the template fails on it. Measured on this machine (stack
down, data kept — the normal state between runs, and the state this wrapper exists to produce):

```
$ docker volume ls --format '{{.Name}}' | grep supabase_db
supabase_db_youtube-playlist-summaries-cloud
$ docker inspect -f '{{.State.Running}} {{.Id}} {{.State.StartedAt}}' supabase_db_youtube-playlist-summaries-cloud
template parsing error: template: :1:8: executing "" at <.State.Running>: map has no entry for key "State"
rc=1
```

rc 1 with a stderr that does not match `no such (object|container)` is `("unknown", None)`; with `supabase status`
failing, `ensure_up` returns 2. Reproduction (`repro1.py`: real config.toml, real read-only `docker inspect`,
`docker info` and `supabase` faked):

```
stack_identity(real) = ('unknown', None)
ensure_up rc = 2
msgs = ["with-db: CANNOT RUN — `supabase status` failed and Docker could not say whether the stack's database container runs. ..."]
supabase calls = ['status']
```

Fold-caused: before `4c3b548a5` an inspection error read as "down" and the wrapper started the stack; the fold's
three-state inspection (correctly) refuses to read an error as "down", which exposed the wrong inspection command.
The self-test cannot see it because its fake answers a missing container with `No such object` — the contract as
imagined, not as Docker answers it when a same-named volume exists (the same blind spot will hide the `unknown`
release path: `--stop-if-idle` after a hand `supabase stop` keeps a dead marker forever).

**Fix:** inspect the CONTAINER only — `docker container inspect -f '…' supabase_db_<proj>` (or
`docker inspect --type container`). Measured: with the volume present it answers
`Error response from daemon: No such container: supabase_db_youtube-playlist-summaries-cloud`, rc 1, which the
existing regex reads as "down". Add a self-test case whose fake answers a missing container with the
volume-collision template error under the OLD command and `No such container` under the new one, plus a case
pinning that the default command string carries `container` (the fake replaces the command, so only a case on
the default string, or a fake keyed on `--type container`, can go red if `--type` is dropped again).

### C3-2 — LOW — `scripts/with-db.py:224-227` (`ensure_up`, marker written for any instance found after `start`) — NOT caused by the fold (it narrowed it)

The marker is written for whatever db instance is up after `supabase start` returns, without checking that THIS
`start` created it. A hand `supabase start` already in progress when the wrapper inspects (db container not yet
created → "down") finishes before the wrapper's own `start`, which then reports the stack already running; the
wrapper marks the HAND instance and stops it at exit. The docstring says stopping a stack not provably started by
the wrapper is "made impossible". Reproduction (`repro4.py`, fake `supabase` whose `start` answers "already
running", rc 0, no new instance; inspection says down once, then up):

```
rc 0 | supabase calls: ['status', 'identity', 'start', 'identity', 'identity', 'stop', '']
hand-started stack STOPPED by the wrapper: True
```

Bounds on this finding: the window needs a concurrent hand start; the real CLI's exit code for "already running"
was NOT verified (the fake assumes rc 0). It largely reduces to the stated "a process that uses the stack WITHOUT
this wrapper is not a counted user" bound, but that bound is about USERS, not about who STARTED the instance, and
the docstring's "impossible" is stronger than the code.

**Fix (cheap):** take a UTC timestamp just before `supabase start` and write the marker only if the inspected
`StartedAt` is not earlier than it; otherwise log "an instance started elsewhere is running — not marked". Or
soften the docstring from "impossible" to the bound actually held.

### C3-3 — LOW — `scripts/with-db.py:293-296` (`run_child.forward`) — CAUSED BY THE ROUND-2 FOLD

`os.killpg` on macOS returns **EPERM, not ESRCH**, when the group's only member is an unreaped zombie. Measured
(`zombie.py`): `killpg raised PermissionError [Errno 1] Operation not permitted`. `forward` catches only
`ProcessLookupError`, so a signal landing after the command exited but before `p.wait()` reaps it — including the
fold's own "held before Popen, forwarded after" path — raises out of the handler: the command's rc is lost and the
wrapper exits with a traceback (rc 1). Reproduction (`repro2.py`: command `exit 5`, SIGTERM raised after it
exited and before `Popen` returned):

```
run_child raised PermissionError [Errno 1] Operation not permitted     (expected: rc = 5)
```

Release still runs (it is in `run`'s `finally`), so no ownership harm; the window is small.
**Fix:** `except (ProcessLookupError, PermissionError): pass` in `forward`.

### C3-4 — LOW — `scripts/with-db.py:298, 313` (handlers installed over an inherited SIG_IGN) — NOT caused by the fold

Run under `nohup` (SIGHUP ignored), the wrapper installs its own HUP handler over the ignore and the child is
exec'd with HUP at default, so a hangup kills the test run that `nohup` was meant to protect. Reproduction
(`repro3.py`, all externals faked):

```
wrapper rc = 129 | command finished: False
control rc = 0 | command finished: True        (same command under nohup, no wrapper)
```

**Fix:** in `run` and `run_child`, leave a signal whose current disposition is `SIG_IGN` alone (and so it stays
ignored in the child).

### C3-5 — LOW — `scripts/with-db.py:244-246` (`release` ignores INT/TERM/HUP while it WAITS for the lock) — NOT caused by the fold

`release` sets SIG_IGN before `with Lock(base)`, so a wrapper queued behind another wrapper's multi-minute
`open -a Docker` wait or `supabase start` (both run under the lock) cannot be interrupted except by SIGKILL.
Reproduction (`repro5.py`: lock held by the test, wrapper sent INT, TERM, INT):

```
B still running after INT, TERM, INT: True
B rc after A releases the lock: 130
```

**Fix:** ignore signals only after the lock is acquired (the protection is for `supabase stop` half way, which
happens inside the lock); an interrupt while queued just exits, leaving its pid file for the next wrapper to prune.

## Checked and NOT refuted

- **Container-id reuse / an `unknown` marker matched later:** a marker is written only from a Docker-confirmed
  `up` read; `unknown` at release keeps it, and a later match requires the same container Id AND `StartedAt`,
  which a restart (even of the same container) changes. Not refuted.
- **Held signals across `start`:** each deferred signal re-raises after the handlers are restored; the FIRST one
  ends the wrapper (KeyboardInterrupt / `_exit_on` → SystemExit(128+N)) and later ones are dropped — a mixed
  `[INT, TERM]` returns 130, not 143 (acceptable: one exit, through release). A terminal Ctrl-C still reaches
  `npx supabase start` (same foreground group, wrapper only defers its own handling). Not refuted.
- **rc from `run_child`:** normal exit → its rc; signal death → `128 - rc` = 128+N; handlers restored in `finally`;
  a signal before `Popen` is held and forwarded (the `for s in pending` loop also sees an append during it).
- **`start_new_session=True` vs the wrapped tools:** `jest --config jest.integration.config.ts --runInBand` (no
  watch) and `playwright test --config playwright.cloud.config.ts` (default list reporter, no UI/watch, webServer
  `next dev` killed by Playwright itself) use stdout/stderr TTY detection on inherited fds, which a new session
  does not change; neither opens `/dev/tty`. Not refuted. (Ctrl-Z is not forwarded — the wrapper stops, the
  command runs on; cosmetic.)
- **Three-state inspection:** "down" requires rc 0 + `false`, or a daemon's `No such object|container` — never a
  connection error or timeout. Correct as written; C3-1 is the command, not the classifier.
- **Self-test and mutations:** `python3 scripts/with-db.py --self-test` → 25/25 passed.
  `python3 scripts/check-plan-code.py --mutate . --only scripts/with-db.py` → 26 mutations, 26 killed, 26
  attributed to the case each names, 0 survivors, rc 0 (a diagnostic slice). Every case fails for what it names, but
  none can see C3-1: all 25 run against a fake whose "missing container" answer is the one Docker gives only when
  NO object of any type has that name.
- **Stated BOUNDs:** the SIGKILL, unread-instance, inspection-error, no-controlling-terminal, surviving-descendant
  and unwrapped-user bounds each hold as written. The "made impossible" claim in RULES does not (C3-2).

VERDICT: NOT CONVERGED
