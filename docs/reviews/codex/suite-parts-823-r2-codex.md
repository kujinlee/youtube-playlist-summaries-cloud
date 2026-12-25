<!-- codex-review: model=gpt-6.1-sol effort=xhigh -->

Reviewed `1118564cf..b8bc4e666`. All four required suites ran and passed. The fixes have unresolved defects.

Evidence is under `/tmp/suite-r2-review.oPq2Ek`. The repository remains unchanged.

**CX-1 — MAJOR — scripts/ci-capacity.py, `_self_test_parts`, line 4132**

Input: 1,120 green records, `c.finish(1120, 1120, 10**100)`, exit 4.

The caller expands the claimed NOT RUN count into individual entries after `run_parts` returns, outside its deadline. It wrote **54,236,310 bytes in approximately one second** before I stopped it. A summary already rejected for mismatching its records also drives this loop when it claims the same huge NOT RUN count.

Accounting must take bounded time or reject the count. Neighbour probes with huge `total`, `ran`, and `passed` returned 2 promptly.

Evidence: [protocol.py](/tmp/suite-r2-review.oPq2Ek/protocol.py), [extra.py](/tmp/suite-r2-review.oPq2Ek/extra.py).

**CX-2 — MAJOR — scripts/ci-capacity.py, `_self_test.body`, line 4086**

Input: a child runs `_self_test` with a stop targeting its failed case `chosen`.

The catch emits an additional failed record, `part t6: its suite ended early: got RAISED Stopped`. Three records reach the parent while the child summary counts two. The parent exits 1 and reports a summary mismatch. A first-record probe on a green case similarly produces a fabricated failure.

The neighbour, `State.record(..., fatal=1)`, also produces an extra `RAISED Fatal` record and a summary mismatch. These deliberate control exceptions must reach `suite_stop` without becoming additional cases.

Evidence: [exceptions.py](/tmp/suite-r2-review.oPq2Ek/exceptions.py), including `Stopped`, `ProbeFirst`, and `Fatal1` results.

**CX-3 — MAJOR — scripts/suite_parts.py, `_end`, line 265**

Input: install a SIGCHLD handler that reaps with `os.waitpid(-1, os.WNOHANG)`; let it reap the part while `record` runs; then have `record` raise.

Cleanup treats `Popen.returncode is None` as proof that the leader remains unreaped. The fake kill recorded:

`signal=9, returncode=None, kernel_already_reaped=True`

Thus an acting signal is attempted after the kernel released the leader’s identity. Cleanup must not rely on that cached field after ownership was lost. This falsifies the module’s stated ownership guarantee.

I used a fake kill; PID reuse and an unrelated-process kill were not attempted.

Evidence: [reaper-stop.py](/tmp/suite-r2-review.oPq2Ek/reaper-stop.py), independently repeated by [reap-stop.py](/tmp/suite-r2-review.oPq2Ek/reap-stop.py).

**CX-4 — MAJOR — scripts/sweep-growth.jsonl, `suite-parts-823` row, line 415**

Input: `python3 scripts/check-sweep-growth.py --base a03ef0a22`, the pre-feature tree.

The calculator requires **1,973 seconds**: 1,168 for `suite_parts` and 805 for ci-capacity. The rewritten row grants **1,971**, so the check exits 1, two seconds short.

The row must cover the growth calculated from the committed registries and prices.

Evidence: [growth.log](/tmp/suite-r2-review.oPq2Ek/growth.log).

**CX-5 — MINOR — scripts/ci-capacity.py, `_self_test.body`, line 4088**

Input: after one green case, raise:

```python
class Bad(Exception):
    def __str__(self):
        raise RuntimeError("bad str")
raise Bad()
```

Formatting the exception raises before `child.record` executes. The parent receives no red record, exits **2**, and reports a summary mismatch. The child’s displayed error names `RuntimeError`, losing the original `Bad`.

An exception whose message cannot be formatted must still be relayed by type as a red case, giving exit 1.

Evidence: [exceptions.py](/tmp/suite-r2-review.oPq2Ek/exceptions.py), `BadString`.

**CX-6 — MINOR — scripts/ci-capacity.py, `_count_tail` docstring, line 4100**

Input: `c.finish(0, 0, 3)`, exit 2.

The whole caller prints `3 cases NOT RUN` and exits **2**, correctly following `fixture_git.suite_rc`. The changed comment says a run with NOT RUN cases “exits 4” without the zero-ran exception. Its `# 606 cases` reference is also stale; HEAD declares 1,120.

The comment must describe the actual exit rule and declaration.

Evidence: [edge-bounds.py](/tmp/suite-r2-review.oPq2Ek/edge-bounds.py), `ALL_NOTRUN`.

**CX-7 — MINOR — scripts/suite_parts.py, module cleanup bound and `_end`, lines 40 and 273**

Input: 25 live marker-writing stand-ins, with a fake kill raising `PermissionError`.

After the shared deadline expires, every remaining leader still receives a minimum 0.1-second wait. Cleanup took **7.45, 7.55, and 7.52 seconds**, contradicting “5 s in all.” A deterministic fake clock gives exactly 7.4 seconds.

The reaping loop must respect the shared bound, or the stated bound must describe the additional waits. I ended and reaped all stand-ins afterward.

Evidence: [end-real.py](/tmp/suite-r2-review.oPq2Ek/end-real.py), [edge-bounds.py](/tmp/suite-r2-review.oPq2Ek/edge-bounds.py).

## Held

With temporary HOME, the required suites exited 0:

| Suite | Result |
|---|---:|
| `suite_parts.py --self-test` | 51/51 |
| `ci-capacity.py --self-test` | 1120/1120 |
| `check-selftest-counts.py --self-test` | 129/129 |
| `check-fixture-variation.py --self-test` | 87/87 |

Every requested claim was exercised:

- **A:** The real ci-capacity caller rejected trailing bytes without newline, a complete red record missing its newline, a blank protocol line, negatives in all four summary positions, floats and both booleans in every numeric position, repeated keys, repeated summaries, oversized JSON integers, and mismatched huge counts. CX-1 is the remaining count-handling defect.
- **B:** A red record after the summary was relayed with its name and detail, made the part a problem, and gave exit 1. A green record after the summary gave 2.
- **C:** Ignored SIGCHLD and missing `waitid` started nothing and printed CANNOT RUN, exit 2, through both callers. Pre-existing reapers and `SA_NOCLDWAIT` did start a part, then reported lost status, exit 2; their descendants could outlive the call. The SIGCHLD and `waitid` self-test blocks restored state when the drive raised and when the assertion failed. CX-3 covers the reaper/interruption interaction.
- **D:** Traced start boundaries and injected failures in argument construction, temporary-file creation, pipe creation, `_Part`, nonblocking setup, `Popen`, and closing the write end. No process remained after the covered failures. An unset process produced no kill call. In the stated post-`Popen` assignment gap, the child lived until its starter exited, then its watcher ended it.
- **E:** Mid-line, between-case, missing-summary, and post-summary cuts stayed non-green. An earlier red retained exit 1. A finished fast part was retained beside a hung part. When a slow callback crossed the global deadline before a queued finished part was read, that part was explicitly reported cut, as the documented between-record rule specifies.
- **F:** Ordinary `ValueError`, `SystemExit`, and `KeyboardInterrupt` reached the parent as named red cases, exit 1. NOT RUN combinations gave the `suite_rc` results 4, 1, and 2. CX-2 and CX-5 are the exceptions.
- **G:** All **60 runner mutants**, alone and loaded, failed their named cases. Maximum times were **95.14 s** and **96.92 s**, within derived limits **203.38 s** and **292.65 s**. All **nine caller mutants** failed their named cases; maxima were **143.90 s** and **147.04 s**, below the 600-second limit. Unsafe signaling paths used fakes. All mutation anchors resolved uniquely and pins matched 60/487. Runner mutant means were **18.24/19.03 s**, compared with the 19-second estimate; historical timing prose is not a new measurement. CX-4 is the ledger discrepancy.
- **G, healthy load and T5:** With six CPU workers active, three healthy runner runs passed in **12.58–12.99 s**, and ci-capacity passed **1120/1120**. Four concurrent loaded controls also passed. The complete `git archive HEAD | tar -x` copy, with no Git repository, passed the **unmutated 1120/1120** suite: **none of the alleged six T5 reds occurred**. Absence of Git alone does not reproduce them.
- **H:** Reviewed changed comments, messages, docstrings, registry entries, prices, and all 177 flagged contexts. CX-2, CX-3, CX-6, and CX-7 identify inaccurate claims. The closing answers also identify deliberate acceptance changes in older flagged APIs.

Detailed results are in [mutations-results.json](/tmp/suite-r2-review.oPq2Ek/mutations-results.json), [loaded-mutants-results.json](/tmp/suite-r2-review.oPq2Ek/loaded-mutants-results.json), and [boundaries-final.log](/tmp/suite-r2-review.oPq2Ek/boundaries-final.log).

## Not checked

No requested A–H probe remains unrun. Linux execution and actual GitHub-runner pricing were not measured. No unrelated-process kill was attempted. `check-plan-code.py --mutate` was not run.

## Loosening answers
LOOSENING-CHECK c648ae32c940: finding: dispatch is allowed with the marker present when the convergence checker returns FINISHED; master blocked it
LOOSENING-CHECK 87d62672d29a: finding: a FINISHED convergence record opens dispatch without deleting the marker, which master required
LOOSENING-CHECK 09a6cebca519: not a loosening
LOOSENING-CHECK 1dcdc07e6019: not a loosening
LOOSENING-CHECK 38dda95f0cb0: not a loosening
LOOSENING-CHECK b88869bc1472: not a loosening
LOOSENING-CHECK c8445c174cc5: not a loosening
LOOSENING-CHECK ccf4f7ea2a50: not a loosening
LOOSENING-CHECK 7c0577324d4c: not a loosening
LOOSENING-CHECK 681d4e161f9e: not a loosening
LOOSENING-CHECK 875c8f8ad69f: not a loosening
LOOSENING-CHECK 83a6c7fce9dd: not a loosening
LOOSENING-CHECK bdb0215b2271: not a loosening
LOOSENING-CHECK 69e4f96712d6: finding: _now accepts a malformed row as NO_STATUS instead of raising ValueError
LOOSENING-CHECK 256f9f5ca8b4: finding: _now accepts a malformed row as NO_STATUS instead of raising ValueError
LOOSENING-CHECK 33984596f11b: finding: a line with too few cells returns NO_STATUS where master raised ValueError
LOOSENING-CHECK cc8522f1e3b5: not a loosening
LOOSENING-CHECK e0efa39c4b5a: not a loosening
LOOSENING-CHECK b13729c63b96: not a loosening
LOOSENING-CHECK 9808e98762bd: not a loosening
LOOSENING-CHECK 297faf1da6c6: not a loosening
LOOSENING-CHECK 67410fad0292: not a loosening
LOOSENING-CHECK 16d172707be7: not a loosening
LOOSENING-CHECK de782abd0d47: not a loosening
LOOSENING-CHECK 5269a32ffc21: not a loosening
LOOSENING-CHECK ac098b6d6dc6: not a loosening
LOOSENING-CHECK ada31e99a68b: not a loosening
LOOSENING-CHECK 6c004566dae4: not a loosening
LOOSENING-CHECK a44723e47a06: not a loosening
LOOSENING-CHECK b33e8ed9916b: not a loosening
LOOSENING-CHECK efee3add6148: not a loosening
LOOSENING-CHECK 9752fc966f7a: not a loosening
LOOSENING-CHECK fe135b1d54f7: not a loosening
LOOSENING-CHECK 0266d6e842dc: not a loosening
LOOSENING-CHECK 9ea3edf114c2: not a loosening
LOOSENING-CHECK 2c61c79d7fd9: not a loosening
LOOSENING-CHECK af99ab998a1d: not a loosening
LOOSENING-CHECK a760b926e1e4: not a loosening
LOOSENING-CHECK 8fae997f53f3: not a loosening
LOOSENING-CHECK 5a633dcab9d3: not a loosening
LOOSENING-CHECK 49e05b2b0b7a: not a loosening
LOOSENING-CHECK 6f80b1bc38c4: not a loosening
LOOSENING-CHECK 6a9a7b835c10: not a loosening
LOOSENING-CHECK 8c17d8af480c: not a loosening
LOOSENING-CHECK 76ba8912a772: not a loosening
LOOSENING-CHECK 236573875210: not a loosening
LOOSENING-CHECK 397caece3aba: not a loosening
LOOSENING-CHECK 2a335c09197f: not a loosening
LOOSENING-CHECK 7221e735c315: not a loosening
LOOSENING-CHECK 4d0e6e6eb5c4: not a loosening
LOOSENING-CHECK 357de6b165b0: not a loosening
LOOSENING-CHECK 10fef712aff3: not a loosening
LOOSENING-CHECK 978e8216fb96: not a loosening
LOOSENING-CHECK 0201eaf3ab97: not a loosening
LOOSENING-CHECK 4a1f942984b0: not a loosening
LOOSENING-CHECK fbe75e869409: not a loosening
LOOSENING-CHECK 08f08bcc90fb: not a loosening
LOOSENING-CHECK 1cd608941af8: not a loosening
LOOSENING-CHECK bd349ab68b49: not a loosening
LOOSENING-CHECK f295d2ca5c07: not a loosening
LOOSENING-CHECK e6bfc36cc4f8: not a loosening
LOOSENING-CHECK ea477cbbb7f2: not a loosening
LOOSENING-CHECK 088930bd4072: not a loosening
LOOSENING-CHECK e7afe24ee241: not a loosening
LOOSENING-CHECK 53618a5e2a1b: not a loosening
LOOSENING-CHECK f15ccaa6751e: not a loosening
LOOSENING-CHECK e73789a072ac: not a loosening
LOOSENING-CHECK d1fb8e099801: not a loosening
LOOSENING-CHECK d5dd51edaf1d: not a loosening
LOOSENING-CHECK ccb1252d67c2: not a loosening
LOOSENING-CHECK 4f1c22f4bb12: not a loosening
LOOSENING-CHECK 21b5fcde0784: not a loosening
LOOSENING-CHECK d048bba635db: not a loosening
LOOSENING-CHECK d62cbf799a38: not a loosening
LOOSENING-CHECK e8fc5494818c: not a loosening
LOOSENING-CHECK 8c409481f33e: not a loosening
LOOSENING-CHECK faf461af6537: not a loosening
LOOSENING-CHECK e8e23aba61b1: not a loosening
LOOSENING-CHECK 39b8d7d69979: not a loosening
LOOSENING-CHECK 2cad6f25a659: not a loosening
LOOSENING-CHECK b58a9969d698: not a loosening
LOOSENING-CHECK 34a253092218: not a loosening
LOOSENING-CHECK 43dde90e9160: not a loosening
LOOSENING-CHECK cd8ad5949499: not a loosening
LOOSENING-CHECK fc3ee4738a59: not a loosening
LOOSENING-CHECK fbee51ddae06: not a loosening
LOOSENING-CHECK 8755b5aa865f: not a loosening
LOOSENING-CHECK f2b4bebc106b: not a loosening
LOOSENING-CHECK 21214fe7eb26: not a loosening
LOOSENING-CHECK 1df823cb07b2: not a loosening
LOOSENING-CHECK deed7a246614: not a loosening
LOOSENING-CHECK b06079e72dc3: not a loosening
LOOSENING-CHECK e3b9b120e43e: not a loosening
LOOSENING-CHECK 2b3dab98957f: not a loosening
LOOSENING-CHECK 0e08f8a46604: not a loosening
LOOSENING-CHECK fee7d2722446: not a loosening
LOOSENING-CHECK 6bab205eae21: not a loosening
LOOSENING-CHECK 61bb9bf80f5c: not a loosening
LOOSENING-CHECK b532243be638: not a loosening
LOOSENING-CHECK dfb39ce484b2: not a loosening
LOOSENING-CHECK b821d1e44859: not a loosening
LOOSENING-CHECK acf99d2f364f: not a loosening
LOOSENING-CHECK 4a96f5f73996: not a loosening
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
LOOSENING-CHECK 868d20fa20ac: not a loosening
LOOSENING-CHECK ecc5340cc46e: not a loosening
LOOSENING-CHECK 7289967f9ccd: not a loosening
LOOSENING-CHECK 5a36cb6b31cc: finding: a self-test step with continue-on-error: false followed by a comment is now admitted
LOOSENING-CHECK 4ec62987b7ef: finding: a self-test step with continue-on-error: false followed by a comment is now admitted
LOOSENING-CHECK dfc963c611f9: finding: a self-test step with continue-on-error: false followed by a comment is now admitted
LOOSENING-CHECK 7afcd3505864: finding: a self-test step with continue-on-error: false followed by a comment is now admitted
LOOSENING-CHECK d0d648d38aed: not a loosening
LOOSENING-CHECK 6f14b030c6f4: not a loosening
LOOSENING-CHECK f74d88a7be07: not a loosening
LOOSENING-CHECK 247d028c6fe2: not a loosening
LOOSENING-CHECK 48bac9ada42e: not a loosening
LOOSENING-CHECK 1b44b224eed6: not a loosening
LOOSENING-CHECK 0ab476c60434: not a loosening
LOOSENING-CHECK 45cea1cdaaf2: not a loosening
LOOSENING-CHECK ddbc6df40d30: finding: subject ignores a duplicate declaration in the body that master rejected with ValueError
LOOSENING-CHECK 8e85ccf4fc2d: finding: historical ignores a duplicate or empty declaration in the body that master rejected
LOOSENING-CHECK 881a5906e547: finding: historical ignores a duplicate or empty declaration in the body that master rejected
LOOSENING-CHECK 2ca733467fd4: not a loosening
LOOSENING-CHECK 241823418755: finding: the relative title span permits calls past the previous absolute cutoff after a slow child startup
LOOSENING-CHECK a085d7a44b1a: not a loosening
LOOSENING-CHECK 12050da42a8d: not a loosening
LOOSENING-CHECK 25e28ada3d22: finding: the relative title span permits calls past the previous absolute cutoff after a slow child startup
LOOSENING-CHECK c2e986b34e54: finding: the relative title span permits calls past the previous absolute cutoff after a slow child startup
LOOSENING-CHECK 3ae914a82c80: finding: the relative title span permits calls past the previous absolute cutoff after a slow child startup
LOOSENING-CHECK 856ec688d4f4: not a loosening
LOOSENING-CHECK 7520cc5216ca: finding: a build lock acquired during the title pass may clear during BUILD_WAIT and produce 200 where master returned 409
LOOSENING-CHECK e40a6db619cf: not a loosening
LOOSENING-CHECK af7ee4d018ad: finding: a build lock acquired during the title pass may clear during BUILD_WAIT and produce 200 where master returned 409
LOOSENING-CHECK 5088c969183f: finding: a build lock acquired during the title pass may clear during BUILD_WAIT and produce 200 where master returned 409
LOOSENING-CHECK 122fff25041d: not a loosening
LOOSENING-CHECK 74f8dcfe2769: not a loosening
LOOSENING-CHECK e8e007fd1d9d: not a loosening
LOOSENING-CHECK d0bd8c928006: not a loosening
LOOSENING-CHECK 9f119d3b0ff1: finding: the relative title span permits calls past the previous absolute cutoff after a slow child startup
VERDICT: NOT CONVERGED
