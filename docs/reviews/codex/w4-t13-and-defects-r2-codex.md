<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

### CX2-1 — BLOCKER — shutdown bounds in `regen-pages.py` and `explainer-serve.py`

**Claim:** The rewritten checks do not let a shutdown delay through that master’s checks refused.

**What is true:** Both suites now pass a three-second delay before `_stop_git` sends SIGTERM. The same mutation fails the corresponding case in both master suites. The replacement assertions check the timeouts passed to subprocess calls and the processes’ final state, but do not account for time spent before those calls.

In scratch copies of master and HEAD, I inserted this immediately before `p.terminate()` in `_stop_git`:

```python
for _ in range(3):
    time.sleep(1)  # scratch delay mutation
```

I then ran `python3 scripts/regen-pages.py --self-test` and `python3 scripts/explainer-serve.py --self-test` in each copy, with a scratch HOME and TMPDIR. Results:

```text
master regen:  exit 1; [FAIL] ... drained for a BOUNDED time ...; 172/173 passed
HEAD regen:    exit 0;   [ok] ... drained for a BOUNDED time ...; 176/176 passed
master server: exit 1; [FAIL] ... drained for a BOUNDED time ...; 574/575 passed
HEAD server:   exit 0;   [ok] ... drained for a BOUNDED time ...; 577/577 passed
```

The server’s separate static check catches a single fixed `time.sleep(3)`, but did not catch the loop above.

**Smallest fix:** Restore a check that bounds the complete interval from interruption to return, including work before termination, in both suites.

### CX2-2 — MINOR — `scripts/compaction-state.py:712`

**Claim:** The rewritten malformed-log check refuses the malformed prefixes master refused.

**What is true:** Only the first 1,000 characters before the first NUL are checked. Non-whitespace after that prefix is ignored. I ran this comparison in the scratch copy, extracting `merges_since` from master and HEAD with Python’s AST:

```python
s = " " * 1000 + "garbage\0" + "7 deadbeef subject"
# Call each version's merges_since(s, 0).
```

Output:

```text
master ValueError git log gave no commit it can read: '                                                            '
HEAD (1, 1, 'subject', 'deadbeef')
```

This demonstrates acceptance of malformed input; I did not establish that ordinary `git log` output can produce that prefix.

**Smallest fix:** Reject an overlong prefix before the first NUL, or validate the entire prefix before accepting the records.

## Held

- **A, partial:** `git diff 7b527b912..HEAD -- docs/goal-threads.md`, and the diffs against both parents, show four added lines. In the scratch copy, the parser read **9 goals and 178 threads**; appending an invalid final line produced `Malformed line 279`. A ref scan found all twelve subject backlog IDs, including #1115, in thread refs.
- **B:** The ten requested wave 4 targets passed in groups of three, three and four. The requested wave 3 targets passed, including `w3-suites-fresh` (**six suites, 1,941 cases**), `w3-mutations-grew`, and the link and wording targets. The tray target passed after the scratch copy was given access to the existing local `jsdom` dependency.
- **E, partial:** The watchdog and backlog count-guard paths answered as not loosened in round 1 are unchanged by the commits after the merge. The wave subset extraction and features-source reader retain their former checks. CX2-1 and CX2-2 refute the broader claim.

The scratch copies were removed. `git status --short` produced no output.

## Not checked

- **A:** I did not settle whether #906 and #1134 are attached to the goal they serve, rather than another goal identified in round 1.
- **B:** The target runs establish the reported target verdicts, not every behavior outside their fixtures.
- **C:** I did not complete the required function-by-function cross-parent call and quotation inventory. In particular, I traced the shared `_no_copy` path and exercised the combined page targets, but did not establish every other cross-branch use.
- **D:** I did not independently check every changed suite’s docstring count. I left this until after E, as requested; E remains incomplete.
- **E:** I did not establish every flagged ID. IDs absent from the section below remain unanswered and keep the merge on hold.

## Loosening answers
LOOSENING-CHECK 62abfec5391e: not a loosening
LOOSENING-CHECK 0189b5001933: not a loosening
LOOSENING-CHECK 891bfebe92bb: not a loosening
LOOSENING-CHECK ae301f0f8ae3: not a loosening
LOOSENING-CHECK b0d470a586a9: not a loosening
LOOSENING-CHECK bd7167c6099c: not a loosening
LOOSENING-CHECK 32f293323ffb: not a loosening
LOOSENING-CHECK 0555abcd03f0: not a loosening
LOOSENING-CHECK 8e8341dc64b2: not a loosening
LOOSENING-CHECK cf73899a6e33: not a loosening
LOOSENING-CHECK b104a1ab0c82: finding: a malformed non-whitespace prefix beyond 1000 characters is accepted
LOOSENING-CHECK b49c0478aa76: finding: a malformed non-whitespace prefix beyond 1000 characters is accepted
LOOSENING-CHECK b590b1f19b3c: finding: the server suite accepts a three-second delay before terminating git
LOOSENING-CHECK 7ab1abd3f468: not a loosening
LOOSENING-CHECK d5cbdfaadbe6: not a loosening
LOOSENING-CHECK a3e933bccd0b: finding: the regeneration suite accepts a three-second delay before terminating git
VERDICT: NOT CONVERGED
