Reviewed head: 11f01c7ec7335cb633f70927d3beb7197f12f3fc

# Backlog #1128, the Stop hook keeps time for the heartbeats: round 3 (Claude alone)

"The fold" is `b37ed2e0f..11f01c7ec`. "Old" is `49d96eba9`. All trials ran in one scratch git project, with real
worktrees and real watchdogs started from the printed commands. `TMP` stands for the scratch folder.

## Findings

### CL3-1 — Major — caused by the fold: one seen builder can end the watch of the other seen builders

`scripts/check-idle-stop.py`, `watch_message`: `todo.append(watch(seen))`. All seen builders share one command by name.
`agent-watchdog.py` splits a pair at the first `=` and its path at the first `:`. So a worktree path with a colon, or an
id with `=`, makes the whole command exit 2. `session-state.py` accepts both without a word. The "if that answers
CANNOT RUN" text is printed only for builders that were not read, so nothing says what to do.

Two seen builders, `good` and `col` (worktree `TMP/proj-w/co:lon`). The printed command was run, then the hook again:

| version | printed command | command | hook afterwards |
|---|---|---|---|
| `49d96eba9` | `agent-watchdog.py 30 --from-ledger` | runs | exit 0 |
| `b37ed2e0f` | `agent-watchdog.py 30 --from-ledger` | runs | exit 0 |
| `11f01c7ec` | `agent-watchdog.py 30 good=TMP/proj-w/good col=TMP/proj-w/co:lon` | exit 2 | exit 2 |

```
CANNOT RUN col: the worktree TMP/proj-w/co is missing. Treat it as NOT WATCHED.
This watchdog has EXITED. To keep watching the active ones: python3 scripts/agent-watchdog.py 30 good=TMP/proj-w/good
```

The same with the id `a=b`: `CANNOT RUN a: the worktree b=TMP/proj-w/eq is missing`, exit 2, `good` unwatched.

How much it matters: such names are rare, and the watchdog's own output gives the command that watches `good`. No
command by name can watch the other one; its worktree must move, or its id must change. This is the class of CX2-2 (one
builder's remedy takes the watch from another), now among the seen builders.

### CL3-2 — Major by the brief's bar (a false statement) — not caused by the fold: "No fresh heartbeat names the worktree of X" is said while one does

The sentence is printed whenever nothing COVERS the builder. Cover also needs a held lock and a window of at most 30
minutes. The docstring of `check-idle-stop.py` defines FRESH as "within agent-watchdog's BEAT_FRESH_S = 3 polls, 180 s"
and names the lock and the window as further conditions.

- `agent-watchdog.py 60 a=TMP/proj-w/a` is running. Its file:
  `{"pid": 84391, "quiet_min": 60.0, "updated_at": 1798671835.37, "watches": ["TMP/proj-w/a"]}`. The hook: exit 2,
  "No fresh heartbeat names the worktree of a."
- A 30-minute watchdog killed by SIGKILL 3 s earlier leaves its file. The hook: the same sentence.

The decision and the remedy are right in both; only the sentence is false. Old and `b37ed2e0f` say "no fresh heartbeat
names" too. The ruling of round 2, item 5, chose this sentence; these two states are new evidence. "No heartbeat that
counts names …" would be true.

### CL3-3 — Minor — caused by the fold: the ledger remedy has no way out when a listed builder cannot be watched

After a slow discovery the refusal says to "watch by name each builder it lists that is not named here". With a ledger
of `good`, `two` and `gone` (its worktree deleted; the hook itself skips such an entry), and git slowed by 3 s:

```
The in-flight ledger was NOT READ whole: the main checkout could not be named (… (exit 124: timed out after 2.37228s))
python3 scripts/agent-watchdog.py 30 good=… two=… gone=…   -> exit 2
CANNOT RUN gone: the worktree TMP/proj-w/gone is missing.
```

Minor, because the reader composes this command, and "each watchdog as its own job" can be read as one per builder.

### CL3-4 — Minor — caused by the fold: "the file it names" is not there from a linked worktree

`session-state.py`, run in a linked worktree, prints `IN-FLIGHT LEDGER (.claude/inflight.jsonl)` and the entries of the
main checkout's ledger. In that worktree `os.path.exists(".claude/inflight.jsonl")` is False. The remedy sends the
reader to that file for each builder's path.

### CL3-5 — Minor — caused by the fold: the condition of the correction is not covered

In `sentences`, the letters M and R begin at `--set-worktree`. In a scratch copy, "if that answers CANNOT RUN, correct
the path" was changed to "if that runs, correct the path", and in another trial dropped: 118/118 pass both times.
Dropping the whole correction does go red. So the builder's statement holds for the two commands, not for the words
that say when to use them.

### CL3-6 — Minor — not caused by the fold: "end the turn" does not ask for a window the hook accepts

With `agent-watchdog.py 60 a=…` running and the heartbeat folder readable, the hook refuses (exit 2). With the folder
unlistable it says "If a running watchdog names EVERY builder listed here, say so in one line and end the turn". That
60-minute watchdog satisfies the sentence, though the rule does not count it.

### CL3-7 — Minor — `--done -x` fails for an id that begins with a dash

`session-state.py: error: argument --done: expected one argument`, exit 2. `--set-worktree -x <PATH>` works. As far as I
found, only a ledger edited by hand can hold such an id. The fold is the first to print the command with the id filled in.

**Rounds.** CL3-1 is a finding caused by the fold, in the refusal's text. The ruling of round 2 says that an
architecture review is owed in that case.

## Held

- **A.** All 190 combinations of builders, ledger problems and heartbeats were printed, and 12 kinds read in full. No
  contradiction inside a text. The one false sentence found is CL3-2.
- **B.** Worktree paths with a space, a quote, `$HOME` or a leading dash, and an id with a space: the printed command
  runs, and the next stop passes. A worktree without `.git`, or with a folder that cannot be listed: its command alone
  exits 2, `good` stays watched. `--set-worktree` with a right path, then the command: exit 0. `--done`: exit 0. A
  builder without a worktree, repaired: exit 0. A bad ledger line removed: exit 0. A ledger that is a directory, a
  symlink or too large, and no main checkout: the problem is named and the stop refused.
- **C.** 855 states run through `main` of both versions, on the same worktrees: 15 sets of builders, 3 ledgers, 10 kinds
  of heartbeat, up to 8 clock speeds. 44 stops that old refused are now let through. In every one the clock is slow, the
  ledger is whole, and a live fresh heartbeat names every builder: the change the rulings accept. No other.
- **D.** "end the turn" is printed exactly when unread heartbeats are the one obstacle (see CL3-6 for what it asks).
- **E.** 8 builders, a running watchdog, each `git` call slowed by 0, 0.3, 0.7, 3 and 30 s. Longest run of the whole
  hook: 3.63 s idle; 3.71 s with 24 busy processes (load 22). Up to 0.7 s the heartbeats still cover (exit 0). From 3 s
  discovery gives up and the stop is refused, in at most 3.06 s.
- **F.** No constant `ARM` is left, and no document outside the historical records gives `--from-ledger` as the refusal's
  advice. What is left describes that mode of the watchdog.
- **G.** Red in a scratch copy, through the table case: the ledger remedy dropped or reworded, the whole correction
  dropped, EVERY changed, the heartbeat sentence changed, `--from-ledger` put back. The four entries of
  `check-idle-stop.json` that this branch adds or renames for #1128 fail through the case they name. The expected texts
  are literals. In the worktree: 118/118 and 171/171 pass.
- **Records.** `check-plan-code.py --anchors .` exits 0. The pins 105 and 158 equal the manifests. The growth row's
  counts (three and two) match the diff.
- **H. No gate is loosened by the fold.** `_unwatched`: one text changed, the same values returned. `_decide` and `main`:
  not changed by the fold. `watch_message`: words only. One mutation replaced (the retired advice), its count kept. The
  branch as a whole lets through only the 44 states of C.

## Not checked

- The two new entries of `agent-watchdog.json` were read, not run. No full mutation run, as the brief says.
- Claim C with a slow clock was compared for the heartbeat kinds fresh, one builder only, and unlistable; the other
  kinds with a normal clock.
- A single directory with hundreds of thousands of entries, and a slow disk, were not timed.
- One earlier run of the table for C was thrown away: another trial of mine had replaced its project. The numbers above
  come from a complete new run in four parts.

VERDICT: NOT CONVERGED
