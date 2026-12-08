Reviewed head: a0a2e140df2339d6fdfbb498861007ea54f336de

# fix-848-stop-needs-agent-watch — round 1, CLAUDE half (adversarial)

Subject: `git diff fdcffab1..a0a2e140` (backlog #848). Worktree `.claude/worktrees/review-848-r1cl`, detached at a0a2e140.

## Gates run (each rc read as its own command)

| Command | rc | Result |
|---|---|---|
| `python3 scripts/check-idle-stop.py --self-test` | 0 | 104/104 |
| `python3 scripts/agent-watchdog.py --self-test` | 0 | 99/99 |
| `python3 scripts/check-fixture-variation.py --self-test` | 0 | 67/67 |
| `python3 scripts/check-fixture-variation.py` (the real population) | 0 | OK, 2962 params, 106 exempt |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/check-idle-stop.py` | 1 | **NOT RUN**: the worktree has no `node_modules`, so the harness refused (CANNOT RUN). Treat the manifest sweep as NOT CHECKED by this half. Two hand mutations on a copy are below instead. |
| `ledger_builders(<this worktree>, now)` over the REAL main-checkout ledger (read-only, `--no-optional-locks`) | — | 0.79 s; 3 in-flight builders (build-811-s1b-t11 dirty, fix-847-goal-tree-tray dirty, fix-848 changed 1 min ago); problem None |

## Probe table: adversarial Stop payloads and ledgers

Built in a temp dir outside the repo (`r848_probe.py` in the scratchpad). Each probe runs `check-idle-stop.main(["--hook"], ...)` with a temp HOME and a temp main checkout that holds the ledger, and stubs `gh` to `[]`. Every payload has one live `teammate`.

| # | Ledger | Background shell(s) | rc | Expected | Verdict |
|---|---|---|---|---|---|
| P1 | build-x, dirty | none | 2 | 2 | ok |
| P1b | build-x, dirty | `agent-watchdog.py 30 build-x=<abs build-x>` | 0 | 0 | ok |
| **P2** | build-x, dirty | `agent-watchdog.py 30 r2=<abs build-x-r2>` (another worktree) | **0** | 2 | **FALSE ALLOW** (H1) |
| **P8** | build-x, dirty | a 1000-char command whose pair `b=<abs build-x-r2>` the 1000-char cap cuts to `.../build-x-` | **0** | 2 | **FALSE ALLOW** (H1) |
| P3 | build-x, dirty | `tail -f log.txt \| grep -e agent-watchdog.py -e --from-ledger` | 0 | 2 | false allow (L2, contrived) |
| P3b | build-x, dirty | `agent-watchdog.py 1440 --from-ledger` (wakes after 24 h) | 0 | debatable | M3 |
| P3c | build-x, dirty | `~/other/scripts/agent-watchdog.py 30 --from-ledger` | 0 | 2 | false allow (L2) |
| P4 | as P1 | none, `stop_hook_active: true` | 0 | 0 | ok, not trapped |
| P5c | ONE unreadable line | none | 2 | 2 | ok |
| **P5d** | ONE unreadable line | `agent-watchdog.py 30 z=/elsewhere` (unrelated) | **0** | 2 | **unread ledger excused by an unrelated watchdog** (M2) |
| **P5e** | ONE unreadable line | the block's own remedy: `agent-watchdog.py 30 --from-ledger` | watchdog rc 2, CANNOT RUN | — | **the remedy the block names cannot be satisfied** (M2) |
| P6 | dirty, untouched 5 days | none | 2 | 2 (by design) | blocks once per turn until `--done` |
| P6b | as P6 | none, `stop_hook_active` | 0 | 0 | ok |
| P7 | `build-x/` (trailing slash) | names it without the slash | 2 | — | false BLOCK, safe direction (L3) |
| P7b | relative `.claude/worktrees/build-x` | names the same relative path | 0 | 0 | ok |

A finished shell leaves the payload's `background_tasks`, so an exited watchdog is not counted as live. I checked this against the hook's own log, `~/.claude/idle-stop-log.jsonl`. Shell `b3pqtwodc` was last logged `running` at 12-06 01:02 local. The transcript `24da9b92….jsonl` holds its `<task-notification> … <status>failed</status>` at 09:08Z (01:08 local), and the log has no later observation of it. Unlike teammates, shells do not stay `running` forever. This does not prove a watchdog that exits CANNOT RUN within seconds is never listed, but it is the measured behaviour.

## Findings

### H1 — HIGH — `watched` covers a builder by SUBSTRING. A watchdog over a sibling worktree whose name extends the builder's covers it: a false allow, the defect class #848 fixes
`scripts/check-idle-stop.py:watched`:
```python
return any("--from-ledger" in c or any(f"={n}" in c for n in names) for c in commands)
```
`=/m/.claude/worktrees/build-x` is a substring of `r2=/m/.claude/worktrees/build-x-r2`, so P2 is ALLOWED. This repository names worktrees exactly like that. The live agent list shows `build-811-t3` / `build-811-t3b`, `fold-811-t1-r2` / `fold-811-t1-r2b`, and `fold-822-r2` / `fold-822-r2-finish`. A watchdog armed for one of these silently covers the other. That is the FAILS IF of row 848 ("no live background shell running `agent-watchdog.py` over it … is ALLOWED"). The same mechanism turns the 1000-character command cap into a false allow (P8): a pair cut mid-path to a prefix of a ledger worktree reads as covering it. No case pins a prefix, and no case pins truncation.
**Fix:** parse the command (`shlex.split`). For each `name=path[:transcript]` token, compare `os.path.normpath(path)` exactly against the builder's normalised absolute path and its relpath, and do not match a token that reaches the end of a command at exactly 1000 characters (it may be truncated). Add a prefix-sibling case and a truncated-at-1000 case.

### M1 — MEDIUM — the hook assumes a `--from-ledger` watchdog covers builders added AFTER it started, and it watches none of them
`check-idle-stop.py` treats any live `--from-ledger` command as covering every builder. The docstring states this as a bound: "one started with `--from-ledger` is taken to cover every builder, including one added to the ledger after it started". But `agent-watchdog.py:main` snapshots `ledger_builders` once, before the loop. Take an orchestrator that arms `--from-ledger` for builder A and then spawns builder B. B is never watched, and every stop is allowed while A stays active. This violates row 848's FAILS IF literally: no shell is running the watchdog over B. Writing a bound down does not close it.
**Fix:** have `--from-ledger` re-read `ledger_builders` on each poll and add new ids. The hook's assumption then becomes true, through the same function. Alternatively, have the hook compare the watchdog's start against the ledger entry's `at`, which it cannot read today.

### M2 — MEDIUM — on an unreadable ledger the block names a remedy that cannot work, and any unrelated named watchdog excuses the block
`_unwatched` returns `problem if problem and not commands else None`. So:
- **P5d:** a watchdog over a worktree unrelated to the unread line (`z=/elsewhere`) suppresses the problem, and the stop is ALLOWED. The unread line is exactly what the docstring calls "may be the builder nobody watches".
- **P5e:** the block tells the orchestrator to arm `python3 scripts/agent-watchdog.py 30 --from-ledger`. On that same ledger `agent-watchdog.py:main` raises `CannotRun("the in-flight ledger could not be read whole …")` and exits 2. The armed shell dies at once, so the next turn blocks again with the same advice. The way out that actually works (fix or remove the ledger line) is not named. Nothing traps the session, since `stop_hook_active` passes the continuation (P4/P6b). But it is a nag on every turn with a wrong instruction.
**Fix:** on a `problem`, name the ledger path and the remedy (repair or remove the line). Decide one rule: either a problem blocks until the ledger is readable, or a `--from-ledger` watchdog is the only cover and `--from-ledger` tolerates and names unreadable lines. Add a case for P5d.

### M3 — MEDIUM — any QUIET_MIN counts as cover; `agent-watchdog.py 1440 --from-ledger` satisfies the hook and wakes nobody for 24 h
`_watchdogs` / `watched` never read the window argument (P3b ALLOWED). The incident cost 5 h 26 min, and a watchdog with a 600-minute window reproduces it with the hook satisfied. Row 848's Fix speaks of "`agent-watchdog.py 30 --from-ledger`".
**Fix:** parse argv[0] of the watchdog and accept it as cover only when it is ≤ QUIET_MIN (or a stated ceiling). Add a case.

### M4 — MEDIUM — the 4 s ledger budget is untested, and it does not bound a single entry
- **Hand mutation on a copy:** in `ledger_builders`, I replaced `clock() + budget_s` with `None` (no deadline at all). `agent-watchdog.py --self-test` stayed 98/99; the one failure is an ambient docs-missing case from my copy, not this mutation. `check-idle-stop.py --self-test` stayed 104/104. **The Stop hook's time bound survives removal.** No manifest entry mutates the deadline at the `ledger_builders` call site; the `inflight_builders` deadline case is direct.
- **Bound:** the deadline is checked only before each entry. One entry can still cost `git status` (2 s timeout), and when it is clean `newest_change_ns` walks the whole tree, which has no bound. I measured that walk at 0.06 s on a normal worktree and 2.24 s on the main checkout. So a ledger reaching the 4 s mark can run to about 4 + 2 + walk, before `main_checkout` and the read. That is under the 10 s hook timeout in every case I measured, but the docstring's "bounded by LEDGER_BUDGET_S (4 s)" over-claims.
**Fix:** add a call-site case (a clock that jumps past the budget gives NOT MEASURED through `ledger_builders`), and state the real bound (budget + one entry's git + walk).

### L1 — LOW — in an interactive session the "live agent" precondition is always true
89 teammates stay `running` forever, as the builder's own premise measured. So the watch rule reduces to: any dirty or recent ledger worktree requires a watchdog. That includes the orchestrator's OWN inline worktree and a finished builder whose entry was not `--done` (P6, one block per turn). It is bounded, since `stop_hook_active` passes the continuation, and the docstring states it. The bound would read truer if the docstring said the precondition is vacuous in interactive mode.

### L2 — LOW — the watcher is identified by text alone
Any live shell whose command contains both `agent-watchdog.py` and `--from-ledger` counts as cover. That includes a `grep`/`tail` pipeline (P3) and another project's watchdog (P3c), which reads that project's ledger. Both are contrived. H1's token parse also closes most of them: require argv[0..1] to be `python3 …/agent-watchdog.py` under this checkout's `scripts/`.

### L3 — LOW — path spelling fails safe
A ledger worktree with a trailing slash (P7), or an absolute path that is not spelled as the realpath'd main checkout (macOS `/var` vs `/private/var`), is not recognised as covered. It BLOCKS, which is the safe direction, and costs one continuation. The H1 normalisation fixes this too.

## check-fixture-variation.py — a loosening?

**Net: not a loosening of existing coverage.**
- **Before:** EXEMPT held `check-idle-stop.py:decide_why.doc`, `decide_why.cache_text` and `decide_why.gh`.
- **After:** those three are removed, and `check-idle-stop.py:main.builders` is added.

The three removed exemptions became dead: the new #848 cases call `decide_why` directly with varied payloads, caches and `gh` answers. The gate refuses dead exemptions; I ran the real population and it passes. The one addition exempts a NEW parameter: `main` has one call site, `drive`, which never passes `builders`. That matches the existing `main.argv/gh/home` exemption pattern. The default pass (`ledger_builders`) is exercised end to end by the main and END TO END #848 cases.

## Things checked and found sound

- `stop_hook_active` is honoured before every block path: `_decide` checks it ahead of the watch rule (P4, P6b).
- A usage stop still allows (the self-test case is present and I read it).
- The ledger can only block: `_unwatched` returns ids/problem, and the allow path falls through to (a) unchanged.
- A raising ledger pass is NOT READ, never a crash.
- `--from-ledger` and the hook share `ledger_builders`/`inflight_builders`, so they read the same set at the same instant. M1 is about time, not about the function.
- `--from-ledger` is CANNOT RUN, loud, rc 2, for an unread ledger, an empty set, or a duplicate name (self-test cases plus P5e).
- **Hand mutation:** `problem if problem and not commands` → `problem if problem` is killed by "#848 the same unread ledger with a `--from-ledger` watchdog live → ALLOW". Correct case, by name.

VERDICT: NOT CONVERGED
