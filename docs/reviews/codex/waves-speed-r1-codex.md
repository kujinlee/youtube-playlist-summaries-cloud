<!-- codex-review: model=gpt-6.1-terra effort=high -->

- **CX-1 — BLOCKER — [check-explain-waves.py:5312](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/waves-speed/scripts/check-explain-waves.py:5312), `_naming` / `_end_run` — Claim F.** Cleanup treats a substring of any process’s arguments or environment as proof that the process belongs to the run, then sends it `SIGKILL`. In a safe probe, a process I started with an argument ending in `waves-owned-unrelated` was selected when the folder was `waves-owned`. I did **not** call `_end_run` on it. A foreign process can therefore be killed merely because it names a matching path; PID reuse between discovery and `kill` is another ownership gap. On Linux, an unreadable `/proc/<pid>/environ` also causes that process to be skipped, even if its command line could have matched. Fix: track processes the run actually starts using an ownership mechanism that remains valid across PID reuse; do not infer ownership from arbitrary argument or environment text.

- **CX-2 — MAJOR — [check-explain-waves.py:5280](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/waves-speed/scripts/check-explain-waves.py:5280), `_self_test_whole` — Claim B.** Case *counts* are checked, but case identities are not. A stub part that recorded the same passing name twice and reported `2/2`, total 2, produced `2/2 self-test cases passed` and exit 0 in a small run. Thus one missing case can be replaced by a duplicate without a problem. A summary with no declared total is also accepted by `suite_parts`; the parent does not independently require the expected total. Problems can additionally leave a visually green `N/N` total even though the exit is 2. Fix: require the expected total and validate unique case identities against an independently established inventory; make the printed total indicate an incomplete run.

- **CX-3 — MINOR — [check-explain-waves.py:177](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/waves-speed/scripts/check-explain-waves.py:177), `free_port` — Flagged binder path.** A supplied callable whose `__bool__` is false is now ignored. In a probe, such a binder always returned the live port, but the new function used the fallback and returned 25001; the old function would exhaust its attempts and raise `NotRun`. Fix: choose the default with `bind is None`, not truthiness.

## Held

- **A:** A clean control run completed with `428/428`, exit 0, in 39 seconds. That output does not print passing case names, so it does not establish the claimed name-by-name equivalence. The split groups and fixture changes were inspected, but equivalence of every old case’s world and dependencies is not established.
- **B:** A missing summary, deadline and red-case propagation have explicit harness cases. Duplicate identity and absent totals are not protected: CX-2. Reported not-run cases use exit 4, rather than the question’s stated exit 2.
- **C:** The wave-3 acceptance cases execute compiled shipped code through a replacement file, with an added fork hook and launcher globals. They no longer exercise starting the shipped file’s own text, including behavior that reads that text; the comment states this. `real_claim` and the tray real-server case still start the shipped file. The launcher test checks `__main__`, `__file__`, arguments, exit status and lifeline behavior for a stand-in.
- **D:** The answers check is skipped only in the local `ports()` helper while its sockets are held; its `finally` releases them after the list is constructed. The separate falsey-binder regression is CX-3.
- **E:** A part selects one of 30 blocks from PID modulo 30, retrying when the first TCP port is already bound. Thirty-two simultaneous parts cannot all reserve blocks. The range ends below Linux’s default ephemeral range. The shipped server’s self-test also uses 20000–29999, but reserves individual ports using UDP rather than this TCP block lock, so these schemes do not coordinate.
- **F:** Refuted by CX-1. The run folder itself is created with `mkdtemp`; the more serious demonstrated issue is selection of unrelated processes. The macOS path uses `ps`; Linux uses `/proc`, with the visibility limitation described in CX-1.
- **G:** The part deadline is 600 seconds; the mutation harness’s untimed control has a 120-second limit and kills the parent on timeout. Parts start in separate sessions and watch their parent; a detached shipped server and the run folder can remain after a killed parent, as the code itself notes. A slow four-CPU Linux timing run was not performed.
- **H:** The manifest has 354 old entries and 373 new entries: 19 added and two changed. Every old-text anchor in those 21 entries occurs exactly once in the current source. The parent prints red records in the harness’s expected `[FAIL] name: got …` shape. The growth row’s arithmetic is 19 × 61 + 185 = 1344 seconds.
- **I:** The changed shipping reason identifies both importers as excluded governance scripts, and the shipping-set pin records the new import edge. The control output gives the declared count. The remaining readers were not all executed.

## Not checked

- **A:** Exact old/new case-name inventory and every cross-part dependency.
- **B:** A full matrix of broken real part copies, including all wrong-total and deadline variants.
- **C:** A server or acceptance-code mutation comparison proving which previously killed mutations now survive.
- **D:** No further unchecked path identified beyond the binder issue.
- **E:** Collision frequency under eight concurrent sweep workers, and every fixed repository port in the range.
- **F:** A Linux execution of the cleanup scanner, PID-reuse reproduction, and folder replacement races.
- **G:** Slow-runner timing, contention-induced failures, and a killed-parent experiment.
- **H:** Execution of each of the 21 changed mutation entries and verification that each produces exactly its expected red name once. The full mutation sweep was not run.
- **I:** Execution of all named readers and acceptance commands; package contents were not independently built and inspected.

## Loosening answers
LOOSENING-CHECK 78c8ea4d682f: finding: a falsey supplied binder is ignored, allowing a fallback port where the old binder would exhaust its attempts and refuse
LOOSENING-CHECK 2386e4281be6: not a loosening
LOOSENING-CHECK 832446ea4226: not a loosening
LOOSENING-CHECK bca085434491: not a loosening
LOOSENING-CHECK b94adf4be057: not a loosening
LOOSENING-CHECK 9155f5677691: not a loosening
LOOSENING-CHECK fc4d12927be4: not a loosening
LOOSENING-CHECK 29074699ece6: not a loosening
LOOSENING-CHECK 7c21c82fc415: not a loosening
LOOSENING-CHECK 10bb70debaac: not a loosening
LOOSENING-CHECK e6e8b8b767be: not a loosening
LOOSENING-CHECK af5586c4342c: not a loosening
LOOSENING-CHECK 748205038cba: not a loosening
LOOSENING-CHECK 795cf8e35deb: not a loosening
LOOSENING-CHECK 9e16dd60b63f: not a loosening
LOOSENING-CHECK 5a9a27b48402: not a loosening
LOOSENING-CHECK 1e85d8d70c6d: not a loosening
LOOSENING-CHECK b26c04dcf3a2: not a loosening
LOOSENING-CHECK 48a3186d1e5a: not a loosening
LOOSENING-CHECK b5b35c0a3999: not a loosening
LOOSENING-CHECK c6fec0f910f8: not a loosening
LOOSENING-CHECK ee089bcf7500: not a loosening
LOOSENING-CHECK 12dbf75491bb: not a loosening
LOOSENING-CHECK 0964f6d002ba: not a loosening
LOOSENING-CHECK bb01390fd889: not a loosening
LOOSENING-CHECK eccde6266386: not a loosening
LOOSENING-CHECK 81c47b69a7d4: not a loosening
LOOSENING-CHECK ede26df7f58b: not a loosening
LOOSENING-CHECK 07160b85d5aa: not a loosening
LOOSENING-CHECK 222a1486e685: not a loosening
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
LOOSENING-CHECK b0c183b9a3bb: not a loosening
LOOSENING-CHECK 1dc528c6fdaf: not a loosening
VERDICT: NOT CONVERGED
