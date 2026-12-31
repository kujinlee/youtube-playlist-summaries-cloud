<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — Major — unread heartbeats can be ignored.** [check-idle-stop.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/check-idle-stop.py:360), claims C and E. `_decide` blocks on `found or problem`, but omits `unread`. If the ledger finds no builders and the heartbeat reader raises, rule (a) allows the stop without reporting the failure.

Command, using an injected reader:

```sh
python3 -B - <<'PY'
import importlib.util, sys
s = importlib.util.spec_from_file_location("cis", "scripts/check-idle-stop.py")
m = importlib.util.module_from_spec(s); sys.modules["cis"] = m; s.loader.exec_module(m)
doc = {"background_tasks": [{"type": "teammate", "status": "running", "name": "x"}]}
def broken(_): raise OSError("EACCES")
print(m.decide_why(doc, 0, None, lambda: (0, "[]"),
                   lambda: ([], "/m", None), broken))
PY
```

Output:

```text
('allow', '', {'rule': 'a', 'tasks': [{'id': '', 'type': 'teammate', 'status': 'running', 'description': ''}]})
```

Smallest fix: include `unread` in the blocking condition and render a refusal that does not assume a builder was found.

**CX-2 — Major — actual heartbeat read errors are still reported as absence of a watchdog.** [agent-watchdog.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/agent-watchdog.py:758), claims D and E. An unlistable directory returns an empty set; `_read_beat` and `beat_held` similarly collapse read failures into no coverage. Thus the new exception handler never receives the reason for these failures.

Command:

```sh
python3 -B - <<'PY'
import importlib.util, sys
from unittest.mock import patch
s = importlib.util.spec_from_file_location("wd", "scripts/agent-watchdog.py")
w = importlib.util.module_from_spec(s); sys.modules["wd"] = w; s.loader.exec_module(w)
with patch.object(w.os, "scandir", side_effect=PermissionError("EACCES")):
    print(w.fresh_watches("/unreadable", 0))
PY
```

Output:

```text
set()
```

With a builder, that result produces “no fresh heartbeat names its worktree,” although the directory was not read. Smallest fix: distinguish missing or invalid heartbeat data from operational read errors, propagate the latter with their reason, and retain refusal.

**CX-3 — Major — the reserve can be consumed by a walk already in flight.** [agent-watchdog.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/agent-watchdog.py:254), claims A and B. `os.walk` obtains a directory listing before the per-entry deadline check. A listing started before 3.5 seconds can finish after 4 seconds; the heartbeat scan then has no reserve. The same unchecked operation prevents the stated hard total bound. This is an injected-clock demonstration of that path:

```sh
python3 -B - <<'PY'
import importlib.util, sys
from unittest.mock import patch
s = importlib.util.spec_from_file_location("wd", "scripts/agent-watchdog.py")
w = importlib.util.module_from_spec(s); sys.modules["wd"] = w; s.loader.exec_module(w)
t = [3.4]
def slow_walk(*a, **kw):
    t[0] = 4.1
    yield "/w", [], []
with patch.object(w.os.path, "isdir", return_value=True), \
     patch.object(w, "gitdir_of", return_value="/git"), \
     patch.object(w.os, "stat") as st, \
     patch.object(w.os, "walk", side_effect=slow_walk):
    st.return_value.st_mtime_ns = 0; st.return_value.st_size = 0
    try: w.observe(w.Watch("x", "/w"), 3.5, lambda: t[0])
    except w.CannotRun as e: print("walk ended at", t[0], str(e))
PY
```

Output:

```text
walk ended at 4.1 the walk of /w passed its time budget
```

The source itself records a 354–363 ms listing for 200,000 entries. I did not measure how often a listing exceeds the remaining reserve under ordinary load. Smallest fix: make directory enumeration interruptible or separately bounded, accounting for cleanup before allocating the heartbeat reserve.

**CX-4 — Major — shortening the ledger deadline introduces false refusals.** [check-idle-stop.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/check-idle-stop.py:504), claim C. A clean, quiet ledger entry reached between 3.5 and 4 seconds was formerly measured and omitted. It is now `NOT MEASURED` and requires a heartbeat, so an otherwise rightly allowed stop can be refused.

Command:

```sh
python3 -B - <<'PY'
import importlib.util, sys
s = importlib.util.spec_from_file_location("wd", "scripts/agent-watchdog.py")
w = importlib.util.module_from_spec(s); sys.modules["wd"] = w; s.loader.exec_module(w)
entries = [{"id": "clean", "worktree": "/w"}]
for deadline in (3.5, 4.0):
    print(deadline, w.inflight_builders(entries, 10000, 1800, lambda _: True,
          lambda _: False, lambda _: 0, clock=lambda: 3.6, deadline=deadline))
PY
```

Output:

```text
3.5 [('clean', '/w', "NOT MEASURED within the ledger pass's time budget")]
4.0 []
```

Smallest fix: preserve the prior classification opportunity while protecting heartbeat time, for example by restructuring or overlapping the reads with bounded cleanup; retain a regression for a clean entry reached in this interval.

**CX-5 — Major — mixed refusal messages omit the heartbeat error or give conflicting advice.** [check-idle-stop.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/check-idle-stop.py:307), claim E. When the ledger is unreadable and no readable builder has a worktree, the `problem` branch drops `unread` entirely. When a worktree-less builder is present and heartbeats are unread, the message tells the reader to end the turn if an armed watchdog is running, then says the builder is not watchable and requires repair. A running watchdog cannot cover that builder.

Command:

```sh
python3 -B - <<'PY'
import importlib.util, sys
s = importlib.util.spec_from_file_location("cis", "scripts/check-idle-stop.py")
m = importlib.util.module_from_spec(s); sys.modules["cis"] = m; s.loader.exec_module(m)
for found, problem in [([], "bad ledger"), ([("x", "", "NOT WATCHABLE")], None)]:
    print(m.watch_message(found, problem, "OSError: EACCES"))
PY
```

Relevant output:

```text
... the in-flight ledger could not be read whole (bad ledger) ... DO: repair or remove the unreadable line(s) ...
... heartbeats were NOT READ (OSError: EACCES). If a watchdog you armed is still running, say in one line that they were NOT READ, and end the turn ... NOT WATCHABLE: x ... no watchdog can watch it. DO: ... --set-worktree ...
```

Smallest fix: report each independent problem unconditionally and give the end-turn advice only after excluding unread-ledger and not-watchable repairs.

**CX-6 — Minor — timing documentation and the new integration case overstate their guarantees.** [agent-watchdog.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/agent-watchdog.py:735) still says the hook passes the ledger deadline to `fresh_watches`; it now passes the later deadline. Its walk comment also still describes two seconds of slack. The new reserve case uses a real Git repository and real lock/heartbeat operations, while its fake `slow_status` advances the clock by exactly the timeout and models no cleanup or delayed directory listing.

Command:

```sh
rg -n 'hook passes its ledger|2 s of slack|git", "init"|def slow_status|def release|def beat' \
  scripts/agent-watchdog.py scripts/check-idle-stop.py
```

Relevant output:

```text
scripts/agent-watchdog.py:238: ... hook's 2 s of slack ...
scripts/agent-watchdog.py:735: ... the hook passes its ledger pass's ...
scripts/check-idle-stop.py:1277:    subprocess.run(["git", "init", "-q", wt848], check=True)
scripts/check-idle-stop.py:1293:        def release():
scripts/check-idle-stop.py:1299:        def beat(...)
scripts/check-idle-stop.py:1397:        def slow_status(_wt, timeout_s=0.0):
```

Smallest fix: update the comments and add deterministic cases for cleanup and enumeration overruns, using injected discovery and heartbeat operations.

## Held

- **A:** Main-checkout discovery deducts the documented drain from the time passed to its subprocess; status calls receive the remaining ledger time. The overall hard-bound claim fails as described in CX-3.
- **B:** The ordinary-case frequency of reserve exhaustion was not established. CX-3 demonstrates a path that consumes it.
- **C:** Missing, stale, dead-process and other-worktree heartbeats still provide no coverage in the inspected reader. CX-1 and CX-4 refute the requested outcomes for unread heartbeats and previously allowed stops.
- **D:** Repository search found the production caller in `check-idle-stop.py` and test callers in `agent-watchdog.py`. Partial results are discarded on the deadline exception, but operational read failures remain collapsed to an empty set, per CX-2.
- **E:** I printed the combinations of no builder, a named builder, a worktree-less builder, and both together, each with and without a ledger problem and heartbeat error. CX-1, CX-2 and CX-5 identify failures.
- **F:** CX-6 identifies stale descriptions in the changed files.
- **G:** Both self-tests passed: `116/116` for `check-idle-stop.py` and `170/170` for `agent-watchdog.py`. Passing does not establish the independence or mutation sensitivity claimed; see CX-6.
- **H:** `python3 scripts/check-plan-code.py --anchors .` reported: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11425 entries read under .`
- **I:** **Not a loosening** at the flagged deadline rewrite: it moves the ledger deadline earlier, and I found no formerly refused stop that this path now allows.

## Not checked

- **A–B:** I did not measure filesystem stalls or reserve-exhaustion frequency on the owner’s workload.
- **C–D:** I did not exhaust all filesystem race conditions.
- **F:** I did not establish that every historical document under the requested directories was updated; historical reviews also describe earlier behaviour.
- **G–H:** I did not run a mutation sweep or independently execute every changed mutation. Anchor and pin validation does not prove that each named case kills its mutation or validate the growth estimate.
- **I:** The answer covers the flagged path; it does not assert that every unrelated gate in the repository was audited.

## Loosening answers
LOOSENING-CHECK ec7a3ce54b17: not a loosening
VERDICT: NOT CONVERGED
