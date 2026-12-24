<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — BLOCKER: a denied group kill is treated as a dead group.** In [strace-measure.py `run`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-tool-lows-1224/scripts/strace-measure.py:328), a `PermissionError` from `killpg` is suppressed and followed by an unbounded `communicate()`. The same suppression appears in [push-command.py `floor`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-tool-lows-1224/scripts/push-command.py:513) and the `held_open` self-test helper in [check-usage-pace.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-tool-lows-1224/scripts/check-usage-pace.py:3000). A permission error can mean a live group cannot be signalled, not that it is dead.

For the reproduction, I replaced `killpg` with a stand-in that raises `PermissionError`, then ran a harmless child that slept 0.5 seconds and wrote a scratch marker, with a 0.05-second limit. `run` returned after about 0.6 seconds with `timeout=True`, `rc=0`, and the marker present: the child continued through completion. The timeout path should not treat a denied kill as proof that the group died, or wait indefinitely for its pipes.

**CX-2 — BLOCKER: a foreign directory listing can escape the leak record.** In [mkt_isolate.py `_hook`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-tool-lows-1224/scripts/mkt_isolate.py:94), descriptor listings are omitted on the assumption that the open recorded the directory. I passed an inherited descriptor for a scratch foreign directory to a Python child, which ran `os.open("sub", os.O_RDONLY, dir_fd=fd)` and then `os.listdir` on the returned descriptor. It listed the marker successfully, but the audit recorded the open as `<cwd>/sub`, not `<foreign>/sub`, and recorded no listing for the actual target. The leak check can therefore pass despite enumeration outside the world. The actual directory should be recorded, or the run should report that the access could not be observed.

## Held

The required self-test invocations exited successfully: push-command **354/354**, strace-measure **44/44**, mkt_isolate **106/106**, and explainer-serve **573/573**. The separately run check-usage-pace suite also exited 0; its captured count was overwritten by the second invocation before I could verify it.

The repository search found the production `RunRecord.opened` leak reader in `check-explain-waves.py` and its self-test readers. The new `list` event is also accepted by `read_audit`.

## Not checked

The review is incomplete. I did not run two product-code mutations for each of the four rewritten explainer cases, the three requested one-second freeze experiments, or the six mutation entries. I did not verify their pins or sweep-growth seconds. I also did not complete the full listing matrix, test every other audit-file reader, verify every changed sentence, or reproduce the remaining timeout paths and second-kill concern. The loosening answers below identify the observable changes from context; the timing-related answers were not mutation-tested.

## Loosening answers
LOOSENING-CHECK 997444eb5e3e: not a loosening
LOOSENING-CHECK d18811e2ebab: finding: the model-clock case can accept extra real execution delay that the old elapsed-time bound refused
LOOSENING-CHECK a97b94f9424c: finding: the model-clock case can accept extra real execution delay that the old elapsed-time bound refused
LOOSENING-CHECK b6a5e5fa6b70: finding: the model-clock case can accept extra real execution delay that the old elapsed-time bound refused
LOOSENING-CHECK d753ec8a11de: finding: the model-clock case can accept extra real execution delay that the old elapsed-time bound refused
LOOSENING-CHECK fe9b138f8790: finding: the model-clock case can accept extra real execution delay that the old elapsed-time bound refused
LOOSENING-CHECK 1b477853972b: finding: the model-clock case can accept extra real execution delay that the old elapsed-time bound refused
LOOSENING-CHECK 0a0b5f014d42: finding: the case can accept extra elapsed delay outside the recorded waits that the old five-second bound refused
LOOSENING-CHECK 54328c8c1ec5: not a loosening
LOOSENING-CHECK b6e291fe7751: finding: the audit reader now accepts list events that master refused
VERDICT: NOT CONVERGED
