Reviewed head: 46a8ba01d57d745bf6af805acecebaaff39886b0
Verdict: NOT CONVERGED

# Backlog #863 round 1, the Claude half: the self-test's server teardown (`suite_servers()` + `_leak_check`)

Subject: commit 1a1a2bdd (`scripts/explainer-serve.py`, the mutation manifest, the pin, the sweep-growth row) and
46a8ba01 (backlog row 863 ticked). Diffed against `1a1a2bdd~1`, not `origin/master`, because master has moved on and
`origin/master..HEAD` shows reversals from unrelated work. Every edit and run below was made on `git archive` copies in
the scratchpad (`.../scratchpad/r863/{base,head,raise,leak,vac,mut0..4}`), never in the repository.

What holds up, briefly. Every real-server start site in the suite now goes through `suite_servers()`. The search
below found no CLI start (`_cli(port, root)` with no flag, `run()`, `_cli(t, port)`) outside it. A case that raises
after a start leaves no process, and the leak case stays green (run below). The leak case goes red when the teardown
is removed, and then reaps what leaked. All five new mutation rows go red on the case each one names. The wall time
did not get worse. Three findings stand: two MEDIUM, one LOW.

## Findings

### R1-1 MEDIUM: the teardown adopts and kills a server this run did not start
`scripts/explainer-serve.py:1769-1779` (`started_server_pids`). The candidate set is the record's pid **plus every
listener on `port`**. A pid is kept when it is a session leader whose `ps` argv merely *contains* `str(script)`.
Another run's server on the same ephemeral port passes that test whenever its script path contains this run's path.
That covers a second self-test of the same file (the same worktree), and a path that ends with this one: `/var/...`
is a suffix of `/private/var/...`. A self-test port comes from `_free_port()` (bind 0, then release), so two
concurrent runs can collide. The kill path is then immediate. `stop_by_record(this root)` answers "no record", so
`stop_started` uses a deadline of 0 and `end_tracked` SIGTERMs and then SIGKILLs the other run's process group. The
stamp check does not help, because the stamp is taken from that foreign process itself.

Evidence (ran `scratchpad/r863/xrun.py` against the head copy). It started a server through the CLI on port P with
root A, outside the helper (standing in for "another run"). It then ran a helper start with root B on the same port:
```
other run's server 0 51187 True
this run's start rc 3 True tracked: [51187]
other run's server alive after helper exit: False
```
The start was refused ("NOT this server", rc 3), yet the helper tracked pid 51187 and ended it. This breaks the
commit's own claim that the fallback only ends what the run started. The owner's servers are safe in practice: their
ports (7391, 7395, 7396, 7493, 7494) are below the ephemeral range, and their roots are not temp roots. The hole is
between concurrent runs.

Fix: do not take candidates from `listening_pids(port)`. Track only the pid named in *this root's* record, which
lives in a temp root the case owns, and only when that record's token is the one this start wrote. Alternatively,
require the listener's `/__whoami` root to equal `root`. Nothing in the suite needs the listener union: every start
that leaves a server running writes its record before `after_fork` returns 0. If a listener fallback is kept, compare
argv exactly (the `args` element equals `script`), not as a substring. Add a case for this: a server started outside
the helper on the port must survive a refused helper start.

### R1-2 MEDIUM: the leak case can pass vacuously, and nothing witnesses that it saw anything
`scripts/explainer-serve.py:5753` (the ledger env var), `:1755-1766` (`track_server` drops a server it cannot stamp),
and `:5788-5806` (`_leak_check`). The parent's last case reads a ledger that only the shards fill. If that ledger
stays empty, the case is green: the env var dropped, `fixture_git.isolated()` or another wrapper stripping it, or a
nested layer re-pointing it. Every `ps` failure also reads as "not alive" (`tracked_alive` compares against `""`), so
that is green too. No mutation row covers the env pass-through, and no case asserts that the ledger is non-empty. By
the user's own rule, "cannot run" must fail, and here it passes.

Evidence. I took the `raise` copy (a `RuntimeError` after `_own_server_cycle`'s first start), made `suite_servers()`
skip its stop for that raise, and dropped `SUITE_LEDGER_ENV` from the shard env:
```
[FAIL] #631 control: OUR server is recognised ...      <- only the raising case
self-test: 478/479 passed                               <- LEAK CASE GREEN
69650 ... r863/vac/scripts/explainer-serve.py           <- server still alive after the run (I then ended it, my own pid)
```
The control is the same copy with the env var restored:
```
[FAIL] #863 no server this self-test started is still alive ...: got [73858] alive want none
self-test: 477/479 passed                               (pid gone afterwards)
```
Fix: each shard reports in its summary how many servers it tracked (and how many it could not stamp). The parent
then requires the ledger line count to equal the sum, requires that sum to be greater than 0 (the suite always starts
real servers), and fails the leak case when any start could not be stamped. Add a mutation row that drops
`SUITE_LEDGER_ENV` from the shard env, expected to go red on the leak case.

### R1-3 LOW: a server whose start `ps` cannot stamp no longer gets even the signed stop
`scripts/explainer-serve.py:1759-1760` and `:1815`. When `process_stamp` returns `""` (ps fails or times out after
5 s, which is plausible on a loaded CI runner), `track_server` returns None and the entry is never added to
`started`. So `stop_started` never sends that server its signed `/__stop`. On master, every one of these sites called
`stop_by_record(root, port)` unconditionally in its `finally`. So for a case that raises, this path is weaker than
before, and it is invisible to the leak case (the R1-2 shape). By reading, not run, because I could not make `ps`
fail on demand without editing the copy. Fix: always append `[root, port, entry_or_None]`, always send the signed
stop, skip only the group kill when there is no stamp, and count the unstamped start as a leak-case failure (R1-2).

### Checked and not a finding
- a. The sites. I grepped `Popen`, `_cli(`, `_as_script(`, `run(`, and `subprocess.run([sys.executable`. No CLI start
  is left outside `suite_servers()`. The `_as_script` "start" (`_older`) never forks, because the stand-in holds the
  port. Note that if it ever did fork, a non-sharded run started by a relative path would not match
  `Path(__file__).resolve()`. Stand-ins and victims are Popen handles that `_kill` reaps in a `finally`. The
  `escaper.py` `sleep 20` deliberately leaves its group and is time-bounded; it is not a server.
- b. A raise after a start: `raise` copy, `[FAIL]` only on the raising case, 478/479, and the server pid gone at the
  end. A refused stop: covered by the new `_refused_stop_still_ends` case, which is green in the head runs.
- d. Red on a leak: `leak` copy (the `suite_servers` finally made `pass`) gives `got [62154, 62437, 63894, 64099,
  66363] alive`, 477/479, and afterwards no new explainer-serve process was alive (diffed against a pid list taken
  before). The ledger is a per-run tempfile, so other concurrent runs are not counted (but see R1-1 for the kill side).
- e. Rows: 233 rows for `scripts/explainer-serve.py`, which equals the pin of 233, with no duplicate names and every
  anchor unique. I applied all five new rows on copies (`mut0` is the `leak` run). Each went red on the case it names.
  mut1 and mut2 were also red on a second case; mut3 and mut4 on exactly their own case.
- f. Wall time on a machine shared with a concurrent Codex run. Base runs: 63.8 s, 67.6 s and 44.0 s. Head runs:
  110.2 s, 48.2 s and 37.0 s. The 110 s head run was during the heaviest load. No added cost is visible:
  `SUITE_STOP_WAIT` only applies to a server that acked and is still alive.

## Commands run (rc)
- `git log/diff --stat origin/master..HEAD`, `git diff 1a1a2bdd~1..1a1a2bdd`: 0
- `git archive 1a1a2bdd~1 scripts` / `git archive HEAD scripts` into the scratchpad `base`/`head`: 0
- `ps -axo ... | grep explainer-serve.py`, a baseline pid list: 0
- head `python3 scripts/explainer-serve.py --self-test`: rc 0, 479/479, 110.2 s; again: rc 0, 48.2 s; again: rc 0, 37.0 s
- base `--self-test`: rc 0, 476/476, 63.8 s; again: rc 0, 67.6 s; again: rc 0, 44.0 s
- `python3 r863/xrun.py head/scripts/explainer-serve.py` (cross-run kill, R1-1): rc 0
- `raise` copy `--self-test`: rc 1, 478/479 (only the raising case red; server gone)
- `leak` copy (mut0, the `suite_servers` stop removed) `--self-test`: rc 1, 477/479, leak case red
- `vac` copy (the ledger env dropped plus a leak on the raise) `--self-test`: rc 1, 478/479, leak case GREEN with a server alive; then `kill -- -69650` (my own copy's server, its argv verified first): 0
- `vac` control (the env restored) `--self-test`: rc 1, 477/479, leak case red
- mut1/mut2 `--self-test` (parallel): rc 1/1; mut3/mut4: rc 1/1, each red on its named case
- the manifest row count and anchor uniqueness (python): 0

VERDICT: NOT CONVERGED
