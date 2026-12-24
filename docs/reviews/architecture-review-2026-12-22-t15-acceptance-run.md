# Architecture review (Phase 6, on thrashing) — explain wave 2 Task 15, the acceptance run

**Date:** 2026-12-22. **Convened by:** the round-3 coordinator ruling
(`docs/reviews/coordinator/explain-w2-t15-r3-coordinator.md`), after rounds 1, 2 and 3 each found a defect in the
previous round's fix, in one component. **Subject:** `scripts/check-explain-waves.py` at head `7b69afe51` — `served()`
and the teardown under it, and `accept_wave2()`'s mapping of a failure to a word and an exit code.
**Nothing in `scripts/` was edited.** No ADR is reopened: `CONTEXT.md` and `docs/adr/` say nothing about this
component (searched for the server's name, claim, daemon, teardown).

**Shape copied from** `docs/reviews/architecture-review-2026-12-18-goal-tree-derive-seam.md`. The brief named
`architecture-review-2026-12-19-task-order-gate.md` as the model; that file does not exist in this worktree.
`scripts/check-review-decision.py` answers CANNOT RUN for this subject (recorded in the round-3 ruling), so the
thrashing call rests on the rulings' per-finding evidence, restated in §2.1.

The one test (`docs/review-method.md` → *The stop condition*): **can a redesign remove it?**

---

## 1. Summary — verdict per component

| Component | Verdict | In one line |
|---|---|---|
| **1. Process ownership** (`served()` and its teardown) | **REDESIGN** | The run identifies its server by three after-the-fact lookups. The server already offers a parent-written claim; the run does not use it. Use it, hold the start process, never SIGKILL it. |
| **2. Outcome mapping** (`accept_wave2()`) | **REDESIGN (small)** | There is no seam. Three observations are caught at three call sites and smuggled into the items as sentinels; an exception class nobody listed exits 1, which is the code for NOT MET. |
| **3. r3 CL-1, CL-5, CL-6** | **FIX** | Editorial; no mechanism behind them. Carried in the build list. |

The two shapes proposed in the brief for component 1 are both **refuted by measurement**: there is no foreground mode,
and a process group does not contain the daemon (§2.3).

---

## 2. Evidence

### 2.1 The identity chain — each round's finding came from the previous round's fix

| Round | Finding | What the fold added | What the next round found in it |
|---|---|---|---|
| r1 | Codex CX-4: the start ran outside `try/finally`, so a start that raised skipped the teardown | start moved inside `try`; teardown is `--stop`, then SIGTERM on the pid printed by the start | r2 CX-2 |
| r2 | Codex CX-2: a start killed on timeout prints no pid and wrote no record, so both lookups find nothing and the daemon survives | `end_owned(tree_id)`: an `lsof` sweep of every process whose working directory is the tree; a `started` flag to gate it; a guard for "the tree holds this instrument's own directory" | r3 CL-3, CL-4 |
| r3 | Claude CL-3: the own-directory guard is uncovered. CL-4: `started = True` whatever the start's rc | (not folded — this review) | — |

Every row is the same question answered a new way: *which process is the server this run started?*

### 2.2 The teardown today holds three identities, none of them the run's own

`scripts/check-explain-waves.py:262-288`:

```
out, started, tree_id = "", False, os.stat(tree)   # r2 CX-2: WHICH directory the tree is, before anything runs
...
    rc, out = child([SERVER], port, 120)
    started = True
...
    stopped = child([SERVER, "--stop"], port, 30)[0] == 0      # identity 1: the record the DAEMON wrote
...
    m = re.search(r"\(pid (\d+)\)", out)                        # identity 2: the pid the start PRINTED
...
    if not (started and stopped):
        ... else end_owned(tree_id))                            # identity 3: whoever has the tree as cwd (lsof)
```

Identity 1 exists only once the daemon has bound and written its record. Identity 2 exists only if the start finished.
Identity 3 names processes by a property anything can share, which is why it needed a guard, which is CL-3.
`started = True` (:265) is set for any return, so `started and stopped` is `stopped` alone (CL-4).

And the start is run by `subprocess.run(..., timeout=timeout)` (`run_child`, :239-242; `world_child` the same), which
**SIGKILLs the start's parent on a timeout**. That is the root: the one process that knows the child's pid is the one
the run kills.

### 2.3 The two proposed shapes do not work — measured

All runs: the worktree's real `scripts/explainer-serve.py`, a temp HOME, a temp `EXPLAINER_SERVE_ROOT`, an ephemeral
port. Every server was ended and the port confirmed silent; no process from this worktree's server script remains.

**No foreground mode exists.** `scripts/explainer-serve.py:11788-11791` — the argument parser has `--stop`,
`--status`, `--self-test` and a suppressed shard flag. The bare command is `start()` (:4154), which forks and whose
child calls `os.setsid()` (:4187).

**A process group does not contain the daemon.** Start launched with `start_new_session=True`:
start pid and group 27282; daemon pid 27298, group 27298, session 27298. `killpg(27282)` → `ProcessLookupError`, and
the port still answered. The daemon left the group by design.

### 2.4 The server already has the ownership mechanism — under a name the run never used

Backlog #863 / #888 (two earlier Phase 6 reviews of the server's own self-test teardown) built it:
`CLAIM_ENV = "EXPLAINER_SERVE_CLAIM"` (`explainer-serve.py:2033`). When set, the start's **parent** writes
`{pid, token, stamp}` to that path right after the fork (`fork_claimed` :2254 → `claim_child` :2239), with SIGINT
deferred across fork → claim (`interrupts_deferred` :2216). `read_claim` (:2302), `end_group` (:2137, TERM then KILL,
checked against the stamp) and `end_server` (:2153) consume it.

Measured: with the claim set, the claim's pid is the daemon's group leader; `end_server(Server(pid, token, stamp, "",
0), None)` returned `('alive', 'gone')` and the port fell silent. Importing the server script as a module took 0.07 s
and wrote nothing under HOME, so the run can **borrow** these functions rather than write a second copy.

### 2.5 The claim alone is not enough — the kill must change too

50 starts each, the start signalled after t = 0.280 … 0.525 s (5 ms steps), then 1.2 s wait:

| Signal sent to the start on timeout | nothing forked or child reaped | claimed, alive (ended by the claim) | **unclaimed, alive** | start finished first |
|---|---|---|---|---|
| **SIGKILL** (what `subprocess.run(timeout=)` does) | 20 | 10 | **4** | 16 |
| **SIGINT**, then wait up to 15 s | 26 | 7 | **0** | 17 |

The four SIGKILL leaks are the server's documented bound B1: `claim_child` runs `ps` to stamp the child before it
writes the claim, and a parent killed in that span leaves a live server nobody can name. An earlier 20-run grid found
3 more (t = 0.36–0.38 s). SIGINT is deferred across exactly that span, so the start either writes the claim or reaps
the child before it dies. *Bound of the measurement: 0 in 50 is consistent with a true rate up to about 6%; the
mechanism (the deferral, quoted above) is the argument, the grid is its check.*

### 2.6 The claim needs `ps`, and the wave-2 world does not have it

With PATH holding only `python3 git node sh` — `WAVE2_ALLOW` (`check-explain-waves.py:1469`) — and the claim set:

```
FAIL: forked pid 27335 but could not claim it in .../claim (ps could not stamp it); reaped it. NOT RUNNING.   rc 1
```

No server, no leak; the failure is loud. But the redesign cannot work in the acceptance world until the start can
reach `ps`. `mkt_isolate.build_world` builds `bin/` as one symlink per allow-listed name (`mkt_isolate.py:204-217`).

### 2.7 Outcome mapping — no seam, and a collision on exit code 1

`accept_wave2()` has a catching wrapper, `item(n, judged)`, that maps `NotRun`/`OSError` to NOT RUN. The three
observations the items depend on are computed **outside** it, each with its own `try/except`, each leaving a sentinel:

| Lines | Observation | Sentinel read later |
|---|---|---|
| :2599-2604 | the generator | `gen_err`, `rc = None` |
| :2610-2615 | serve and drive | `obs["not_run"]`, `obs["no_server"]`, and `page=page or ""` |
| :2621-2625 | the items' scratch | `no_scratch` |

Each item then re-derives which sentinels apply to it (`:2616-2618`). r1 CX-5, r1 CL-3, r2 CX-4 and r3 CL-2 are each
one cell of that hand-written table: r3 CL-2 is `page or ""` (:2610) turning "the generator did not run" into item 7
**NOT MET** where item 3, reading `gen_err`, says NOT RUN.

Any exception class not listed is a traceback. Measured: `accept_main` with an `accept` that raises `ValueError` →
**exit 1**. The docstring (:2565) gives 1 to "an item is NOT MET". A crash and a judged failure share a code, and the
spec's item 7 says "CANNOT RUN … is rc 2 and is a failure, never a pass" — nor, by the same reasoning, a verdict.

### 2.8 What the spec and plan require

Spec `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md`, done item 7: *"The wave-1 server, started
in the staged world, answers `/backlog-table` with the page of item 2. FAILS IF the response is not 200 or its body is
not that file. CANNOT RUN (no free port, no server file) is rc 2 and is a failure, never a pass."* The plan's Task 15
(plan line 1201 on) says "the wave-1 server" and "no free port, or no server file → rc 2 CANNOT RUN".

Neither names `--stop` or any teardown. **The start must stay the shipped CLI in the staged world; the teardown is the
instrument's to choose.** This is what rules out adding a `--foreground` flag as the answer (§3.3).

---

## 3. Recommended shape

### 3.1 Component 1 — `served()` is the one owner, by claim

- `served()` starts the server itself with `Popen` and keeps the handle. It passes `EXPLAINER_SERVE_CLAIM` = a path
  it chose, unique to this call, outside the tree and the page root.
- On a start timeout it sends **SIGINT** and waits a bounded time (longer than the server's `ps` timeout plus a reap).
  SIGKILL only after that, and that escalation is reported as CANNOT RUN whatever follows.
- One teardown path, unconditional, no flags: (1) signed `--stop`, as an adopter would; (2) read the claim; if it names
  a process whose stamp still matches, end its group and **wait**, through the server's own borrowed `end_server`;
  (3) `socket_answers(port)` is the **reporter**, never a killer — still answering is rc 2, as `outlived` is today.
- No claim and a silent port means nothing was forked. No claim and an answering port is CANNOT RUN, rc 2, naming it.

**Replaces:** the `started` flag; the `(pid N)` regex and its SIGTERM; `end_owned`, `owned_pids`, `_cwd_table`; the
own-directory guard; `run_child`/`world_child` as the way the *start* is run (they stay for every other child).
**Server code changed: none.**

### 3.2 Component 2 — an observation is a value that carries its own NOT RUN

- `attempt(fn)` returns either the result or a carried `NotRun` (it catches `NotRun` and `OSError`, once).
  `need(x)` returns the result or re-raises the carried `NotRun`. Items call `need()` **inside** `item`, so a failed
  observation reads NOT RUN on every item that depends on it, by construction.
- One outer seam in `accept_main`: any exception that reaches it prints `CANNOT RUN: <class>: <message>` and returns
  **2**. It never returns 0 or 1 from a handler (`check-ratchet-contract.py` R2 forbids a handler that returns success).

**Replaces:** the three `try/except` blocks at :2599-2625 and the sentinels `gen_err`, `obs["not_run"]`,
`obs["no_server"]`, `no_scratch`, `page or ""`.

### 3.3 Rejected

| Shape | Why not |
|---|---|
| Add `--foreground` to the server | Zero windows, but it changes the shipped wave-1 subject (its own suite, manifest and pinned counts; two Phase 6 reviews on its teardown) and item 7 would then test a start path no adopter uses. |
| `Popen` in its own process group, kill the group | Measured not to contain the daemon (§2.3). |
| Keep `end_owned`, cover CL-3 and fix CL-4 | That is round 4 of the same question. The `lsof` sweep still names processes by a shared property. |
| Claim, but keep `subprocess.run(timeout=)` | Measured: 4 of 50 unclaimed live servers (§2.5). |

### 3.4 Ordered build list — test first, one commit per step

Each step: write the case, watch it go red for the reason its name states, then build. Cite mutations by `name`.
Never `--wave 1 --run`; never the full `--mutate`; servers only under a temp HOME on an ephemeral port.

1. **r3 CL-1 first — it makes the mutation control red.** Move `listed = _shipped_suites(REPO)` (:3688) inside its
   case's lambda and drive it over a fixture the case builds (a `git init`ed tree or a stand-in), not `REPO`. Proof:
   the self-test passes in a copy of the tree with no `.git` (what `check-plan-code`'s staged tree is).
2. **Borrow, do not copy.** Load `explainer-serve.py` as a module the way this file already borrows others; take
   `CLAIM_ENV`, `read_claim`, `Server`, `end_server`. Case: the borrowed names exist and a claim written by a real
   start round-trips through `read_claim`. If a name is gone the case fails naming it (never a silent fallback).
3. **`STANDIN_SERVER` (:2659) writes a claim** when `EXPLAINER_SERVE_CLAIM` is set, in the server's format, from the
   parent side. Case: the stand-in's claim reads back through the borrowed `read_claim`.
4. **Decide `ps` for the start (§4, D1) and build it.** Case: in a world without `ps`, the acceptance is CANNOT RUN,
   rc 2, quoting the server's "could not claim" line — not item 7 NOT MET.
5. **`start_owned(...)`: Popen, claim path, SIGINT-then-bounded-wait on timeout.** Cases, on the stand-in with a
   seam for the clock: a start that outlives its timeout is sent SIGINT, not SIGKILL; a stand-in that ignores SIGINT
   is escalated and the run says CANNOT RUN; a start that exits nonzero yields its rc and output unchanged.
6. **The one teardown.** Cases: a failed `--stop` still ends the claimed server and waits for it; a start interrupted
   after the claim leaves nothing alive; no claim + silent port ends nothing and says nothing; no claim + answering
   port is CANNOT RUN rc 2; a claim whose stamp no longer matches (a reused pid) signals nobody.
7. **Switch `served()` to steps 5-6; delete** `started`, the pid regex, `end_owned`, `owned_pids`, `_cwd_table`, the
   own-directory guard, and their cases. **Retire** the mutations named `w2 Task 15 r2 CX-2: …` (four), and
   **re-anchor** `w2 Task 15 r1 CX-4: a server start that raises skips the teardown` and the wave-1 `backlog #789 …
   teardown …` mutations that anchor inside `served()`; run `check-plan-code.py --anchors .` after. **Add** one
   mutation per case of step 6, plus "the timeout sends SIGKILL" and "the claim env is not passed".
8. **`attempt` / `need`.** Cases first, each driving the producer at two inputs in one case: the generator raising
   `NotRun` and raising `OSError` → items 2, 3 **and 7** NOT RUN, rc 2 (this is r3 CL-2); serve failing → 7 and 3;
   scratch failing → 1, 4, 5, 6. Then replace :2599-2625. The existing `r1 CX-5` and `r2 CX-4` cases must stay green
   unchanged; their three mutations re-anchor onto `attempt`.
9. **The outer seam in `accept_main`.** Case: an `accept` raising a class nobody names (`ValueError`) is rc 2 with a
   `CANNOT RUN` line, never 1. Mutation: the seam returns 1.
10. **One real-server case** (the only one): the shipped server, started through `served()` with a temp HOME, is gone
    after the block and its claim named it. It is NOT RUN, named, where `ps` or `lsof` is missing.
11. **r3 CL-5.** Remove or correct "20 cases fail under a long TMPDIR": not reproducible. Name the one that does —
    `closure_fetch: a CANNOT RUN closure (an unknown component) is NOT RUN, naming why`, from `d7f7e3f05` — and file
    it as its own backlog row; it is not this task's.
12. **r3 CL-6.** In the round documents and the commit messages of this task, cite mutations by `name`, not by index
    (rounds mixed 0-based and 1-based). Then update the pinned counts and the `sweep-growth.jsonl` row; run
    `--self-test`, `check-plan-code.py --anchors .`, and `--mutate` with `--only` for this script's changed mutations.

**Cost:** twelve steps; no server change; a net removal of code in `served()`'s teardown. Sweep cost should fall
(four `lsof`-driven mutations retired); state the measured row, do not predict it.

---

## 4. What is not decided

| # | Question | Recommendation |
|---|---|---|
| D1 | How the start reaches `ps` in the wave-2 world | Add `ps` to the bin of **the start child only**, not to `WAVE2_ALLOW`: widening the allow list changes what items 1-6 can reach. Reversible; the builder may proceed on it. |
| D2 | The SIGINT wait before escalating | Longer than the server's `ps` timeout plus a reap; the builder reads the constant from the borrowed module rather than writing a number. |
| D3 | Wave 1's `_stop_ours` (listening socket + cwd) is a third teardown mechanism | Leave it. It was not in the thrashing chain; moving it is a separate slice, filed, not folded. |

**Decided in this task and not written down anywhere** (the question no tool asks):

- `EXPLAINER_SERVE_CLAIM` becomes a contract with a second consumer. The server's comment at :4173 says it is "named
  only by the self-test's `suite_servers()`". That comment and the server's docstring become false the day step 7 lands.
- Item 7's teardown is the instrument's choice, not the spec's (§2.8). Nothing records that reading.
- Round 2 widened item 6 to every shipped suite, while the wave's own `w2-suites-fresh` target stays narrower.
- Exit code 1 has meant both "judged NOT MET" and "crashed" since Task 15 began.
- The acceptance start depends on `ps`; with the claim it becomes a hard dependency, loud when missing.

**Residuals the redesign keeps, stated:** an unclaimed server if the escalation to SIGKILL lands inside fork → claim
(reported as CANNOT RUN, and the port reporter still catches it); the run itself being SIGKILLed from outside.

---

## 5. Stop condition for the redesign's own review

The redesign has **failed**, and its review stops and returns here rather than folding, if a round observes any of:

1. A path on which a server the run started is alive after `served()` exits and the run's rc is not 2 naming it.
2. A new identity lookup in the teardown — `lsof`, a pid file, a regex over the start's output, a working-directory
   test — or a boolean that gates a teardown branch.
3. A `try/except` around an observation inside `accept_wave2`, or a sentinel an item reads to decide its own word.
4. Any acceptance path that exits 1 without an item reading NOT MET.
5. A change to `scripts/explainer-serve.py`.

Findings that are none of these are ordinary and fold under the round cap. A finding caused by a fold of the redesign
that is not one of the five is **not** thrashing by itself: answer *mechanism or branch coverage* per finding.
