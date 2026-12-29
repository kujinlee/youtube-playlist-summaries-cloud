<!-- codex-review: model=gpt-6.1-terra effort=high -->

CX-1 — **MINOR** — [ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-1099/scripts/ci-capacity.py:4665), `_task2_cases`: Claim C and loosening check `060b3c7155ec`.

The new EOF assertion passes for an exited grandchild that has not yet been reaped; the old `kill(pid, 0)` check treated that process-table entry as still present and failed after its polling period. This follows from the two assertions and POSIX process semantics; I did not reproduce an unreaped zombie in this review. I did **not** establish a fault in `deadline_run` that the new case passes: delayed reaping by init is distinct from a failure to kill the process. The coordinator’s choice to count termination as sufficient is coherent, but it is still a loosening under the merge gate’s stated definition.

Fix: if disappearance from the process table is required, observe reaping separately. If termination is the intended requirement, retain the EOF assertion and record this explicit loosening for the gate.

## Held

- **A:** In an isolated copy, each goals-page option mutation exited 1 and printed the exact `backlog #1092` case as failed. Neither wrote a file in the starting directory, which contained a literal `~` directory. The `finally` restores the working directory before the temporary fixture is removed.
- **B:** For the provided suite entry points, `t12` runs in its own process on a normal whole-suite run; `--part all` reaches this case before the other parts. The code before the case does not start a competing process-launching thread. The fixture waits for `life` or 300 seconds, and `dead` is read before `life` is closed. The nominal waits in between are shorter than 300 seconds; this is not an unconditional wall-clock guarantee under an arbitrarily suspended process.
- **C:** EOF establishes termination and descriptor closure. It does not establish reaping; CX-1 records the gate’s narrower comparison. I found no `deadline_run` fault that accounts for the difference.
- **D:** The five output options across the four generators use `page_chrome.home_path`; the two earlier helper copies are removed. The moved helper has the same implementation as those copies.
- **E:** The closing sentences are supported by the code and the recorded round 1 evidence, subject to the limits below. The reported SIGKILL and mutation timings are measurements, not independently repeated here.

## Not checked

- **A:** I did not inject every possible exception or interruption into fixture setup and cleanup.
- **B:** I did not run the full capacity suite, the interrupt matrix, or the two long mutations; I did not test Linux.
- **C:** I did not run a zombie-reaping experiment or establish a missed `deadline_run` fault.
- **D:** I did not exercise every command-line option and environment combination.
- **E:** I did not independently repeat the reported SIGKILL trials, mutation timings, or full CI sweep.

The isolated prototype was deleted. No repository file was changed.

## Loosening answers
LOOSENING-CHECK 771d4701bbb0: not a loosening
LOOSENING-CHECK 2387b45deafa: not a loosening
LOOSENING-CHECK 80d4df3a2f8d: not a loosening
LOOSENING-CHECK e4e14d8702b2: not a loosening
LOOSENING-CHECK 0b0101390dd4: not a loosening
LOOSENING-CHECK 6ee6a327c709: not a loosening
LOOSENING-CHECK 8b86d2d9da40: not a loosening
LOOSENING-CHECK 1dc6e0473b2f: not a loosening
LOOSENING-CHECK 3e224a28fe50: not a loosening
LOOSENING-CHECK f471f18f700b: not a loosening
LOOSENING-CHECK ed212f61b52c: not a loosening
LOOSENING-CHECK 02587e893496: not a loosening
LOOSENING-CHECK af8d72b26d89: not a loosening
LOOSENING-CHECK 7c0a8f68a6b5: not a loosening
LOOSENING-CHECK 37d43ece1936: not a loosening
LOOSENING-CHECK bf9bb10420c4: not a loosening
LOOSENING-CHECK 1ab651746bfc: not a loosening
LOOSENING-CHECK ca3d38e626e4: not a loosening
LOOSENING-CHECK e373e6581541: not a loosening
LOOSENING-CHECK 628fe93ae36e: not a loosening
LOOSENING-CHECK fc474937fe6e: not a loosening
LOOSENING-CHECK eccaf3e011d4: not a loosening
LOOSENING-CHECK 2306f267b8e8: not a loosening
LOOSENING-CHECK 4227665da5cb: not a loosening
LOOSENING-CHECK 7d9f6a6618e2: not a loosening
LOOSENING-CHECK 1336fd5b965a: not a loosening
LOOSENING-CHECK 442126c34938: not a loosening
LOOSENING-CHECK 90f340196a59: not a loosening
LOOSENING-CHECK 0a8820552a3f: not a loosening
LOOSENING-CHECK ebbc3ab643ca: not a loosening
LOOSENING-CHECK 49d521cac611: not a loosening
LOOSENING-CHECK 998b4a5ad234: not a loosening
LOOSENING-CHECK 817270d89cb2: not a loosening
LOOSENING-CHECK 2e894e5fadb3: not a loosening
LOOSENING-CHECK edda9e51b13e: not a loosening
LOOSENING-CHECK 8a88a2b02fc2: not a loosening
LOOSENING-CHECK 9bcd9460471c: not a loosening
LOOSENING-CHECK 85e573d6c7bc: not a loosening
LOOSENING-CHECK 916085b1adbb: not a loosening
LOOSENING-CHECK 122bb4997933: not a loosening
LOOSENING-CHECK fcf3ea2b71ce: not a loosening
LOOSENING-CHECK 47fce55ca973: not a loosening
LOOSENING-CHECK 7b6490eac0fa: not a loosening
LOOSENING-CHECK 1a65f5bb6619: not a loosening
LOOSENING-CHECK 4fc77331712a: not a loosening
LOOSENING-CHECK 9b3787aa5bba: not a loosening
LOOSENING-CHECK ec80da220f32: not a loosening
LOOSENING-CHECK b3487060ba5c: not a loosening
LOOSENING-CHECK f99388d04682: not a loosening
LOOSENING-CHECK 783b71b00cdc: not a loosening
LOOSENING-CHECK 72e913360d2f: not a loosening
LOOSENING-CHECK 15e86fdd433e: not a loosening
LOOSENING-CHECK 060b3c7155ec: finding: an exited but unreaped grandchild passes the EOF assertion although the old PID existence check refused it
LOOSENING-CHECK b0c183b9a3bb: not a loosening
LOOSENING-CHECK 1dc528c6fdaf: not a loosening
LOOSENING-CHECK e4382b2b5dd5: not a loosening
LOOSENING-CHECK 588e4ca11d7d: not a loosening
LOOSENING-CHECK 620dba0e241b: not a loosening
VERDICT: CONVERGED
