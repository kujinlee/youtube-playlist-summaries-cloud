Reviewed head: 08033963ce40d7e9967f9198a3c6a7a86cbf1d8b

# fix-888-serve-teardown — round 1, Claude half (adversarial)

Subject: backlog #888, the Phase 6 review's option O2 (`docs/reviews/architecture-review-2026-12-09-871-serve-teardown.md`).
Diff: `git diff origin/master...HEAD` (`scripts/explainer-serve.py`, `scripts/mutations/explainer-serve.json`,
`scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`).

## What was run

| Check | Result |
|---|---|
| `python3 scripts/explainer-serve.py --self-test` at the head | `self-test: 501/501 passed`, rc 0, 50.6 s |
| `ps` before/after (explainer-serve + sleep pids, diffed) | 0 new processes from the run (2 new `sleep` pids belonged to unrelated bash loops, ppid checked); no `serve-claims-*` left in `$TMPDIR` |
| E2 probe (the case's own `_FORK_CLAIMED_PROBE`) run against `origin/master`'s file, 5x per world | nothread `[true,true,true]` 5/5; **thread `[true,false,true]` 5/5** (interrupted, NOT claimed, child alive): red on master as the case claims |
| Same probe at the head, 5x per world | `[true,true,true]` 10/10 |
| A mutant with the deferral removed from three of the four sites (end_run's sweep, suite_servers' block exit, `start`'s finally), full self-test | **`501/501 passed`, rc 0** — see F1 |
| A probe sending a REAL SIGINT (`os.kill(getpid(), SIGINT)`) at the sweep's first `end_server`, two claimed `sleep 30` servers | head: `["interrupted", alive [false,false], root gone]`; mutant: `["interrupted", alive [true,true], root kept]` |

No process I did not start was signalled; the owner's 7391 server was not touched (no case or probe used it).

## Interrupt timings tried (refutation attempts that did NOT find a defect)

- **Between fork and claim, two threads:** deferral is a Python-level handler swap, so the thread the kernel picks is
  irrelevant; measured above (E2, thread world 5/5 green at head, 5/5 red on master).
- **Held-off SIGINT lost or doubled:** a signal arriving after `signal.signal(SIGINT, old)` in the `finally` raises
  from `old` at the next bytecode, before `if seen:` — so at most ONE `KeyboardInterrupt` per section, never two. A
  signal tripped before entry runs before the swap and propagates normally. Nesting is LIFO on the main thread: the
  inner exit calls the outer recorder, which appends to the outer list — correct. Off the main thread nothing is
  deferred and nothing needs to be (Python raises KI in the main thread only).
- **In the child:** the list is copied by fork and cleared; the parent re-delivers what it recorded. A SIGINT that
  lands in the child between fork and `setsid` is pre-existing behaviour (master had the same window after its
  mask was restored in the child), not a regression.
- **`start` after the launch, before tracking:** the block exit reads the directory, so the server is ended even
  though `registry` missed it (E3).
- **During `end_run`:** the sweep is deferred; measured with a real SIGINT (table). A claim not seen gone keeps the
  root (`os.rmdir`), never `rmtree`.
- **A concurrent start in a worker thread while the main thread unwinds** (the `#631 r2 Y4` case shape): if the
  claim lands after the block exit's glob, `claims.rmdir()` fails and the claim stays for the suite's sweep; if the
  directory was already removed, `write_claim` fails ENOENT and `claim_child` reaps the child. No loss.
- **Stopping a server that is not ours:** the pid comes only from a claim our own fork wrote; `end_group` signals
  only right after an `observe` that matched the claim's `ps` stamp; the signed stop goes only to the (root, port)
  the start itself was given, under the start's own token. No path reaches 7391.
- **Retired mutations:** the two `reap_child` arm rows retire with the arm (its only caller under an interrupt path,
  `claim_child`, now runs inside `fork_claimed`'s deferral, which the nullcontext row + E2 guard); `held = False` is
  replaced by the nullcontext row; `if ended` is replaced by the two `rmtree` rows. Honest — with the exception in F1.

## Findings

### F1 — MEDIUM — the deferral over the suite's sweep is load-bearing and unguarded: removing it keeps the suite green

`scripts/explainer-serve.py:6008` (`end_run`: `with interrupts_deferred():` around `sweep_claims`), also `:2016`
(`suite_servers` block exit) and `:2007` (`start`'s finally).

The suite's sweep is the LAST cleanup: nothing runs after it (a later sweep is backlog #890's O3, not built). So for
P6-871-3 the property that matters is "a second Ctrl-C during the sweep does not leave servers running", and the
only thing that delivers it is the deferral at `:6008`. The claim lifecycle (`os.rmdir`, claim removed only when seen
gone) only guarantees the state is *left on disk*, which in production nobody reads again.

Scenario (measured): a suite with two claimed servers left by a killed shard; the user's second Ctrl-C lands while
the sweep is in its first `end_server`. At the head both are ended and the interrupt arrives afterwards. With the
deferral removed both stay alive and the root stays — and the full self-test still reports **501/501**, because:

- E4 (`_interrupted_suite_sweep`, `:9295`) injects the interrupt by RAISING from a stubbed `end_server`
  (`end_once_interrupted`, `:9300`). A raise inside a deferred section is not a signal; it propagates identically with
  or without the deferral, so E4 cannot tell them apart. Its "a later sweep ends both servers" step calls `end_run`
  again by hand — a second sweep that has no production counterpart.
- E3 (`read_once_interrupted`, `:9260`) and `#863 r2 an interrupted suite_servers() end keeps its claim` inject the
  same way, so the block-exit and `start` deferrals are equally unguarded.
- Of the five added mutations only the nullcontext row touches a deferral site, and only `fork_claimed`'s.

Fix: a case that sends a REAL SIGINT (`os.kill(os.getpid(), SIGINT)` from inside the stubbed `end_server`, in a child
process as E2 does, so the shard's own handler is untouched) and asserts every server ended and the interrupt still
arrived; plus a mutation replacing `with interrupts_deferred():` at `:6008` with `with contextlib.nullcontext():`
that names it. The probe in this review (`["interrupted", [false,false], false]` vs `[true,true], true]`) is that
case's red/green.

### F2 — LOW — `reap_child`'s docstring says it runs under the deferral; its second caller does not

`scripts/explainer-serve.py:3717-3720` (docstring) vs `:3708` (`after_fork` → `reap_child(pid)`).

The docstring reads "Called from `claim_child`, it runs inside `fork_claimed`'s deferral, so an interrupt never lands
in its wait." `after_fork` also calls it, outside any deferral. The retired `except BaseException` arm covered that
call too. Scenario: a product start (no claim, e.g. the owner's start on 7391 whose child never answered) is
Ctrl-C'd after `after_fork` decided to reap and before `reap_child`'s `SIGTERM` — the never-verified child keeps
running and its record is not forgotten. Not a self-test leak (a self-test start is claimed, so the block exit ends
it), and the Phase 6 review accepted this as an inference ("`after_fork`'s call is the product path"). The defect is
the docstring stating a universal the code does not hold: say "from `claim_child` it runs under the deferral; from
`after_fork` (the product path) it does not, by decision of the Phase 6 review", or wrap `after_fork`'s failure tail
in `interrupts_deferred()` too (two lines, and the arm's protection is restored for both callers).

### F3 — LOW — E3 and the r2 "interrupted end keeps its claim" case are named by no mutation

`scripts/mutations/explainer-serve.json`: `grep -c '"expect": "#888 E3'` = 0; `"expect": "#863 r2 an interrupted
suite_servers'` = 0 (its only row, `if ended` → `if True`, retired with `ended`).

E3's distinguishing behaviour — the block exit ends what the DIRECTORY holds, not what `start` tracked — has no
mutation proving the case can go red at the head. Scenario: a later edit that makes the block exit iterate
`registry` (or a `where`-keyed list) again reintroduces P6-871-2 and only E3 would catch it; nothing in the sweep
checks that E3 still can. Suggested row: block exit `end_claims(sorted(claims.glob("claim-*")), ask, where)` →
`end_claims([c for c in sorted(claims.glob("claim-*")) if read_claim(c) and any(s.pid == read_claim(c)[0] for s in
registry)], ask, where)`, or simpler, glob → a list built in `start` after `read_claim`, expecting E3. The r2 case is
now redundant with the `#888 claim removed only when gone` case and could be retired with a reason instead.

### F4 — LOW (pre-existing, not a regression) — a second interrupt during `end_shards` abandons the SIGKILL of stuck shards

`scripts/explainer-serve.py:6005-6006` (`end_run`: `end_shards` sits outside the deferral).

A second Ctrl-C while `end_shards` waits its grace raises out of it before `p.kill()`; the sweep then runs while
those shards are still alive and may still be in their own block exit. The sweep and a live shard both end the same
servers safely (stamp-checked, `missing_ok`), but a shard mid-`fork_claimed` can write a claim after the sweep's
glob, and if that shard is then `os._exit`ed by its watchdog the server is left with nobody to sweep it (bound B2).
Master behaves the same; noted because the change made every OTHER teardown step non-interruptible and this is the
one step left interruptible. Either defer it too (the wait is bounded by `SHARD_WATCHDOG_GRACE`, 3 s) or name it in
bound B1/B2.

## Verdict reasoning

No interrupt timing found that loses a server, stops a server not ours, or leaves a claim/root behind *at the
head*. But the single mechanism that makes P6-871-3 hold in production (F1) can be deleted with every case and every
mutation still green — the build's own entry condition ("each probe a case, red before the change") is met only for
the on-disk half of the fix. That is a test that cannot fail for the reason E4's name claims, so this round does not
converge.

VERDICT: NOT CONVERGED
