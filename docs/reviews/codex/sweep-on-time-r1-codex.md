<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — BLOCKER — [scripts/start-full-sweep.py:48](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/sweep-on-time-1070/scripts/start-full-sweep.py:48), `due` — claim C.** An unreadable run can be treated as a reason to do nothing. For a recent row with a valid `createdAt` and `databaseId`, but `"status": null`, `null != "completed"`, so `due` returns `False` and reports that no sweep is due. An unknown status string has the same effect. Conversely, a completed row with `"conclusion": null` is treated as a finished non-green run and permits another start. The inspection shows no validation of status or conclusion values before those decisions. Repeated unreadable responses can silently suppress both starters. Validate the fields and their permitted combinations, and return `CannotRun` for unknown or missing information before making a decision.

**CX-2 — MAJOR — [scripts/start-full-sweep.py:39](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/sweep-on-time-1070/scripts/start-full-sweep.py:39), `LIST` and `due` — claim C.** The listing is capped at 20 without detecting truncation. If the newest 20 master dispatches within 12 hours finished red, while the 21st is still running or green, the returned list causes another dispatch. `due` scans all rows it receives, but it cannot see the omitted run. Paginate the relevant window, or fail closed when the listing may be incomplete.

**CX-3 — MAJOR — [scripts/ci-capacity.py:2851](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/sweep-on-time-1070/scripts/ci-capacity.py:2851), `_light_kind` — claim D.** Every CI `workflow_dispatch` is labelled “the nightly sweep,” including a dispatch off master, where the sweep job is deliberately skipped. The capacity display consequently reports the nightly sweep’s table job count for a run that does not run that matrix. Require the master branch in the classification and give other dispatches their own description.

**CX-4 — MINOR — [scripts/ci-capacity.py:857](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/sweep-on-time-1070/scripts/ci-capacity.py:857), `ci_schedule_parallel` — flagged loosening.** The parser now accepts a `workflow_dispatch` max-parallel expression that master refused, and refuses the former `schedule` expression. This is consistent with the new workflow, but it is a loosening under the requested literal test. If the parser must preserve master’s refusal set, bind acceptance to an independently verified trigger and sweep configuration instead of accepting the new expression alone.

## Held

- **A:** The inspected conditions cover the intended cases: PRs and batch pushes run the sweep; master pushes skip its aggregate; master dispatches run it; off-master dispatches run both aggregates and make them red. Both verify halves feed the always-running `verify` aggregate. The shared heavy concurrency group can replace a pending run, as its comments state; I found no green required check from that cancellation in the inspected conditions.
- **B:** The dispatch selects the full manifest through the non-PR path, uses two seeds and the longer timeout, uploads shard records, and reaches the master alert and green-marker steps. I did not establish the file-open audit’s end-to-end execution.
- **C:** Not held: CX-1 and CX-2. The documented simultaneous-call race can also queue two dispatches.
- **D:** Not held: CX-3. The green marker remains restricted to successful first-attempt master dispatches; the cost reader recognizes dispatch as multi-seed.
- **E:** The fallback grants `contents: read` and `actions: write`; its failed starter step makes the fallback job red. The workflow explicitly notes that no direct alert watches that failure.
- **F:** The new cases and mutation edits were inspected, but their named failures were not independently exercised.
- **G:** The principal process documentation reflects the new dispatch and fallback. Historical schedule wording remains in comments and diagnostic text; I did not verify every changed marketplace entry against its consumers.

## Not checked

- **A:** Live branch-protection configuration and GitHub’s actual check association and concurrency behavior.
- **B:** An end-to-end dispatched sweep, including the file-open audit and issue creation.
- **C:** Live `gh` pagination, API shapes and concurrent dispatch timing; no network commands or starter invocation were run.
- **D:** Live reader output against GitHub data.
- **E:** An actual token-authorized dispatch and external notification settings.
- **F:** Mutation execution and independent removal tests.
- **G:** The source data behind the changed lateness statistics and all marketplace consumer behavior.

## Loosening answers
LOOSENING-CHECK c648ae32c940: not a loosening
LOOSENING-CHECK 87d62672d29a: not a loosening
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
LOOSENING-CHECK 69e4f96712d6: not a loosening
LOOSENING-CHECK 256f9f5ca8b4: not a loosening
LOOSENING-CHECK 33984596f11b: not a loosening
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
LOOSENING-CHECK 5116ece1dff0: not a loosening
LOOSENING-CHECK 6363c1e719ff: not a loosening
LOOSENING-CHECK de5af615efcd: not a loosening
LOOSENING-CHECK 16b94d45396a: not a loosening
LOOSENING-CHECK 8c6a53ca575f: not a loosening
LOOSENING-CHECK ad149546ec01: not a loosening
LOOSENING-CHECK b46847a18f5a: not a loosening
LOOSENING-CHECK 356030be08ec: not a loosening
LOOSENING-CHECK 46b25a215b7f: not a loosening
LOOSENING-CHECK 775ea60e354d: not a loosening
LOOSENING-CHECK b0e5abc75c9a: not a loosening
LOOSENING-CHECK fbe4485ad529: not a loosening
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
LOOSENING-CHECK 997444eb5e3e: not a loosening
LOOSENING-CHECK cdbe096dd63f: not a loosening
LOOSENING-CHECK 8aff44e8da09: finding: a workflow_dispatch max-parallel expression is accepted where master refused it
LOOSENING-CHECK e505ac682d2c: finding: a workflow_dispatch max-parallel expression avoids the refusal that master issued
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
LOOSENING-CHECK cb6194b25dde: not a loosening
LOOSENING-CHECK 868d20fa20ac: not a loosening
LOOSENING-CHECK ecc5340cc46e: not a loosening
LOOSENING-CHECK 7289967f9ccd: not a loosening
LOOSENING-CHECK 5a36cb6b31cc: not a loosening
LOOSENING-CHECK 4ec62987b7ef: not a loosening
LOOSENING-CHECK dfc963c611f9: not a loosening
LOOSENING-CHECK 7afcd3505864: not a loosening
LOOSENING-CHECK d18811e2ebab: not a loosening
LOOSENING-CHECK a97b94f9424c: not a loosening
LOOSENING-CHECK b6a5e5fa6b70: not a loosening
LOOSENING-CHECK d753ec8a11de: not a loosening
LOOSENING-CHECK fe9b138f8790: not a loosening
LOOSENING-CHECK 1b477853972b: not a loosening
LOOSENING-CHECK 0a0b5f014d42: not a loosening
LOOSENING-CHECK d0d648d38aed: not a loosening
LOOSENING-CHECK 6f14b030c6f4: not a loosening
LOOSENING-CHECK f74d88a7be07: not a loosening
LOOSENING-CHECK 247d028c6fe2: not a loosening
LOOSENING-CHECK 48bac9ada42e: not a loosening
LOOSENING-CHECK 1b44b224eed6: not a loosening
LOOSENING-CHECK 0ab476c60434: not a loosening
LOOSENING-CHECK 45cea1cdaaf2: not a loosening
LOOSENING-CHECK 54328c8c1ec5: not a loosening
LOOSENING-CHECK b6e291fe7751: not a loosening
LOOSENING-CHECK ddbc6df40d30: not a loosening
LOOSENING-CHECK 8e85ccf4fc2d: not a loosening
LOOSENING-CHECK 881a5906e547: not a loosening
LOOSENING-CHECK 2ca733467fd4: not a loosening
LOOSENING-CHECK 72a405281c55: not a loosening
LOOSENING-CHECK 615c8a38d051: not a loosening
LOOSENING-CHECK 0d84a8d9ea5c: not a loosening
LOOSENING-CHECK 241823418755: not a loosening
LOOSENING-CHECK a085d7a44b1a: not a loosening
LOOSENING-CHECK 12050da42a8d: not a loosening
LOOSENING-CHECK 25e28ada3d22: not a loosening
LOOSENING-CHECK c2e986b34e54: not a loosening
LOOSENING-CHECK 3ae914a82c80: not a loosening
LOOSENING-CHECK 856ec688d4f4: not a loosening
LOOSENING-CHECK 7520cc5216ca: not a loosening
LOOSENING-CHECK e40a6db619cf: not a loosening
LOOSENING-CHECK af7ee4d018ad: not a loosening
LOOSENING-CHECK 5088c969183f: not a loosening
LOOSENING-CHECK 122fff25041d: not a loosening
LOOSENING-CHECK 74f8dcfe2769: not a loosening
LOOSENING-CHECK e8e007fd1d9d: not a loosening
LOOSENING-CHECK 6f6f7189a67f: not a loosening
LOOSENING-CHECK 4915297a6f5e: not a loosening
LOOSENING-CHECK 466d04a075f8: not a loosening
LOOSENING-CHECK 640fcb96c37d: not a loosening
LOOSENING-CHECK d0bd8c928006: not a loosening
LOOSENING-CHECK 9f119d3b0ff1: not a loosening
VERDICT: NOT CONVERGED
