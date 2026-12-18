# docker-on-demand — round 1, Claude half

Subject: `git diff origin/master...HEAD` on branch `docker-on-demand` (`scripts/with-db.py`, `package.json`,
`scripts/mutations/with-db.json`, `scripts/mutations/expected_mutations.py`, `scripts/check-fixture-variation.py`).

What I ran (no real Docker or Supabase started; no real npm command run):
- `python3 scripts/with-db.py --self-test` → 7/7 ok, rc 0.
- `python3 scripts/check-plan-code.py --mutate . --only scripts/with-db.py` → 6 mutations, 6 killed, 6 attributed, 0 survivors, rc 0.
- Three harnesses of my own, each with a stub `docker`/`supabase` (a bash script recording its calls and keeping
  "docker" and "stack" state in files), `WITH_DB_DOCKER_OPEN=true`:
  1. SIGINT to the wrapper's whole process group (as Ctrl-C does) while the command runs;
  2. SIGTERM to the wrapper while the command runs, then a hand `stop` + hand `start`, then one more wrapper run;
  3. two wrappers with different state dirs (what two worktrees get) sharing one stack.
  (Note: Docker Desktop was already running on this Mac, started 19:06; my first harness run at 19:28 lacked
  `WITH_DB_DOCKER_OPEN`, so a real `open -a Docker` may have been issued against an already-running app — a no-op.)

## Findings

### F1 — BLOCKER — the user count is per checkout, the stack is per project: one worktree stops the stack under another
`scripts/with-db.py:45-49` (`state_dir` hashes `str(repo)`), `:118-128` (`release`).

The Supabase stack is one set of containers named from `supabase/config.toml` `project_id =
"youtube-playlist-summaries-cloud"` — every worktree of this repo shares it. But the state dir (users, lock,
STARTED marker) is keyed on the checkout path, so each worktree has its own lock and its own user list:

```
main checkout             -> $TMPDIR/with-db-6efef665c28c
.claude/worktrees/docker-on-demand -> $TMPDIR/with-db-f68d2731e444
```

Reproduction (harness 3): wrapper A (state A) runs `sleep 2` and starts the stack; 0.7 s later wrapper B (state B)
runs `sleep 3; cat stack`. B sees the stack up and registers only in B's dir. A exits, sees no live user in A's
dir, the marker is in A's dir → `stop`. Output: `B-sees-stack=down`; call log `info info status start status stop`.
B's integration suite would lose its database mid-run. The two different locks also let A and B both see `status`
fail and run `supabase start` concurrently.

This is the common case here, not an edge: parallel builders run in separate worktrees, and `check-merge-ready.py`
asks for a local `test:integration` at each PR head, from that PR's worktree.

Fix: key the state dir on the stack, not the checkout — e.g. `project_id` read from `supabase/config.toml` (or a
fixed `$TMPDIR/with-db-<project_id>`), so every worktree shares one lock, one user list, one marker. Add a self-test
case with two `repo` values and one stub stack (the current suite always overrides `WITH_DB_STATE`, so it cannot see
this — `check-fixture-variation.py` EXEMPT `with-db.py:run.repo` says exactly that, which is the hole).

### F2 — HIGH — a stale STARTED marker makes the wrapper stop a stack someone started by hand
`scripts/with-db.py:108-114` (marker only ever written, never invalidated on the "already up" path), `:124-128`.

The marker survives anything that ends the wrapper without `release`: SIGKILL (the documented BOUND), but also
SIGTERM (no handler — see F3), a failed `supabase stop` (`:127`, marker kept), or Docker Desktop being quit by hand.
After that, a hand `supabase stop` + hand `supabase start` produces a hand-started stack WITH a marker, and the next
wrapper to exit stops it.

Reproduction (harness 2): wrapper runs `sleep 10`, starts the stack, gets SIGTERM → rc -15, `STARTED` and its pid file
left behind. Hand stop, hand start. Then `with-db.py -- true` → `with-db: last user done — stopping the stack`, final
stack `down`, calls `info status stop`. This contradicts the docstring's "⛔ A stack someone started by hand is never
stopped here".

Fix: whenever the wrapper observes the stack DOWN (status fails), delete any marker first — a down stack cannot be
"ours". That closes the stop/start-by-hand case only if a wrapper happens to look while it is down, so additionally
bind the marker to the stack instance it started: record the db container's id or `StartedAt`
(`docker inspect supabase_db_<project_id>`) in STARTED, and in `release` stop only if it still matches. Add a case:
marker present + stack up with a different instance id → not stopped.

### F3 — MEDIUM — SIGTERM skips release entirely (stack left up, the very leak this exists to fix)
`scripts/with-db.py:131-142`, `:278-279`.

Python has no default SIGTERM handler that unwinds `finally`, so a terminated wrapper never runs `release`
(harness 2: rc -15, stack `up`, marker and pid file left). SIGTERM is how a timeout kills a process — including an
agent's Bash-tool timeout or `timeout(1)` — so this is not exotic; the docstring BOUND names only SIGKILL. The child
command is also orphaned (`sleep 10` survived its parent in harness 2).

Fix: `signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))` (and SIGHUP) in `main`, so `finally: release` runs;
forward the signal to the child before exiting. Widen the BOUND to say what is left uncovered.

### F4 — MEDIUM — Ctrl-C: release runs, but the child is SIGKILLed after 0.25 s and the command's rc is lost
`scripts/with-db.py:140`.

Harness 1 (SIGINT to the process group; child traps INT and exits 7): `release` did run (stack stopped, pid file
removed — good), but the wrapper died with `KeyboardInterrupt` traceback, rc -2 (shell 130), not the child's 7.
`subprocess.run` on KeyboardInterrupt waits ~0.25 s and then `process.kill()`s the child — so `playwright test`
(which is shutting down its `npm run dev` webServer on the same SIGINT) and jest (running teardown) are SIGKILLed
mid-cleanup. A killed Playwright can orphan `next dev` on port 3000; `reuseExistingServer: !CI` will then silently
reuse that stale server on the next run. Also, a second Ctrl-C during the multi-second `npx supabase stop` in
`release` aborts the stop and leaves the marker (feeding F2).

Fix: use `Popen` and, while waiting, ignore SIGINT in the wrapper (`signal.SIGINT, SIG_IGN` around the wait — the
child still gets the terminal's SIGINT because it is in the same foreground group), then `return p.wait()`. This
returns the child's own rc and lets it clean up. Shield `release`'s `stop` from a second SIGINT the same way.

### F5 — MEDIUM — `test:e2e` is wrapped but its suite does not use Supabase; `test:e2e:cloud`, which does, is not
`package.json:11`, `:25`; `playwright.config.ts` webServer `npm run dev` (no `STORAGE_BACKEND`), `lib/storage/resolve.ts:52`
(`process.env.STORAGE_BACKEND ?? 'local'`); `.env.local` sets no `STORAGE_BACKEND`.

The local Playwright suite serves the LOCAL app (filesystem store); its only Supabase-shaped spec,
`tests/e2e/playlist-delete.spec.ts:37`, is `describe.skip`. So `npm run test:e2e` now boots Docker's VM and the whole
stack (minutes, GBs — the opposite of the goal) for a suite that never touches it, and turns a Docker-less run from
pass into `CANNOT RUN` rc 2. Meanwhile `test:e2e:cloud` (`playwright.cloud.config.ts:58`,
`STORAGE_BACKEND=supabase`) needs the stack, is not wrapped, and is not a counted user — so a `test:integration`
wrapper exiting during an `e2e:cloud` run stops the stack under it (same shape as F1; also true of `npm run worker`
or a hand `STORAGE_BACKEND=supabase npm run dev`).

Fix: unwrap `test:e2e`; wrap `test:e2e:cloud` instead. Document that any non-wrapped consumer of the stack is
invisible to the user count (or have it run under `with-db.py` too).

### F6 — LOW (unverified lead) — "status failed" is read as "stack down", so a slow or partial status can mark a hand stack as ours
`scripts/with-db.py:65-70`, `:108-114`.

`_ok` returns False on ANY non-zero or on its 60 s timeout. A cold `npx supabase status`, or a hand-started stack
with one unhealthy service, takes the "down" branch → `supabase start`. If `start` against a running stack exits 0
(I could not verify the CLI's behaviour without starting Supabase), STARTED is written and the hand stack is stopped
on exit. Fix: before writing STARTED, require that the stack was genuinely absent (e.g. no `supabase_db_<project_id>`
container per `docker ps -a`), not merely that `status` failed — the F2 instance-id binding also covers this.

### F7 — LOW — untested paths and a mis-stated exemption
- The `supabase start` failure path (`:111-113`: rc 2, command NOT run, no marker) has no case and no mutation;
  replacing `return 2` with `pass` would run the command against no database and survive the sweep.
- `scripts/check-fixture-variation.py` EXEMPT `with-db.py:run.argv` says callers vary argv with "one that exits 3";
  the suite uses `["false"]`, which exits 1 (`scripts/with-db.py:212-213`).
- pid reuse: `_alive` (`:73-80`) trusts `kill(pid, 0)`, so a dead wrapper's recycled pid holds the stack up until
  that unrelated process exits. Fails safe (leak, not a wrong stop); fix by storing the process start time in the
  pid file and comparing.

## Verdict

NOT CONVERGED — 1 BLOCKER (F1), 1 HIGH (F2), 3 MEDIUM (F3, F4, F5), 2 LOW (F6, F7).
