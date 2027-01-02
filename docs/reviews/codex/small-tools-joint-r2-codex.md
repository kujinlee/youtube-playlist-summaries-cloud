<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major — [scripts/session-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-tools-joint/scripts/session-state.py:3188)**

Claim D says `--add` cannot store an entry and report failure when `check-features.py` fails at load. The new note loads that script **after** writing the ledger. If that load fails, the command exits with a traceback while the entry remains stored. A failure on the second load also escapes the intended `CANNOT RUN` handler, although it occurs before the write.

In a scratch Git project with a scratch HOME, I copied the scripts and appended a load counter to `check-features.py` that raises `SystemExit(0)` on the selected load. The trial invoked:

```sh
HOME="$scratch_home" FAIL_LOAD=5 python3 scripts/session-state.py \
  --add test w d --goal g --thread 'fix · PR #9 · x' \
  --after none --done-when none
```

The harness read the scratch ledger after the command:

```text
FAIL_LOAD 5 exit 1 loads 5 stored ['test']
  File ".../scripts/session-state.py", line 573, in unhung_note
    cf = _check_features()
  File ".../scripts/session-state.py", line 414, in _check_features
    raise TreeUnreadable(...)
TreeUnreadable: scripts/check-features.py cannot be loaded (SystemExit: 0)
```

With `FAIL_LOAD=2`, the output ended in the same exception, with `exit 1` and `stored []`.

Smallest fix: load and retain the parser before writing, and handle its failure consistently before the ledger changes. Add a test that makes the later load fail and checks both the exit status and ledger.

## Held

- **D, partially:** In the scratch project, a normal `--add` stored the entry. With `goal-tree.py` subsequently absent, `--done test` removed it and returned 2:

  ```text
  missing goal-tree --done exit 2 stored []
  CANNOT RUN — ledger .../.claude/inflight.jsonl: [Errno 2] No such file or directory: '.../scripts/goal-tree.py'
  ledger: removed test
  ```

  This observation alone does not establish that the missing-file behavior was introduced by this branch.

## Not checked

This review is incomplete. I cannot establish convergence or honestly answer the unexamined merge-gate IDs.

- **A:** Did not collect and try names from real suite output.
- **B:** Did not measure a narrower rule or the 24 probes.
- **C:** Did not test the bound for correctness or performance.
- **D:** Did not cover the full failure matrix, `--set-after`, or `--set-done-when`.
- **E:** Did not test every relevant threads-file state.
- **F:** Did not test the quick check, page, and `--add` across reference lengths.
- **G:** Did not run eight named mutation trials.
- **H:** Did not complete the join, pin, manifest, and documentation audit.
- **I:** Did not examine every flagged path. Only the directly checked rewrite below is answered; the remaining IDs have no answer and therefore keep the merge on hold.

## Loosening answers
LOOSENING-CHECK 9fa50bc4c0f4: not a loosening
VERDICT: NOT CONVERGED
