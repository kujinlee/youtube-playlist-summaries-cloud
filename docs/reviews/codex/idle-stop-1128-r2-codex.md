<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major — An unreadable ledger is given a remedy that immediately fails.**  
Place: [check-idle-stop.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/check-idle-stop.py:330). Claims A and B. **Caused by the round 1 repair.**

For a ledger that cannot be read as a whole, the refusal advises `--from-ledger` without advising repair of the ledger. That command refuses the same ledger. In a scratch Git project, I made `.claude/inflight.jsonl` a directory and ran the ledger reader, refusal formatter, and advised command:

```text
DIRECTORY LEDGER problem: .claude/inflight.jsonl is not a regular file — NOT READ (a pipe would block the hook)
REFUSAL: ... DO: (1) arm a watchdog ... python3 scripts/agent-watchdog.py 30 --from-ledger ...
ADVISED COMMAND exit: 2
⛔ agent-watchdog CANNOT RUN: the in-flight ledger could not be read whole (...): an unread line may be a builder nobody watches. Nothing is being watched.
```

The relevant command in the scratch project was:

```sh
python3 scripts/agent-watchdog.py 30 --from-ledger
```

Smallest fix: distinguish a ledger that could not be read from a discovery failure, give the former a remedy for the named ledger problem, and do not present `--from-ledger` as a working remedy until it is readable.

**CX2-2 — Major — A combined by-name remedy can leave an active builder unwatched.**  
Place: [check-idle-stop.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/check-idle-stop.py:325). Claims A and B. **Caused by the round 1 repair.**

I combined a seen active builder `s` with `r`, whose missing tree was not reached before the ledger deadline. The refusal advised one watchdog for both:

```text
MIXED unread tree: ... In flight ...: s. r: NOT MEASURED ...; may be in flight.
... python3 scripts/agent-watchdog.py 30 s=<scratch> r=<scratch>/missing ...
```

Running that command in the scratch project produced:

```text
ADVISED BY NAME exit: 2
AGENT WATCHDOG: 0 quiet, 1 CANNOT RUN, 1 active.
  active s: last activity 0 min ago
  CANNOT RUN r: the worktree <scratch>/missing is missing. Treat it as NOT WATCHED.
  This watchdog has EXITED. To keep watching the active ones: python3 scripts/agent-watchdog.py 30 s=<scratch>
```

The command was `python3 scripts/agent-watchdog.py 30 s=<scratch> r=<scratch>/missing`, with the actual scratch path substituted. The same problem applies when a `NOT READ` tree remains unreadable; the parenthetical warns that the command exits but does not provide a working remedy for the other builders.

Smallest fix: give independently runnable watch commands for measured and unmeasured or unreadable trees, and give a repair or reassessment step for a tree that cannot be watched.

**CX2-3 — Major — The instruction to end the turn accepts an unrelated watchdog.**  
Place: [check-idle-stop.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/check-idle-stop.py:335). Claims A and B. **Present before the round 1 repair; retained by it.**

With two builders and unread heartbeats, a watchdog watching only one builder satisfies the printed condition “a watchdog you armed is still running,” yet the other builder remains unwatched.

Command:

```sh
python3 - <<'PY'
import importlib.util
s = importlib.util.spec_from_file_location('hook', 'scripts/check-idle-stop.py')
h = importlib.util.module_from_spec(s)
s.loader.exec_module(h)
print(h.watch_message(
    [('alpha', '/trees/a', 'uncommitted changes'),
     ('beta', '/trees/b', 'uncommitted changes')],
    None, 'OSError: permission denied'))
PY
```

Output:

```text
... In flight ...: alpha, beta. The heartbeats were NOT READ ... If a watchdog you armed is still running, say so in one line and end the turn. Otherwise DO: ...
```

Smallest fix: make the advice conditional on knowing that running watchdogs cover **every named builder**, or ask the reader to establish that coverage before ending the turn.

**CX2-4 — Major — The refusal reports absence of a live watchdog from absence of a qualifying heartbeat.**  
Place: [check-idle-stop.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/check-idle-stop.py:317). Claim A. **Present before the round 1 repair; retained by it.**

The watchdog can remain alive and watch a builder when it cannot write its heartbeat. The refusal nevertheless says “No live watchdog.” The command `nl -ba scripts/agent-watchdog.py | sed -n '905,918p'` shows the watchdog’s own behavior:

```text
except (CannotRun, OSError) as exc:
    ...
    "heartbeat NOT WRITTEN ... It still watches, but the Stop hook "
    "... will not count it as a watcher."
```

The scratch mixed-state refusal in CX2-2 printed:

```text
No live watchdog: no fresh heartbeat names the worktree of s, r.
```

A missing, stale, capped-out, or unwritable heartbeat establishes no qualifying coverage; it does not establish that the process is absent. Smallest fix: say only that no qualifying fresh heartbeat was found for the named worktrees.

**CX2-5 — Major — The new refusal test derives an expected command from the code under test.**  
Place: [check-idle-stop.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/check-idle-stop.py:1257). Claim G. **Caused by the round 1 repair.**

The table’s `A` predicate uses `ARM`, the same constant used to construct the refusal. It therefore cannot go red for an incorrect value of that command. This command changes the constant only in the imported module:

```sh
python3 - <<'PY'
import importlib.util
s = importlib.util.spec_from_file_location('hook', 'scripts/check-idle-stop.py')
h = importlib.util.module_from_spec(s)
s.loader.exec_module(h)
h.ARM = 'BROKEN COMMAND'
m = h.watch_message([('s1', '/w/s1', 'uncommitted changes')], None)
print('test predicate A = ARM in message:', h.ARM in m)
print('refusal:', m)
PY
```

Output:

```text
test predicate A = ARM in message: True
refusal: ... DO: (1) arm a watchdog ... BROKEN COMMAND; ...
```

Smallest fix: use the literal expected command in the test and assert the relevant complete remedy text.

## Held

- **H, anchors and pins:** `python3 scripts/check-plan-code.py --anchors .` reported: `every mutation anchor resolves exactly once ... 126 manifests, 11427 entries read`. This checks anchor resolution and manifest counts, not whether every named case kills its mutation.
- **I:** **not a loosening** at the three flagged lines. They rewrite timing documentation; the decision path is unchanged by those lines.
- The changed scripts’ self-tests passed once each: `118/118` for `check-idle-stop.py` and `171/171` for `agent-watchdog.py`. Those results do not resolve the findings above.

## Not checked

- **A:** I exercised the combinations in the findings, but did not print and inspect every combination requested.
- **B:** I exercised `--from-ledger` and the combined by-name command in the scratch project. I did not trial `--set-worktree`, `--done`, and line repair.
- **C:** I did not exhaustively compare all decisions against `49d96eba9`.
- **D:** I inspected the repository callers and the stated single-file bound, but did not independently exercise every folder, file, and entry-cap case.
- **E:** I did not independently establish the timing bounds under load. The round 1 ruling’s directory-listing limitation remains applicable.
- **F:** I searched for several stale deadline descriptions, but did not audit every text in all three requested trees.
- **G:** Beyond CX2-5 and the self-test runs, I did not prove every changed case can go red for its stated reason or is independent of the machine and ordering.
- **H:** I did not run the prohibited mutation sweep or independently establish every mutation’s killer and the growth-row timing.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK ec7a3ce54b17: not a loosening
VERDICT: NOT CONVERGED
