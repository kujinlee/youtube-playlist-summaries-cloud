<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major — [scripts/explainer-serve.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-906/scripts/explainer-serve.py:4930) — claim B.** The converted fetcher case can fail when scheduling is slow. In the scratch copy, I inserted `time.sleep(1.1)` immediately before `self.thread.start()` to simulate a pause while starting the worker, then ran the named case:

```text
$ HOME=/tmp/review906.orKmVW/home TMPDIR=/tmp/review906.orKmVW python3 /tmp/review906.orKmVW/slow_probe.py
#627 fetcher: a slow fetch never holds the page load past its bound, and still lands AssertionError got [(True, [0.2], False, True, True, '', True, ''), (True, [3], False, True, True, '', True, '')], want [(True, [0.2], True, True, True, '', True, ''), (True, [3], True, True, True, '', True, '')]
```

All three attempts exceeded the one-second wall-clock ceiling. The smallest fix is to replace that ceiling with instrumentation that detects the additional wait without treating scheduling delay as a failure.

**CX2-2 — Major — [scripts/explainer-serve.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-906/scripts/explainer-serve.py:11769) — claim C.** The guard’s list of missed common spellings omits a keyword timeout on an event wait. I appended `threading.Event().wait(timeout=2)` inside a function in the scratch copy and evaluated the actual guard against its allowlist:

```text
$ HOME=/tmp/review906.orKmVW/home python3 /tmp/review906.orKmVW/clock_plant.py
planted Event.wait(timeout=2)
clock guard passes: True
plant hits: {}
```

The positional spelling is detected, but the equivalent keyword spelling passes. Detect the `timeout` keyword as well, and add it to the guard’s planted examples.

**CX2-3 — Major — [scripts/explainer-serve.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-906/scripts/explainer-serve.py:11777) — claim C.** The restoration exemption crosses function scopes. I planted one function that saves `globals()["os"]` in a local named `saved_for_scope_test`, and a second function whose parameter has that name and assigns it to `globals()["os"]`. The second parameter can be any object, yet the guard accepts it as the first function’s saved module:

```text
$ HOME=/tmp/review906.orKmVW/home python3 /tmp/review906.orKmVW/scope_plant.py
unrelated parameter can replace shared os: True
```

Track saved values within their lexical scope and invalidate a saved binding when it is shadowed or reassigned.

## Held

- **A:** One plant held: an additional 2.1-second wait after `CopyFetcher.poke`’s join made the 298c5f2a4 case return `False` and the HEAD case raise an assertion. This does not establish A for every converted case.
- **D:** With `docs` mode `000`, Python 3.12’s `goal-tree.py --agenda` returned `CANNOT RUN — docs cannot be read, so whether docs/goal-threads.md is there is not known.` The features generator’s Python 3.12 self-test reported `137/137 self-test cases passed`.
- **E:** The tested failed-report examples retained the snapshot line when the summary tail cut through it.
- **G:** The two backlog-status count lines update the declared and enforced count from 106 to 107 together. The two backlog-page lines change the refusal’s wording while retaining the `ShapeError`.

## Not checked

- **A:** The remaining converted cases, including the requested signal-target and early-signal plants, were not all tested against both revisions.
- **B:** Child startup, answer, signal-trap, and write delays were not exhaustively planted.
- **C:** Other common spellings and exemptions were not exhaustively tested.
- **D:** All requested permission combinations and reachable `Path.is_file` calls were not established.
- **E:** Old-snapshot exclusion and all duplicate-line cases were not established.
- **F:** The new and rebound mutations, both wave-list names, and both backlog rows were not fully verified.
- **G:** The flagged IDs omitted below were not sufficiently checked to answer honestly. Their missing answers leave the merge on HOLD.

The scratch directory was deleted. No repository file was changed.

## Loosening answers
LOOSENING-CHECK 891bfebe92bb: not a loosening
LOOSENING-CHECK ae301f0f8ae3: not a loosening
LOOSENING-CHECK 08521a3c1a94: not a loosening
LOOSENING-CHECK bbeb6943b6a3: not a loosening
VERDICT: NOT CONVERGED
