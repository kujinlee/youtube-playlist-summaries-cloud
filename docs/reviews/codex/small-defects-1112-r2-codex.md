<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX2-1 — Blocker: the wave-checker gate can fail on a slow machine

**Place:** [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1112/scripts/check-explain-waves.py:13368)

**Claims F and G:** the helper’s 10-second socket timeout cannot make the healthy case red on a slow machine.

In a scratch copy, I delayed `end_claimed` by 10.5 seconds after the helper started, then called the real function. The helper timed out and closed the listener before the teardown’s first look. The case failed even though the teardown returned the expected empty string:

```text
$ HOME=<scratch>/home TMPDIR=<scratch> PYTHONDONTWRITEBYTECODE=1 python3 slow.py
actual: (False, '') expected: (True, '') pass: False
```

The delay represents a sufficiently long scheduling pause; it is not a measurement of a particular machine. The smallest fix is to make helper shutdown explicitly controlled by the test, without a wall-clock timeout that can expire before the teardown runs.

### CX2-2 — Minor: a deeply nested owner record can disappear without a warning

**Place:** [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1112/scripts/compaction-state.py:543)

**Claim C:** a transcript line passed over for excessive nesting is counted and reported.

The byte prefilter skips valid JSON whose `"user"` value is spelled `"\u0075ser"`, before attempting to parse it. In a scratch transcript containing a deeply nested human-origin user record, changing only that spelling removed both the record and the loss warning:

```text
$ HOME=<scratch>/home TMPDIR=<scratch> PYTHONDONTWRITEBYTECODE=1 python3 probe.py
escaped: False deep: 1 loss reported: True prompts: 0
escaped: True deep: 0 loss reported: False prompts: 0
```

Remove the prefilter or make it account for JSON escapes before deciding a line cannot contain a relevant record.

### CX2-3 — Minor: a torn deeply nested line is counted as a lost record

**Place:** [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1112/scripts/compaction-state.py:548)

**Claim C:** a line torn while being written is not counted.

In the scratch copy, I compared a complete deeply nested user record with the same record cut before its closing brackets. Both exhausted the JSON decoder’s recursion limit before it could establish whether the JSON was complete:

```text
$ HOME=<scratch>/home TMPDIR=<scratch> PYTHONDONTWRITEBYTECODE=1 python3 torn.py
complete: True counted: 1
complete: False counted: 1
```

Check whether the line is complete independently of the recursive decoder before counting it as a complete record passed over.

### CX2-4 — Minor: the new warning can put the owner section over budget

**Place:** [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1112/scripts/compaction-state.py:563)

**Claim C:** the new sentence fits within the section’s budget.

With the 400-character minimum budget used by `snapshot`, the warning alone pushes an otherwise empty owner section beyond the budget:

```text
$ HOME=<scratch>/home TMPDIR=<scratch> PYTHONDONTWRITEBYTECODE=1 python3 probe.py
budget: 400 deep: 0 length: 365
budget: 400 deep: 1 length: 505
```

Account for the fixed headings and warning before allocating the section, or reserve a sufficient minimum budget for them.

## Held

- **C:** The ordinary, unescaped deeply nested record in CX2-2 was counted and reported. This does not establish the universal claim.
- **G:** `python3 scripts/check-plan-code.py --anchors .` passed: `126 manifests, 11698 entries` were read, and every anchor resolved exactly once. The scratch environment used Python 3.14.4.
- **I:** The two wave-checker lines answered below were reviewed against the branch change. The coordinator declined the previously reported last-look behavior; I have not reported it again.

## Not checked

- **A:** I did not complete the requested wrong-type and lone-surrogate matrix for capture, restore, and warning.
- **B:** I did not complete byte-for-byte comparisons against `c192f0cec`.
- **C:** I did not exhaustively test other ways owner words can be lost.
- **D:** I did not complete the combinations of wrong receipt and snapshot fields or the before/after visibility comparison.
- **E:** I did not verify every nonce, hash, length, and size after replacement.
- **F:** I did not test every teardown raise point, the no-connection scenario, or the 0.05-second and 5-second mutations.
- **G:** I did not run every changed mutation through every named case, or test Linux, root, Python 3.12, and a folder without `.git`.
- **H:** I did not verify all docstring counts, mutation pins, growth-row seconds, and backlog statements.
- **I:** I did not establish an answer for the additional flagged IDs in the second list. They are omitted rather than asserted without review; their missing answers leave the merge on hold.

The scratch directory was deleted, and `git status --short` showed no repository changes.

## Loosening answers
LOOSENING-CHECK 7e2a18af52ac: not a loosening
LOOSENING-CHECK c103a75293a5: not a loosening
VERDICT: NOT CONVERGED
