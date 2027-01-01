<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX2-1 — Major — agenda log can become a blocking pipe between reads

**Place:** [check-stalled-work.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1123/scripts/check-stalled-work.py:867)

**Claims C and D.** The path check runs once, before `agenda_gap()` reads the log. `newest_plan()` then opens the path again without checking it. If the path is replaced by a FIFO between those reads, the second open blocks. The docstring’s claim that such a path raises before it is opened is therefore not true under replacement.

I forced that transition in a scratch directory by substituting an `agenda_gap` that replaces the checked file with a FIFO and returns a gap. A timer interrupted the second open:

```text
$ python3 -B - <<'PY'
import tempfile, os, pathlib, importlib.util, sys, types, signal
with tempfile.TemporaryDirectory(prefix='review1123-', dir='/tmp') as d:
    os.environ['HOME'] = os.environ['TMPDIR'] = d
    def load(n, p):
        s = importlib.util.spec_from_file_location(n, p)
        m = importlib.util.module_from_spec(s)
        sys.modules[n] = m
        s.loader.exec_module(m)
        return m
    m = load('stalled', 'scripts/check-stalled-work.py')
    gt = load('goal_tree', 'scripts/goal-tree.py')
    p = pathlib.Path(d) / 'agenda-log.jsonl'
    p.write_text('')
    def gap(snap, path):
        path.unlink()
        os.mkfifo(path)
        return 'new plan'
    proxy = types.SimpleNamespace(agenda_gap=gap, read_agenda_log=gt.read_agenda_log,
                                  agendas=gt.agendas)
    def interrupt(*_):
        raise TimeoutError('blocked opening FIFO')
    signal.signal(signal.SIGALRM, interrupt)
    signal.setitimer(signal.ITIMER_REAL, 0.2)
    try:
        m.newest_plan({}, p, proxy)
    except Exception as e:
        print(type(e).__name__ + ':', e)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
PY
Malformed: agenda-log.jsonl NOT READ (TimeoutError: blocked opening FIFO)
```

**Smallest fix:** Open the log nonblocking, verify the opened descriptor is a regular file, and use the resulting records for both the gap comparison and the plan derivation. This also avoids a replacement between a path check and its open.

### CX2-2 — Minor — pipe case cancels an existing interval timer

**Place:** [check-stalled-work.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1123/scripts/check-stalled-work.py:2595)

**Claim E.** The case restores the previous signal handler, but overwrites and then cancels the process’s existing `ITIMER_REAL`. An in-process caller that already uses `SIGALRM` loses its timer.

I ran `_self_test_body()` with a 300-second timer and a 10-second interval, using a scratch HOME and temporary directory. The self-test passed, but the timer was gone:

```text
real plans: 64 derive failures: []
self-test result: 0 timer after: (0.0, 0.0)
```

The relevant check was:

```python
signal.signal(signal.SIGALRM, lambda *_: None)
signal.setitimer(signal.ITIMER_REAL, 300, 10)
with contextlib.redirect_stdout(io.StringIO()):
    result = m._self_test_body()
print("self-test result:", result, "timer after:", signal.getitimer(signal.ITIMER_REAL))
```

**Smallest fix:** Run the pipe probe in a child process with its own timeout, so the parent’s handler and timer are untouched.

## Held

- **A:** I found no counterexample to the merge filtering or unread rule in the inspected states. `plan_stale()` excludes merges named by a step’s stored references.
- **B:** All 64 plans in the main checkout’s agenda log derived with the synthetic source without raising. Inspection of the PR and backlog status paths found no missing indexed source for those paths.
- **F:** **Not a loosening**, at the fold’s changes to `newest_plan()` and its mutation checks. The coordinator’s declined compaction finding remains settled.

## Not checked

- **A:** I did not exhaust every possible snapshot and agenda state.
- **B:** The 64 real plans and source-path inspection do not prove every plan that can be recorded.
- **C:** The FIFO replacement counterexample refutes the claim. I did not separately exercise socket replacement or every missing, empty and directory case.
- **D:** The path sentence is refuted above; I did not independently prove every other sentence and bound.
- **E:** I did not sever each of the four cases’ lines and run every resulting mutation. The existing-timer requirement is refuted above.
- **F:** This assessment is from the branch diff and targeted checks; I did not run the full CI sweep.

VERDICT: NOT CONVERGED
