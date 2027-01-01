<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — BLOCKER — stale page accepted when the generator writes nothing.**  
Place: [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1142/scripts/check-explain-waves.py:2003). Claim B is false.

In a scratch git project, I included an old `backlog-table.html` in the wave 2 component map and replaced the generator with one that only prints its expected path. The scratch path contained a space. The real `fetch_under_root` returned MET because `made` tests whether the file exists, not whether this run wrote it. The master reader cut the same printed path at the space and refused it.

Command, after constructing that scratch fixture:

```text
HOME=/tmp/waves-review-IAIf2S/home TMPDIR=/tmp/waves-review-IAIf2S/tmp \
  PYTHONDONTWRITEBYTECODE=1 python3 /tmp/waves-review-IAIf2S/probe_real.py
```

Output:

```text
head: (True, 'rc 0, page .../tree/docs/explainers/backlog-table.html inside the page root')
generator wrote no page; staged page: True
master parser: (False, 'rc 0, page /tmp/waves-review-IAIf2S/tmp/stale NOT inside the page root, and no file is at it')
```

Smallest fix: ensure the target checks a page created by this run, for example by clearing the scratch destination before invoking the generator, and add a case where a staged old page remains and the generator writes nothing.

**CX2-2 — BLOCKER — the port teardown now passes one observation master refused.**  
Place: [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1142/scripts/check-explain-waves.py:382). Claim F is false for `7e2a18af52ac` and `c103a75293a5`.

With a deterministic clock, connection attempts time out until the five-second deadline, then the next attempt is refused. Running the actual `end_claimed` and `_still_answers` functions from each revision gave:

```text
master 'port 12345 still answers after its claimed server ended'
head ''
```

The command extracted those two functions from `git show origin/master:scripts/check-explain-waves.py` and HEAD with Python’s `ast`, supplied a claimed server already judged gone, and supplied the clock and connection outcomes above. This is the intended correction of a false refusal, but it is a loosening under the requested rule that every master refusal remain a refusal.

Smallest fix for that rule: retain master’s deadline decision, or explicitly accept this particular relaxation of the rule.

**CX2-3 — BLOCKER — the plan gate admits a case master refused.**  
Place: [check-plan-gate-marker.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1142/scripts/check-plan-gate-marker.py:168). Claim F is false on the plan-marker path.

For a recorded `docs/superpowers/plans/a.md`, a malformed record naming the existing regular file `docs/superpowers/plans/folder/a.md` was a refusal on master. HEAD excuses it:

```text
old ['docs/reviews/coordinator/b-r1-coordinator.md has a converged_plan line that does not count: bad record']
new []
```

I ran both revisions’ `lacks` functions on the same two scratch `Round` objects, with matching plan IDs and the recorded round’s other checks held clear. The branch’s own case at `check-plan-gate-marker.py` describes the same dispatch behavior. The earlier joint coordinator expressly accepted this narrow change; it remains a literal loosening under this review’s stated criterion.

Smallest fix for that criterion: retain master’s malformed-record refusal, or explicitly accept the documented exception.

**CX2-4 — MINOR — the features fragment line has no note and is read incorrectly.**  
Places: [gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1142/scripts/gen-features-page.py:3523), [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1142/scripts/check-explain-waves.py:1980), and row 1083 in [backlog.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1142/docs/backlog.md:1052). Claims A and E are false as written.

The source search printed all four `wrote` prints:

```text
scripts/gen-backlog-page.py:5921: print(f"wrote {out}  ({len(rows)} rows, {open_n} open)")
scripts/gen-backlog-page.py:5937: print(f"wrote {out}  ({len(rows)} rows, {open_n} open, Ask tray lifted)")
scripts/gen-features-page.py:3523: print(f"wrote fragment {fragment_only}")
scripts/gen-features-page.py:3535: print(f"wrote {out}  ({len(nodes)} nodes, {built} built, "
```

The last print continues with the absence and fragment counts. Feeding the real fragment format to `wrote_path` in each requested folder shape gave:

```text
'wrote fragment /tmp/a b/f.html' => 'fragment /tmp/a b/f.html' correct= False
'wrote fragment /tmp/two  (b) x/f.html' => 'fragment /tmp/two  (b) x/f.html' correct= False
'wrote fragment /tmp/x)/f.html' => 'fragment /tmp/x)/f.html' correct= False
```

The ordinary page formats read correctly in those folders. The current fragment check reads the requested file directly and does not pass this line to `wrote_path`, so this is not an observed acceptance failure. The docstring and row nevertheless say both generators always print a note.

Smallest fix: either handle `wrote fragment ` explicitly, or narrow the reader’s stated contract and correct the two statements about notes.

## Held

- **A:** The ordinary backlog and features page formats, no-note synthetic page lines, the first of two `wrote` lines, and no `wrote` line produced the expected results in the requested folder shapes. CX2-4 is the exception.
- **B:** Refuted by CX2-1.
- **C:** The fetch-specific mutation failed through its named `tray` case. The case uses a temporary directory and no fixed server port; the scratch TMPDIR was empty after the trials.
- **D:** All six new or rebound mutations failed through their named cases. The mutation with two named cases failed through both. `python3 scripts/check-plan-code.py --anchors .` reported 127 manifests and 11,833 entries, all anchors resolving once and counts matching pins. The manifest has 435 entries, six added for #1142. The growth check reported 1,735.3 seconds of growth against 1,908 seconds of allowance.
- **E:** The original #1083 example with `backup` before the note is refused by the current reader, so that part of its closure holds. CX2-4 identifies the inaccurate statement about generator output.
- **F:** Refuted by CX2-2 and CX2-3. The other flagged paths did not show a loosening in the changes reviewed.

The unmodified scratch-project run of `--self-test --part wave3` passed `177/177` cases. The scratch directory was removed, and `git status --short` was empty.

## Not checked

- **A:** The expressly excluded ambiguity where a no-note path itself ends in `  (...)`.
- **B:** The full space of possible generator outputs and project contents; CX2-1 is a concrete counterexample.
- **C:** Behavior under every possible degree of machine load. The real child runner has its existing 120-second limit.
- **D:** The whole self-test; as requested, only parts were run.
- **E:** The historical timings and counts quoted in row 1142 were not independently remeasured.
- **F:** An exhaustive input search for every flagged path was not performed.

## Loosening answers
LOOSENING-CHECK 7e2a18af52ac: finding: a port released after the deadline can now pass teardown where master reported it held
LOOSENING-CHECK c103a75293a5: finding: a port released after the deadline can now pass teardown where master reported it held
LOOSENING-CHECK 803d567fca3c: not a loosening
LOOSENING-CHECK b36a1f0a1355: not a loosening
LOOSENING-CHECK e5ecf4e76db5: not a loosening
LOOSENING-CHECK eede1648282d: not a loosening
LOOSENING-CHECK 398b0b471546: not a loosening
LOOSENING-CHECK 42bf7238ec44: not a loosening
LOOSENING-CHECK ac8f2fd732db: not a loosening
LOOSENING-CHECK 38f18a1ca658: not a loosening
LOOSENING-CHECK a8c57e4037ec: not a loosening
LOOSENING-CHECK 5d0b8067a3b0: not a loosening
LOOSENING-CHECK e8ded4f0afe2: not a loosening
LOOSENING-CHECK aa174ebfd141: not a loosening
LOOSENING-CHECK 4783d88fb981: finding: a recorded plan passes beside a malformed record naming another existing plan with the same filename
LOOSENING-CHECK e06ddb29387d: finding: a recorded plan passes beside a malformed record naming another existing plan with the same filename
LOOSENING-CHECK 2d23b98a388e: finding: a recorded plan passes beside a malformed record naming another existing plan with the same filename
LOOSENING-CHECK 63894ade3bc9: finding: a recorded plan passes beside a malformed record naming another existing plan with the same filename
LOOSENING-CHECK 6e6e6be7d0b2: not a loosening
LOOSENING-CHECK 217a44539ad8: not a loosening
LOOSENING-CHECK ffcd4421c7b7: not a loosening
LOOSENING-CHECK 1b3a1c3b0f62: not a loosening
LOOSENING-CHECK 5c8228e8ab34: not a loosening
LOOSENING-CHECK 14643cf163d1: not a loosening
LOOSENING-CHECK 4af73b922b10: not a loosening
LOOSENING-CHECK 18528eee3a6c: not a loosening
LOOSENING-CHECK f0483b0cc088: not a loosening
LOOSENING-CHECK 4cd40a6d1e7f: not a loosening
LOOSENING-CHECK 54285fe31f17: not a loosening
LOOSENING-CHECK 7fc114051fdb: not a loosening
LOOSENING-CHECK 32f7d32bd41f: not a loosening
LOOSENING-CHECK 2282d0a59056: not a loosening
LOOSENING-CHECK a9e48f41e646: not a loosening
LOOSENING-CHECK c3ce8150506a: not a loosening
LOOSENING-CHECK f7ce2083a59f: not a loosening
LOOSENING-CHECK 2b2328349bd1: not a loosening
LOOSENING-CHECK b5b7eec2b60d: not a loosening
LOOSENING-CHECK 3e5a30bba213: not a loosening
LOOSENING-CHECK f87c6e435367: not a loosening
LOOSENING-CHECK e559b3f3448c: not a loosening
LOOSENING-CHECK 998d005f01fb: not a loosening
LOOSENING-CHECK 2e09a20ae366: not a loosening
LOOSENING-CHECK 580e3de4af87: not a loosening
LOOSENING-CHECK 14d44e4c6dfc: not a loosening
LOOSENING-CHECK 85755010fdd8: not a loosening
LOOSENING-CHECK 7fecaf926958: not a loosening
LOOSENING-CHECK 339cff510ed9: not a loosening
LOOSENING-CHECK c9601067c4d3: not a loosening
LOOSENING-CHECK 1c2aa8119a20: not a loosening
LOOSENING-CHECK 1cedf31d87b5: not a loosening
LOOSENING-CHECK 64c448f538ee: not a loosening
LOOSENING-CHECK 4e9c024e07d4: not a loosening
VERDICT: NOT CONVERGED
