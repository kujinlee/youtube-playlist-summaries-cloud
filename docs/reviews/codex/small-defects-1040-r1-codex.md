<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — Blocker — [check-python-pin.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1040/scripts/check-python-pin.py:548)**

Claim A says no valid job is missed and that blocks contain only children of `jobs:`. A quoted job key is missed, and the last block includes a subsequent top-level key. Both behaviors also occur on master.

In a scratch workflow with a pinned `pinned` job and an unpinned `"unseen"` job:

```text
$ python3 /tmp/review1040.5cSk7c/pin-probe.py
old names ['pinned'] unreadable 1 missing [] verdict (2, 'CANNOT RUN — a job could not be read in: w.yml ...')
new names ['pinned'] unreadable 1 missing [] verdict (2, 'CANNOT RUN — a job could not be read in: w.yml ...')
```

The pin verdict **does refuse** this example through `unreadable_jobs`; it does not silently pass. The quoted job is nevertheless absent from `job_blocks` and `unpinned_jobs`, which meets the prompt’s specified Blocker classification for a missed job. Importers of `job_blocks` cannot assume it contains every valid job.

The separate block-boundary trial returned:

```text
$ python3 /tmp/review1040.5cSk7c/workflows.py
sample {'a': '    steps: []\nother:\n  z: x\n'} unreadable= 0
```

Fix: parse or explicitly refuse all valid job-key shapes at the shared reader boundary, and end the last job block at the next top-level key.

**CX1-2 — Major — [check-selftest-counts.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1040/scripts/check-selftest-counts.py:1029)**

Claim B’s empty-base trial still returns an empty changed-file list even though the scratch branch changed `a.py`. Master behaves the same; the glob fix does not cover this input.

```text
$ python3 /tmp/review1040.5cSk7c/bases.py
'' old []
'' new []
'bas*' old []
'bas*' new CannotScope
'base' old ['a.py']
'base' new ['a.py']
```

Fix: reject an empty base before constructing the revision range.

**CX1-3 — Major — [codex-review.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1040/scripts/codex-review.py:1442)**

Claim C says a fault on the caller side is not reported as exit 1. A prompt too large for the `codex` argument list raises `E2BIG`; it escapes the wrapper, which exits 1 with a traceback and writes no verdict. Master does the same.

```text
$ HOME=/tmp/review1040.5cSk7c/home TMPDIR=/tmp/review1040.5cSk7c PATH=/tmp/review1040.5cSk7c/bin:/usr/bin:/bin /usr/bin/python3 /tmp/review1040.5cSk7c/copy/scripts/codex-review.py --model fixture --review-id huge-r1-codex --out /tmp/review1040.5cSk7c/out.md --prompt-file /tmp/review1040.5cSk7c/prompt.txt
exit=1
OSError: [Errno 7] Argument list too long: 'codex'

$ /usr/bin/python3 /tmp/review1040.5cSk7c/copy/scripts/master-codex-review.py ...
master exit=1
OSError: [Errno 7] Argument list too long: 'codex'
```

Fix: catch caller-side launch errors at the dispatch boundary, report CANNOT RUN with exit 2, and emit the corresponding verdict.

**CX1-4 — Blocker — [transcript_browser.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1040/scripts/transcript_browser.py:2548)**

Claim E says the new cases hold as root. Case 4.35 is deliberately marked NOT RUN for root, and the suite’s result rule makes a skip exit 4 even when every executed case passes. The new “a build’s note says every title is made again” mutation also names this skipped case as its expected kill.

I changed the scratch copy’s root check to take the root branch, then ran its self-test:

```text
$ python3 /tmp/review1040.5cSk7c/copy/scripts/transcript_browser.py --self-test
NOT RUN: 4.35 cache (backlog #1063): ... — root reads a file whatever its mode
1 cases NOT RUN
145/155 self-test cases passed

$ python3 -c "... print(fixture_git.suite_rc(155, 155, 1))"
4
```

The scratch environment also lacked `jsdom`, accounting for the ten other failed cases in that run; the independent `suite_rc` result shows the consequence of the skip when all executed cases pass. This is a simulated root branch, not a run under an actual root account.

Fix: drive the unreadable-file behavior with an injected read failure that works under root, and run case 4.35 rather than skipping it.

## Held

- **A:** On the four checked-in workflows, the scratch comparison reported identical `job_blocks` on master and the branch: 6, 1, 2 and 1 jobs respectively. The quoted-key example is refused by the pin verdict, as described above.
- **B:** In the scratch repository, `-x`, `:/text`, `^base`, `base..HEAD`, `a.py`, and a single space all produced `CannotScope` on both versions. The tested glob changed from an empty result to `CannotScope`; `base` still listed the changed file.
- **E:** `python3 scripts/check-plan-code.py --anchors .` passed: 126 manifests and 11,542 entries, with all anchors resolving once and counts matching their pins. In the scratch copy, the pin and self-test-count suites reported 116/116 and 132/132; the codex-review suite reported 254/254.
- **G:** The four flagged transcript-cache lines do not loosen their respective failure paths; the required individual answers are below.

## Not checked

- **A:** I did not exhaustively exercise scalar indentation, every valid YAML layout, or the outputs of every importer. I found importers through `gates-for-pr.py`, `pre-ci-gates.py`, `check-plan-code.py`, and `compaction-state.py`.
- **B:** I did not verify every base passed by CI and all other scripts.
- **C:** I did not establish that every printed URL is redacted, test every terminal-prompt route, or complete the batch-ci self-test. I did not run separate missing-interpreter and directory launch trials.
- **D:** I did not complete the requested save-failure, concurrency, deadline, link, and changing-readability trials. The scratch transcript suite’s new cases 4.33–4.36 passed as the ordinary user, but its full run lacked `jsdom`.
- **E:** I did not run the mutation sweep, as requested, or individually prove every changed mutation dies through its named case. I did not run on Linux or under actual root.
- **F:** The anchor check verified the mutation-count pins. I did not independently verify the growth-row duration or every docstring count and backlog statement.

The scratch directory was deleted. No repository file was changed by these trials.

## Loosening answers
LOOSENING-CHECK 1c2aa8119a20: not a loosening
LOOSENING-CHECK 1cedf31d87b5: not a loosening
LOOSENING-CHECK 64c448f538ee: not a loosening
LOOSENING-CHECK 4e9c024e07d4: not a loosening
VERDICT: NOT CONVERGED
