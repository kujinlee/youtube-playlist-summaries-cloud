<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — BLOCKER — [mkt_isolate.py, `_reached`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-tool-lows-1224/scripts/mkt_isolate.py:102)**  
**FIX-INDUCED: yes.** An object whose `__index__` returns an inherited descriptor for an outside directory on its first call and a descriptor for the world on its second call makes the leak check pass. In a complete isolated run, `os.listdir(x)` returned the outside directory’s `['marker']`, `x.__index__` had run twice, and `foreign_paths(rec.opened, ...)` returned `[]`. The listing should be recorded against the outside directory and counted as foreign. The hook calls `__index__` again while resolving the audit event, so it can record a different descriptor from the one the listing used.

**CX-2 — MAJOR — [mkt_isolate.py, `foreign_paths` and `_inside`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-tool-lows-1224/scripts/mkt_isolate.py:475)**  
**FIX-INDUCED: yes.** On this case-insensitive macOS filesystem, I built a world through an alternate-case spelling of an existing parent and listed `.` by descriptor. `F_GETPATH` returned the filesystem’s spelling, `/private/tmp/.../WorldParent/world`; the world root retained `/TMP/.../wORLDpARENT/world`. The isolated run succeeded, but `foreign_paths` classified the world directory as foreign. It should recognize the same directory regardless of case or `/private` spelling. A separate symlink-root probe passed.

**CX-3 — MINOR — [mkt_isolate.py, `SITECUSTOMIZE`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-tool-lows-1224/scripts/mkt_isolate.py:77)**  
**FIX-INDUCED: yes.** A component that starts with `import sys; print("fcntl" in sys.modules)` now prints `True`; the same isolated command with the hook disabled using `-I` printed `False`. The new startup import changes state visible to the component before it requests `fcntl`. A scratch `fcntl` stand-in also ran during hook startup and wrote its marker.

## Held

With a temporary HOME, all required suites passed: push-command **355/355**, strace-measure **46/46**, check-usage-pace **450/450**, mkt_isolate **110/110**, and explainer-serve **573/573**. I also ran check-explain-waves in the background: **307/307** passed.

A refused-kill stand-in made `floor` return `floor-not-run` after its bounded grace period. The stand-in was still alive with stdout open; the probe then killed and reaped the process it had started. `control_is_green(None, ...)` returned false for both empty output and a forged passing summary. Manifest counts matched their four changed pins.

The round-one ruling explicitly accepted the model-clock rewrite and declined catching a bare sleep in the silent-listener case. The merge-gate answers below describe the observable losses against master, including intended changes; they do not reopen that ruling as a separate finding.

## Not checked

- **A:** I did not exhaustively compare every `floor` path against master or test the whole `main` hook’s deadline and interpreter exit under a refused kill. The direct `floor` probe does not establish that no open pipe, zombie, or thread can delay interpreter exit.
- **B:** I tested the green predicate with `rc=None` and inspected the principal caller, but did not execute every downstream reader with a timed-out record.
- **C:** The descriptor and startup-import probes found the faults above. I did not run the full argument matrix or the requested concurrent-thread, signal, generator, and fork scenarios.
- **E:** I did not execute every other audit-file and `RunRecord.opened` reader against an inside-only world.
- **F:** I did not break the product code in two ways for every new or changed case.
- **G:** I checked manifest counts against pins, but did not run every changed mutation against its named case or independently verify the sweep-growth seconds.
- **H:** I did not verify every changed comment and docstring.

## Loosening answers
LOOSENING-CHECK 997444eb5e3e: not a loosening
LOOSENING-CHECK d18811e2ebab: finding: the modeled overlap case passes a response delayed by an extra sleep that made the former elapsed-time case fail
LOOSENING-CHECK a97b94f9424c: finding: the modeled overlap case passes a response delayed by an extra sleep that made the former elapsed-time case fail
LOOSENING-CHECK b6a5e5fa6b70: finding: the modeled overlap case passes a response delayed by an extra sleep that made the former elapsed-time case fail
LOOSENING-CHECK d753ec8a11de: finding: the modeled overlap case passes a response delayed by an extra sleep that made the former elapsed-time case fail
LOOSENING-CHECK fe9b138f8790: finding: the modeled overlap case passes a response delayed by an extra sleep that made the former elapsed-time case fail
LOOSENING-CHECK 1b477853972b: finding: the modeled overlap case passes a response delayed by an extra sleep that made the former elapsed-time case fail
LOOSENING-CHECK 0a0b5f014d42: finding: the escaped-descendant case passes an added delay exceeding five seconds that the former elapsed-time assertion refused
LOOSENING-CHECK 54328c8c1ec5: not a loosening
LOOSENING-CHECK b6e291fe7751: finding: the audit reader accepts list events that master rejected as invalid events
VERDICT: NOT CONVERGED
