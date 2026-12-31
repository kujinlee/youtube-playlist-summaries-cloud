<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX2-1 — Major — [compaction-state.py:460](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:460) — Claims D and G.** The warning can assert that no turn has human origin when one does. A human turn containing `<command-name></command-name>` counts as a text turn, but its extracted prompt is empty, so it increments no known-prompt count. The warning then makes a false statement about its origin.

Command: `python3 /tmp/cx2-review.SRgoX9/probe.py`, using one human-origin user record with that content. Output:

```text
human empty command: [] {'user': [1, 0], 'queued': [0, 0]}
warning: ['### Prompts: NOT CAPTURED — NOT EXTRACTED, 1 user turns carry text and none is `origin.kind == "human"`; the transcript format may have changed, or all are other agents\'']
```

Smallest fix: describe what was actually counted—no prompt was extracted—rather than asserting that no turn has human origin. Add this record to the warning test. **Caused by the last repair:** it introduced the per-form warning based on extracted text.

**CX2-2 — Major — [compaction-state.py:468](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:468) — Claim F.** An untimed prompt does not stay in its original position. It inherits the preceding timestamp and moves with that prompt during sorting.

Command: `python3 /tmp/cx2-review.SRgoX9/probe.py`, passing records in the order `late`, `untimed`, `early`, with the first and last carrying corresponding dates. Output:

```text
order: ['early', 'late', 'untimed']
```

Keeping the untimed prompt in its original position would give `['early', 'untimed', 'late']`. The new test explicitly expects the observed displacement, so it cannot catch this defect. Smallest fix: sort the timed entries into the timed positions while leaving untimed entries at their original indices, and correct the expected value. **Caused by the last repair:** the prior implementation also attached missing timestamps to the preceding prompt; the new repair retains that defect while changing timestamp parsing.

**CX2-3 — Major — [compaction-state.py:1025](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:1025) — Claim B.** The transcript worker returns the complete prompt and answer lists. When `snapshot` returns, releasing those lists and their elements is transcript-sized work on the capture thread, after the wait. Cleaning only the tail does not bound that release.

Command: `python3 /tmp/cx2-review.SRgoX9/probe.py`, timing deletion of lists of distinct `(stamp, text)` tuples on the current thread. Output:

```text
release 100000 0.00363
release 200000 0.00657
```

Smallest fix: have the worker return only bounded, ready-to-render items and the aggregate counts; release the full lists in that worker before it returns. **Caused by the last repair:** it moved extraction inside the wait but still returns the full lists.

**CX2-4 — Major — [compaction-state.py:507](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:507) — Claims A and H.** The stated interpreter-lock bound omits another cause: splitting the entire transcript into lines is one C operation that holds the lock, even when every record is tiny. The main thread can therefore be delayed before it can enforce the shared wait.

Command: the following uses only synthetic short records; the worker splits them while the main thread sleeps:

```bash
python3 - <<'PY'
import threading, time
for n in (1000000, 2000000):
    data = b'{}\n' * n
    gate = threading.Event()
    def split():
        gate.wait()
        data.split(b'\n')
    worker = threading.Thread(target=split)
    worker.start()
    threading.Timer(.02, gate.set).start()
    start = time.monotonic()
    time.sleep(.04)
    print(n, round(time.monotonic() - start, 3))
    worker.join()
PY
```

Output:

```text
1000000 0.078
2000000 0.124
```

This demonstrates the omitted lock-holding operation, not a measured full capture timeout at the maximum transcript size. Smallest fix: split or iterate in bounded chunks, or explicitly state and justify this additional bound. **There before the last repair:** the split predated it; the last repair added the incomplete bound.

**CX2-5 — Major — [compaction-state.py:988](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:988) — Claim A.** A source raising `SystemExit` is reported as a timeout, not with its actual reason, because the worker catches `Exception` rather than `BaseException`.

Command: `python3 /tmp/cx2-review.SRgoX9/probe.py`, gathering one source that raises `SystemExit('source exited')` and one that returns `kept`. Output:

```text
base exception: [('bad', 'TimeoutError', 'not read in the time the capture has'), ('good', 'NoneType', 'None')]
```

Smallest fix: catch `BaseException` at the worker boundary and send the exception to the result queue. Add a case for it. **There before the last repair:** the shared gather implementation predates it.

**CX2-6 — Minor — [compaction-state.py:457](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:457) — Claim E.** The unconditional `rstrip()` changes an answer even when there is no harness tail to strip.

Command: `python3 /tmp/cx2-review.SRgoX9/probe.py`, comparing the new expression with the previous expression on `answer  `. Output:

```text
answer old/new: 'answer' 'answer  '
```

Smallest fix: remove preceding whitespace only when a tail matched. **Caused by the last repair.**

**CX2-7 — Minor — [compaction-state.py:1935](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:1935) — Claim I.** The held-source cases depend on elapsed time and scheduling: `wait(4)` releases the supposedly held source after four real seconds. A sufficiently delayed test can therefore observe it as completed. The expected value of the first case is also computed from `shows`, rather than being a literal.

Command:

```bash
rg -n 'wait\(4\)|\[\(\[n\], True, True\) for n in shows\]' scripts/compaction-state.py
```

Output:

```text
1937:                    let_go.wait(4)
1950:             [safe(lambda n=n: with_held(n)) for n in shows], [([n], True, True) for n in shows])
1960:                    let_go.wait(4)
```

Smallest fix: coordinate the held source with events that are released by the test’s cleanup, and write the expected results literally. **Caused by the last repair** for the slow-words case; the held-source case was already present.

## Held

- **A:** Ordinary `Exception` failures and a late source have coverage in the self-test. CX2-4 and CX2-5 refute the broader claim.
- **B:** CX2-3 refutes it.
- **C:** On repeated synthetic opener or whitespace seeds at 20,000 and 40,000 repetitions, the measured CPU seconds were: `_prompt_text` 0.000132/0.000242, `withhold_pasted` 0.000382/0.000773, `_between` 0.000065/0.000125, `_when` 0.000075/0.000153, and answer-tail substitution 0.000101/0.000198. These trials did not expose quadratic growth.
- **D:** The self-test’s provenance cases passed; CX2-1 exposes a misleading loss warning.
- **E:** CX2-6 refutes exact answer-stripping equivalence.
- **F:** CX2-2 refutes the untimed-position rule.
- **G:** CX2-1 refutes the truth of the warning.
- **H:** CX2-4 identifies an omitted bound.
- **I:** The changed script’s self-test passed, **237/237**. CX2-2 and CX2-7 identify deficiencies in changed cases.
- **J:** `python3 scripts/check-plan-code.py --anchors .` returned: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11432 entries read under .` The compaction manifest has 203 entries; the growth row’s ten matches the increase from 193 to 203.
- **K:** **A loosening:** the queued human attachment path in `owner_items` accepts records the base revision did not treat as prompts. This is the requested #1130 behavior.

## Not checked

- **A:** I did not reproduce a full capture timeout from the short-record lock contention in CX2-4, or exhaustively test every exception type.
- **B:** I did not measure full-capture release time at the maximum transcript size.
- **C:** I did not time every text-reading function or every possible seed; the timings above are limited probes, not a proof of linearity.
- **D:** I did not exhaust every malformed combination of flags, origin, content, and timestamp, or establish that every possible lost owner message is reported.
- **E:** I did not exhaust every ordinary input to the four helpers.
- **F:** I did not exhaust all combinations of duplicate IDs and malformed timestamps.
- **G:** I did not exhaust every budget boundary.
- **H:** I did not establish that every present-tense statement across all requested directories is current.
- **I:** I did not establish that every changed case can independently go red, or that the CPU-time limits are safe on every slow CI machine.
- **J:** I did not run the mutation sweep, as instructed, and did not independently demonstrate that every new or rebound expectation kills its mutation.
- **K:** The flagged lines were read in context; I did not audit every unrelated gate in the repository.

The synthetic trial folder was deleted. No repository file was changed.

## Loosening answers
LOOSENING-CHECK efd402e621ef: finding: human-origin queued-command attachments are now accepted as owner prompts where the base revision refused them.
LOOSENING-CHECK 3f8bc8969376: not a loosening
LOOSENING-CHECK 9e0e8b2207ac: not a loosening
VERDICT: NOT CONVERGED
