<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — BLOCKER — [scripts/compaction-state.py:394](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:394) — Claim D**

A queued attachment’s nested `isSidechain` and `isCompactSummary` flags are ignored. Forged records carrying either flag were reported as the owner’s prompts.

I ran `python3 "$TASK_TMP/trial.py"` with made-up queued records. The relevant output was:

```text
attachment sidechain ([('12-31 16:00', 'subagent words')], [], 1)
attachment summary ([('12-31 16:00', 'summary words')], [], 1)
```

The conversion copies only the attachment’s `isMeta` exclusion. Apply the same fail-closed flag checks to the attachment before converting it, and test each flag and wrong-typed value.

**CX-2 — BLOCKER — [scripts/compaction-state.py:401](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:401) — Claim D**

A queued prompt containing both a text block and a `tool_result` block is converted to plain text before the existing tool-result exclusion runs. The text block is consequently attributed to the owner. The corresponding ordinary user record is refused.

The same trial command produced:

```text
mixed tool result ([('12-31 16:00', 'TOOL OUTPUT')], [], 1)
```

Reject a queued prompt containing a tool-result block before extracting its text, as the user-record path does.

**CX-3 — MAJOR — [scripts/compaction-state.py:1038](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:1038) — Claims A and C**

Transcript processing after the shared wait can exceed the entire child deadline. A valid 165 MiB prompt is below the 256 MiB transcript cap, yet formatting it alone took substantially longer than the one-second write margin and the 11-second child limit. The parent can therefore kill the child and replace the intended snapshot with `CANNOT RUN`, even when the transcript read itself completed.

I ran the following against a made-up in-memory record:

```bash
python3 - <<'PY'
import importlib.util, pathlib, time
s = importlib.util.spec_from_file_location('cs', pathlib.Path('scripts/compaction-state.py'))
m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
t = 'a' * (165 * 1024 * 1024)
rows = [{'type':'user', 'sessionId':'s', 'origin':{'kind':'human'},
         'message':{'content':t}}]
start = time.monotonic()
p = m.owner_items(rows, 's')
section = m.owner_section(*p, None, 5000)
print('165 MiB owner_items + owner_section: %.3f s; section length %d'
      % (time.monotonic() - start, len(section)))
PY
```

Output:

```text
165 MiB owner_items + owner_section: 39.601 s; section length 720
```

Bound transcript extraction and formatting within the source’s deadline, or isolate that work so a late transcript can be abandoned before snapshot construction.

**CX-4 — MAJOR — [scripts/compaction-state.py:964](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:964) — Claims A and C**

The shared wait is not independent of a late parsing thread: `json.loads` can hold the interpreter lock past the wait’s deadline, delaying the main thread and consuming the write margin.

I ran three waits with a concurrent parse of a made-up 165 MiB JSON string:

```bash
python3 - <<'PY'
import threading, queue, time, json
payload = '["' + ('x' * (165 * 1024 * 1024)) + '"]'
for _ in range(3):
    gate = threading.Event()
    q = queue.SimpleQueue()
    def worker():
        gate.wait()
        json.loads(payload)
    threading.Thread(target=worker, daemon=True).start()
    start = time.monotonic()
    gate.set()
    try:
        q.get(timeout=0.05)
    except queue.Empty:
        print('50ms wait took %.3fs' % (time.monotonic() - start), flush=True)
PY
```

Output:

```text
50ms wait took 0.343s
50ms wait took 0.362s
50ms wait took 0.360s
```

Those measurements do not by themselves show an 11-second overrun, but they refute the independent-wakeup assumption. Put parsing in a killable process or otherwise ensure a late parser cannot prevent the deadline thread from running.

**CX-5 — MAJOR — [scripts/compaction-state.py:451](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:451) — Claim E**

Prompts are sorted by timestamp strings, not instants. Valid ISO timestamps with different UTC offsets sort incorrectly, so the “last N” can omit newer words.

The trial command used `2026-01-01T10:00:00+02:00` for “earlier” and `2026-01-01T09:00:00Z` for “later”:

```text
offset times ([('01-01 01:00', 'later'), ('01-01 00:00', 'earlier')], [], 2)
```

Parse valid timestamps to a common time basis before sorting. Define and test a stable policy for missing or invalid timestamps.

**CX-6 — MAJOR — [scripts/compaction-state.py:523](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:523) — Claims F and J**

The new combined warning population can hide a regression in the previously supported user form. If user records carry text but no longer have a recognized human origin, one recognized queued prompt suppresses `NOT EXTRACTED` for the lost user prompts. Previously, the user-form loss produced that warning.

The trial command produced:

```text
lost user recognition ([('12-31 16:01', 'recognised queued')], [], 2)
NOT EXTRACTED False
```

Track recognition and warning conditions separately for the user and queued forms, and identify the affected form in the warning.

## Held

- **A:** The ordinary one-held-source self-test passed. This does not establish the universal claim; CX-3 and CX-4 refute its timing assumptions.
- **B:** The parent passes a monotonic deadline and the child uses `time.monotonic()`. The parent still enforces its external child timeout.
- **C:** The output file is closed by `Path.write_text` before `os._exit`; the parent kills the child process group after exit. CX-3 and CX-4 concern work before that exit.
- **D:** The supplied self-test passed its ordinary origin, session, metadata, and deduplication examples. CX-1 and CX-2 identify excluded cases it misses.
- **E:** The supplied self-test passed both-form deduplication in either order and distinct messages with distinct or absent IDs. CX-5 refutes general time ordering.
- **F:** The combined-population behavior is implemented as described. CX-6 is a regression in the warning previously provided for the user form.
- **G:** The documentation correctly describes the external process-group limitation. The universal timing and attribution statements are affected by the findings above.
- **H:** `python3 scripts/compaction-state.py --self-test` completed with `231/231 self-test cases passed`.
- **I:** `python3 scripts/check-plan-code.py --anchors .` reported: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11432 entries read under .` The growth row adds 66 seconds for ten entries, consistent with its stated calculation.
- **J:** A loosening exists at the warning condition in CX-6.

## Not checked

- **A–C:** I did not run a full hook timing trial with two simultaneously late sources, a hung filesystem write, or every possible descendant process. The interpreter-lock measurement demonstrates delayed wakeup, not an observed full child timeout.
- **B:** I did not independently exercise missing, zero, and past `--until` values through the child entry point.
- **D–E:** I did not exhaust every malformed record, timestamp, or ID shape.
- **G:** I did not independently verify every sentence in the named documentation.
- **H–I:** I did not run the mutation sweep, as instructed. Anchor resolution and a passing control do not prove that every declared mutation is killed by its named case or that timing cases are load-independent.
- **J:** The three flagged paths are answered individually below.

## Loosening answers
LOOSENING-CHECK efd402e621ef: finding: queued attachments with human origin are now accepted as owner prompts although master refused attachments.
LOOSENING-CHECK 3f8bc8969376: finding: unrecognized user-form prompts no longer trigger NOT EXTRACTED when a queued prompt is recognized.
LOOSENING-CHECK 9e0e8b2207ac: not a loosening
VERDICT: NOT CONVERGED
