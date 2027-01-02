<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — Major — [session-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/thread-grammar-1145/scripts/session-state.py:578) — Claim A.** Two entries can silently claim the same reference. The page keeps the first and reports the second as a ledger problem, so the second thread is not drawn.

In the scratch project, with scratch `HOME`:

```text
$ python3 scripts/session-state.py --add a w d --goal g --thread 'fix · PR #9942 · first' --after none --done-when none
ledger: added a
$ python3 scripts/session-state.py --add b w d --goal g --thread 'side · PR #9942 · second' --after none --done-when none
ledger: added b
```

Passing those entries to `goal-tree.py`’s `ledger_threads` produced:

```text
["entry b: its thread's refs are already hung by entry a — the id that sorts first wins"]
```

Smallest fix: check the candidate’s references against the other ledger entries under the write lock, excluding the entry being replaced, and refuse a collision.

**CX1-2 — Major — [session-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/thread-grammar-1145/scripts/session-state.py:555) — Claim A.** An embedded `also` slug is parsed but not checked against the goal tree. It can create a page reference to a nonexistent node without a ledger problem.

```text
$ python3 scripts/session-state.py --add z w d --goal g --thread 'fix · PR #9944 · x · also phantom' --after none --done-when none
ledger: added z
```

Reading that entry through `ledger_threads` and `shared_refs` in the scratch project produced:

```text
page also slugs: ['phantom'] ledger problems: []
shared reference destinations: ['phantom']
```

Smallest fix: validate the parsed embedded `also` slugs against the current nodes and the primary goal before writing, using the existing goal-name rules.

**CX1-3 — Major — [session-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/thread-grammar-1145/scripts/session-state.py:555) — Claim A.** A whitespace-only thread description passes the shared parser and becomes an empty description on the page.

```text
$ python3 scripts/session-state.py --add emptywhat w d --goal g --thread 'fix · PR #9946 ·   ' --after none --done-when none
ledger: added emptywhat
```

Reading the stored entry through `ledger_threads` produced:

```text
page thread what: '' problems: []
```

Smallest fix: refuse a parsed thread whose `what` is empty after stripping; put the rule in the shared parser if tracked threads must obey it too.

**CX1-4 — Major — [session-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/thread-grammar-1145/scripts/session-state.py:550) — Claim D.** `SystemExit` is outside `Exception`. A load that exits therefore loses the requested add and gives no `NOT CHECKED` message.

I replaced only the scratch copy of `goal-tree.py` with `raise SystemExit(9)` and ran:

```text
$ python3 scripts/session-state.py --add sys w d --goal g --thread 'fix · PR #9999 · x' --after none --done-when none
$ printf 'exit=%s\n' "$?"
exit=9
$ python3 -c 'import json; print("sys stored:",any(json.loads(x)["id"]=="sys" for x in open(".claude/inflight.jsonl")))'
sys stored: False
```

Smallest fix: handle `SystemExit` specifically during loading, retain the cause in the warning, and test it through `--add`.

**CX1-5 — Minor — [session-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/thread-grammar-1145/scripts/session-state.py:793) — Claim D.** Loading the parser has observable side effects and loads `session-state.py` again. In the scratch copy, five calls to `thread_unread` took 1.828 seconds and added ten entries to `sys.path`; inspecting the loaded module printed:

```text
goal-tree loads session-state again: True True
```

Smallest fix: put the grammar in a small dependency that does not load the page or re-import session state.

## Held

- **B:** The read-only check found 9 live-ledger threads and 192 tracked threads; none was rejected by the parser.
- **C:** A scratch refusal exited 2 and retained the older entry’s thread. The seven added cases passed in the scratch self-test.
- **E:** The repository search found no production `ledger_add` caller other than `main`; the other matches are self-test calls.
- **F:** The scratch self-test passed **229/229**. Each of the seven new mutations and the re-bound mutation produced its named red case. `python3 scripts/check-plan-code.py --anchors .` reported that all anchors resolved once and all manifest counts matched their pins.
- **G:** The self-test count and mutation pin matched the checks above. The backlog row keeps the tracked-file half open.
- **H:** The four session-state lines changed by this diff retain their earlier refusal paths and add a thread refusal.

## Not checked

- **A/C:** I did not exhaust every combination of whitespace, line breaks, `also`, duplicate entries, and other simultaneous refusals.
- **D:** I did not establish that every possible loader failure or side effect is handled.
- **F:** I did not run Linux, root, Python 3.12, or controlled loaded-machine trials. The mutation trials were manual scratch-copy trials, not the prohibited sweep.
- **G:** I did not independently verify the growth row’s seconds.
- **H:** I did not certify the additional flagged IDs from the separately reviewed parent branch against master. They are outside the stated `e1109e38f..HEAD` review subject, so their answers remain open.

## Loosening answers
LOOSENING-CHECK 992667180a7a: not a loosening
LOOSENING-CHECK 305dd5cbaeba: not a loosening
LOOSENING-CHECK 2f537924583c: not a loosening
LOOSENING-CHECK 54e0006b229a: not a loosening
VERDICT: NOT CONVERGED
