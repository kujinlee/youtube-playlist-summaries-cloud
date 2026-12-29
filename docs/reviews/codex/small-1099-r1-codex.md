<!-- codex-review: model=gpt-6.1-terra effort=high -->

CX-1 — **MAJOR** — [ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-1099/scripts/ci-capacity.py:4633), `_task2_cases` / `Started`: Claims A and B.

`subprocess.Popen` is replaced process-wide. Any other thread that starts a process during this window also enters `Started` and passes it the fixture’s pipe ends. In a small isolated reproduction using the same `Started` implementation, an unrelated child kept the `up` writer open. If that child remains alive after the fixture’s group is killed, the EOF assertion waits and can fail for the unrelated child. If it wins the launch race, its constructor also closes the fixture’s parent-side descriptors.

Fix: confine the special launcher to the one call under test, for example by injecting a launcher into `deadline_run`, instead of replacing `subprocess.Popen` globally. Keep unrelated launches from receiving the fixture descriptors.

CX-2 — **MAJOR** — [ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-1099/scripts/ci-capacity.py:4648), `began` / `dead`: Claim B.

The two readiness bytes establish that both processes wrote once; they do not establish that the grandchild was still alive when the deadline was enforced. I ran a scratch, in-memory probe with the group kill removed and the fixture grandchild exiting immediately after writing its readiness byte. All three assertions passed: the deadline raised `CannotRun`, returned within the timing bound, and reported the grandchild dead. Thus the named case can pass with the group kill absent because the grandchild had already exited.

Fix: add an independent observation that establishes the grandchild remains alive at the point being tested, and make premature grandchild exit fail the case. Preserve the EOF-before-cleanup check.

CX-3 — **MINOR** — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-1099/scripts/gen-goals-page.py:2092), `_at_home`: Claim F.

The case changes `HOME` but does not change the working directory. With the `--fragment-only` fix removed, the literal path `~/f.html` is relative to the caller’s working directory. I ran that mutation from an isolated directory containing a literal `~` subdirectory: the case went red, but wrote `~/f.html` there. If invoked from the real home with such a subdirectory, that write would land in the real home.

Fix: run both calls with the working directory inside the temporary fixture and restore it in `finally`.

CX-4 — **MINOR** — [ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-1099/scripts/ci-capacity.py:4669), the grandchild assertion: Flag `060b3c7155ec`.

The old assertion used `kill(pid, 0)` and treated an unreaped zombie as still present; the new EOF assertion passes once the process has exited and closed its descriptors, including while it remains a zombie. This is a narrower observation of “dead” than “no process behind.” It avoids depending on the timing of orphan reaping, but it does let through a state the old assertion refused. This conclusion is from the code and POSIX process semantics; I did not run it on Linux.

Fix: if disappearance of the process-table entry is required, observe and bound reaping separately. Otherwise, state explicitly that the case proves termination and descriptor closure, not disappearance of an unreaped zombie.

## Held

- **A:** The fixture pipes are created non-inheritable, and the intended child receives only the specified ends. EOF on `life` lets both fixture processes exit after the parent dies, including between fork and select. CX-1 limits the concurrency claim.
- **B:** `dead` is observed before the fixture closes `life`; an absent child or only one readiness byte cannot satisfy `began == [True]`. The waits in this block are bounded. CX-1 and CX-2 limit the stronger claims.
- **C:** The adjacent assertions still check `CannotRun` and elapsed time. In the CX-2 probe both passed, which also shows their limits.
- **D:** The four generators’ relevant options use `page_chrome.home_path`, and the two previous helper copies were removed.
- **E:** The helper preserves relative and absolute path spelling apart from `expanduser`; the served-page refusal compares resolved paths after argument parsing, so an expanded tilde spelling of the served path reaches the refusal.
- **F:** The new cases restore the explicitly saved HOME and globals through `finally` after their calls. CX-3 identifies the working-directory isolation gap.
- **G:** All nine new or re-anchored mutation find-text anchors I checked occur exactly once. Both goals-page option mutations produced the exact named red case in isolated runs; `page_chrome.py --self-test` passed 244/244.
- **H:** EOF defines termination rather than process-table disappearance; CX-4 records the consequence.

## Not checked

- **A–B:** I did not run the full interrupt matrix, Linux, or the two 60-second mutations through the real sweep.
- **C:** I did not run the full capacity self-test.
- **D–E:** I did not run every shipped or staged-tree entry point, every default or `--print-out` combination, or the served-page refusal as a command.
- **F:** I did not run the full goal-tree self-test or exhaustively inject exceptions into cleanup.
- **G:** I did not run every new or re-anchored mutation, verify every pinned count and growth estimate, or independently verify the backlog’s reported mutation timings.
- **H:** No other unresolved design choice was established by this review.

The scratch directory was deleted and the worktree remained unchanged.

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
VERDICT: NOT CONVERGED
