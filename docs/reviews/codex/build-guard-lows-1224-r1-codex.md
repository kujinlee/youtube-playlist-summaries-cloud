<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — MINOR — [scripts/check-spend-log.py:363](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-guard-lows-1224/scripts/check-spend-log.py:363), `typed_span`**

Input: Start `01-01 00:05`, End `2031-06-01 09:00`, now `2032-12-31 23:00` UTC. The refusal says the Start read in “2032 or 2033” is “within the past year.” The 2033 reading is **one hour and five minutes in the future**. The refusal should distinguish that reading or avoid claiming both are in the past. I ran this input directly; it is also an input and expected message in the new `c41` case. The verdict remains a refusal.

**CX-2 — MINOR — [scripts/fixture_git.py:160](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-guard-lows-1224/scripts/fixture_git.py:160), `ended_early`**

Input: an `isolated()` block calls a decorated body, where the decorator’s `wrapper()` calls the original body and the original body raises `ValueError("oops")`. The report names the wrapper’s call line rather than the body’s raising line. The new docstring promises the statement the body was running and describes a bound for a named `_self_test*` wrapper, but does not state this decorator bound. A scratch probe printed `shapes.py:10 in wrapper`; the raise was in `decorated_body` at line 12. The report should locate the body or document this limitation. I did not identify a live suite using this shape.

## Held

- All five required suites ran with temporary HOME and passed: spend log **43/43**, fixture Git **84/84**, ask store **117/117 plus 26/26**, publishability **190/190**, and review recorded **365/365**.
- A generated comparison of 50,000 inputs against the old `typed_span` loaded from Git found no acceptance, span, or exception-type difference. The sample included typed and untyped years, leap-day and year-boundary inputs, years 1 through 10000, and UTC offsets east and west. The requested 9999-to-10000 example names 10000; the future-Start example retains the generic refusal.
- Invoking the hook with `sh` in temporary repositories refused `.git`, `.git/refs`, the linked worktree’s git directory, a bare repository, and a separate git directory named `.git`. Its parent directory passed both checks. The checker programs were marker-writing stand-ins; no push was run.
- The inventory found 128 Python files with immediate `isolated()` or reporter sites. Synthetic dispatch probes covered direct, argument-bearing, unnamed, guarded, suite, shard, nested-context, and indirect forms against old and new reporters. The new reporter located each synthetic body; the old reporter missed the unnamed, shard, and nested-context bodies.
- Probes covered nested isolation, decorators, lambdas, methods, nested functions, a foreign-file body, a generator, setup and teardown raises, chaining, a thread exception, `SyntaxError`, `SystemExit`, `KeyboardInterrupt`, and an exception without a traceback. Setup and teardown raises from `isolated()`’s environment itself propagated without a report; this behavior also predates the change.
- Python **3.10.6, 3.12.9, and 3.14.4** all expose both requested `__wrapped__.__code__` attributes.
- An in-process replay of the new cases turned each of the eight new mutations and the re-bound SHALLOWEST mutation red in its named case. Each new case was broken at least twice in that replay. The pins match the manifests: **48** and **54**. Comparing manifests found no removed entries and only SHALLOWEST changed among the old entries.
- The worktree remains unchanged.

## Not checked

The dispatch probes exercised representative forms, but did **not** mutate and run the body of every one of the 128 inventoried files. The mutation checks replayed the new cases in process; they were not a full mutation sweep, so they do not establish dynamically that every older mutation still dies by its named case. The generated date comparison is a sample, not an exhaustive proof over all inputs.

## Loosening answers
LOOSENING-CHECK d0d648d38aed: not a loosening
LOOSENING-CHECK 6f14b030c6f4: not a loosening
LOOSENING-CHECK f74d88a7be07: not a loosening
LOOSENING-CHECK 247d028c6fe2: not a loosening
VERDICT: NOT CONVERGED
