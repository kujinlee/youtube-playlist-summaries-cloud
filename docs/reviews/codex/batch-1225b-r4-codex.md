<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — [ci-capacity.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/tooling-batch-1225b/scripts/mutations/ci-capacity.json:3100), shared-lock mutation; claim E.** The mutation names only `T4 fold CX-M2`, whose failure depends on the two starts overlapping. On a copy with the shared-lock mutation applied, I changed the test scheduling to wait for the first start before launching the second; the named case passed, 1/1. That simulates a permitted non-overlapping schedule and shows the mutation can survive. Point it at a deterministic exclusive-lock probe, such as the write-under-lock case, or add a case that coordinates the contenders.

**CX-2 — MAJOR — [ci-capacity.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/tooling-batch-1225b/scripts/mutations/ci-capacity.json:692), “each call gets its own deadline”; claim E.** Its sole named case depends on how long the second subprocess takes. On a mutated copy, the case’s calculation failed with two 0.7-second sleeps, but passed when I injected a 1.1-second second sleep: it produced `(0, True, True)` in 1.72 seconds. A sufficiently delayed second call can therefore make the wrong per-call deadline look like the expected shared-deadline refusal. Use controlled time or a fake runner to distinguish the deadline assigned to each call without relying on subprocess duration.

**CX-3 — MINOR — [concurrency-capacity-gate.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/tooling-batch-1225b/docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md:1112), Task 4 mutation table; claim D.** The table still maps removing `flock` to row 3. The manifest now maps that mutation to `T4 fold M1`. On a copy, row 3 itself ran and passed, 1/1; the file is unchanged from the correction’s parent. Update the table to name the current deterministic case and describe row 3 as a race test rather than the mutation’s proof.

## Held

- **A.** The copied baseline passed 67/67. Removing the multi-seed-event refusal made the moved case fail with `(False, (3,))`; forcing the count to two made it fail with `(True, (2,))`. Its two asserted values match the old case.
- **B.** I inspected the batch’s changed sweep-cost cases and ran all 79 manifest mutations on copies. None ended with a traceback or without a suite summary. The malformed-declaration mutation reached its named `#651 r2` case after the moved case.
- **C.** One copied `t4d` baseline passed 28/28; with the flock call replaced by `pass`, `T4 fold M1` failed with `[False, False]` versus `[True, True]`. Its probe checks lock ownership at each write rather than racing two starts.
- **D.** Row 3 is unchanged from the correction’s parent and passed in the copied `t4b` run. The stale plan table is CX-3.
- **E.** CX-1 and CX-2 identify two further mutations with timing-dependent sole named cases.
- **F.** The copied sweep self-test passed 67/67. The manifests contain 10,874 entries; the two affected manifests contain 79 and 490, matching their pins. Every edit anchor in those two manifests resolved exactly once.

## Not checked

- **A.** I did not test every possible wrong seed count or dispatched log shape.
- **B.** The 79 runs establish the observed results for the current manifest, not for future mutations.
- **C.** A single run and inspection cannot establish the literal claim “every run” under all environmental failures or interference.
- **D.** I did not run row 3 repeatedly under varied load.
- **E.** I inspected the timing-related manifest entries but did not dynamically exercise every named case in the manifest.
- **F.** I did not independently recheck every manifest’s anchors or every other declared pin. The round-3 review records that broader measurement.

## Loosening answers
LOOSENING-CHECK 5116ece1dff0: finding: numbered session scratch folders are newly exempt from backup
LOOSENING-CHECK 6363c1e719ff: finding: numbered session scratch folders are newly exempt from backup
LOOSENING-CHECK de5af615efcd: not a loosening
LOOSENING-CHECK 16b94d45396a: finding: numbered session scratch folders are newly exempt from backup
LOOSENING-CHECK 8c6a53ca575f: finding: numbered session scratch folders are newly exempt from backup
LOOSENING-CHECK ad149546ec01: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK b46847a18f5a: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK 356030be08ec: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK 46b25a215b7f: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK 775ea60e354d: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK b0e5abc75c9a: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK fbe4485ad529: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK 997444eb5e3e: not a loosening
LOOSENING-CHECK cdbe096dd63f: finding: a workflow_dispatch max-parallel expression is accepted where the schedule-only reader refused it
LOOSENING-CHECK 8aff44e8da09: finding: a workflow_dispatch max-parallel expression is accepted where the schedule-only reader refused it
LOOSENING-CHECK e505ac682d2c: finding: a workflow_dispatch max-parallel expression is accepted where the schedule-only reader refused it
LOOSENING-CHECK dc6ddb21252e: not a loosening
LOOSENING-CHECK 5df73c162d23: not a loosening
LOOSENING-CHECK 7b27c74df403: not a loosening
LOOSENING-CHECK 592f9b841230: not a loosening
LOOSENING-CHECK a224489da769: not a loosening
LOOSENING-CHECK 164f04d19d4e: not a loosening
LOOSENING-CHECK 8425e4289f15: not a loosening
LOOSENING-CHECK e056f506200d: not a loosening
LOOSENING-CHECK cad08e654ccb: not a loosening
LOOSENING-CHECK 54543be67923: not a loosening
LOOSENING-CHECK 57fed6a5bc4b: not a loosening
LOOSENING-CHECK 4fa18f2dbaba: not a loosening
LOOSENING-CHECK f8558af162d1: not a loosening
LOOSENING-CHECK ebb7ac27d11d: not a loosening
LOOSENING-CHECK 24a3f1908601: not a loosening
LOOSENING-CHECK 810ec1aa1ab2: not a loosening
LOOSENING-CHECK c74ae5366472: not a loosening
LOOSENING-CHECK aeee4917625c: not a loosening
LOOSENING-CHECK 230fe8bbfd19: not a loosening
LOOSENING-CHECK 80e6342e82c1: not a loosening
LOOSENING-CHECK 85373b9d1d01: not a loosening
LOOSENING-CHECK f3c7b33135f9: not a loosening
LOOSENING-CHECK 4f68235b0b36: not a loosening
LOOSENING-CHECK 144700c267b3: not a loosening
LOOSENING-CHECK 591c59ccd880: not a loosening
LOOSENING-CHECK d6125fd1c3c0: not a loosening
LOOSENING-CHECK c514030f7773: not a loosening
LOOSENING-CHECK 50a8487aee10: not a loosening
LOOSENING-CHECK ba4d5b316b76: not a loosening
LOOSENING-CHECK fc3970b5484d: not a loosening
LOOSENING-CHECK 185d542d8ca4: not a loosening
LOOSENING-CHECK bae3036a3233: not a loosening
LOOSENING-CHECK cf62be72a2e3: not a loosening
LOOSENING-CHECK ae34913015b6: not a loosening
LOOSENING-CHECK 3da01f59a89b: not a loosening
LOOSENING-CHECK b072a96653ef: not a loosening
LOOSENING-CHECK 5accedc007a1: not a loosening
LOOSENING-CHECK b0e3a92ede7c: not a loosening
LOOSENING-CHECK 256915843077: not a loosening
LOOSENING-CHECK cb6194b25dde: finding: this case no longer checks the light-run label for a schedule event
LOOSENING-CHECK d18811e2ebab: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK a97b94f9424c: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK b6a5e5fa6b70: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK d753ec8a11de: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK fe9b138f8790: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK 1b477853972b: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK 0a0b5f014d42: finding: the escaped-descendant case no longer checks the former five-second wall-clock bound
LOOSENING-CHECK 54328c8c1ec5: finding: valid directory-list audit events are now accepted and incorporated into opened paths
LOOSENING-CHECK b6e291fe7751: finding: valid directory-list audit events are now accepted where master refused them
LOOSENING-CHECK 72a405281c55: not a loosening
LOOSENING-CHECK 615c8a38d051: not a loosening
LOOSENING-CHECK 0d84a8d9ea5c: finding: the workflow_dispatch seed-condition shape is accepted where the schedule-only shape reader refused it
VERDICT: NOT CONVERGED
