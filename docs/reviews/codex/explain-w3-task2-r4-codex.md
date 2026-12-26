<!-- codex-review: model=gpt-6.1-terra effort=high -->

No blocker or major finding was established in the fix under review.

## Held

**A.** The suite records each shard in separate temporary files and relays their output in shard order. The parent’s partition and leak checks print their own complete lines. A failed or crashed shard also produces a nonzero suite result; missing or inconsistent shard summaries are refused. The exemption does allow any text after the exact passing prefix, so this conclusion depends on the real producers and their output, not on the rule recognizing a case name independently.

**B.** The diff leaves the return-code, final nonblank tally, equality, positive-total and declared-count checks unchanged.

**C.** An in-memory run of the changed rule and both manifest edits produced the new case’s expected vector on the original rule. Dropping the exemption changed its first result to false; widening it changed the second and third results to true. The moved case-sensitivity mutation also turned the existing case’s `Not run` and `TRACEBACK` examples from false to true. Each new edit anchor occurs once.

**D.** The readers inspected do not search passing lines for the refused words. `check-plan-code.py` recognizes failure names only at the start of a stripped line and reads whole-line summaries; `check-selftest-counts.py` borrows that summary reader. The wave freshness and mutation rules read the passing prefix for their named cases. The workflow invokes the checks by exit status.

**E.** The mutation manifest contains 272 entries, matching its pin. The added growth row prices two mutations at 60 seconds, consistent with the existing 30-second per-mutation cost.

## Not checked

**A and D.** I did not execute the complete real server suite or every possible runtime output interleaving. The conclusions above are from the producer and reader code paths.

**B.** I did not rerun the unchanged tally and declaration cases.

**C.** I exercised the rule and mutation edits in memory, not through the complete self-test or mutation harness. The older mutations and whole-wave runs remain for CI, as specified.

**E.** I did not run the 354-case self-test to independently verify its declared count or remeasure the cost row.

## Loosening answers
LOOSENING-CHECK 4df6ffb0f4ef: finding: passing lines containing refused words now pass
LOOSENING-CHECK a329661db6c4: finding: passing lines containing refused words now pass
LOOSENING-CHECK 8e848fca6f4d: finding: --print-out now returns without checking fragment wiring
LOOSENING-CHECK 4ab5416b2f92: finding: relative output paths valid from the caller's directory can now succeed when the composer previously ran from ROOT and failed
LOOSENING-CHECK b66219c58705: finding: a missing default output directory is now created so a build can succeed where master failed to write the page
LOOSENING-CHECK 96613b592f68: finding: a missing default output directory is now created so the former failed-write report need not occur
LOOSENING-CHECK f2f0cfbe5168: not a loosening
LOOSENING-CHECK 745c369921b3: not a loosening
LOOSENING-CHECK 76be454c645b: not a loosening
LOOSENING-CHECK f7860de9e033: not a loosening
VERDICT: CONVERGED
