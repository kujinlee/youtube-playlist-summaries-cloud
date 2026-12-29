<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — BLOCKER — [check-explain-waves.py:5375](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/waves-speed/scripts/check-explain-waves.py:5375), `_ps_environ` and `_end_run` — claim A.** On macOS, a changed command whose new text starts with the old command is accepted as unchanged. The added argument is then read as an environment word. I supplied `ps` results changing from `prog` to `prog EXPLAIN_WAVES_SELF_TEST_RUN=abc` and ran cleanup against a process I started whose environment did **not** contain that variable. Cleanup returned success and the process exited on SIGKILL. Both the initial scan and the pre-signal scan accepted the fabricated entry. The documented bounds cover a copied entry inside another *environment value*, not this argument-change race. Fix: establish process identity and environment without inferring their boundary from two independently changing command strings; do not signal when the boundary is uncertain.

**CX-2 — MAJOR — [check-explain-waves.py:5340](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/waves-speed/scripts/check-explain-waves.py:5340), `_marked_linux` and `_end_run` — claim B.** A younger, same-user process with an unreadable environment is treated as a possible leftover regardless of its relationship to the suite. With a synthetic `/proc` containing such an unrelated helper, cleanup waited for its entire configured deadline and returned “whether the processes [101] are of this run could not be read.” The production deadline is 10 seconds, after which a sound run becomes CANNOT RUN. Thus a CI runner’s unrelated non-dumpable helper can impose this delay and refusal on every run. Fix: track the run’s processes with an ownership mechanism that can distinguish unrelated unreadable processes; retain an honest refusal for processes that might actually belong to the run.

**CX-3 — MAJOR — [check-explain-waves.py:5331](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/waves-speed/scripts/check-explain-waves.py:5331), `_self_test_whole` — claim D.** A part reporting one passing case and three NOT RUN cases produced only `1/1 self-test cases passed` and exit 4. The exit prevents a successful control in `check-plan-code.py`, but the final line falsely reads as a full pass, and that reader’s diagnostic says `? cases NOT RUN` because the count was not printed. Fix: report the NOT RUN count and ensure the final denominator includes unrun cases.

**CX-4 — MAJOR — [check-explain-waves.py:7264](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/waves-speed/scripts/check-explain-waves.py:7264), `_self_test_part` — claim D.** A group that raises outside a case is recorded as a synthetic `[FAIL] part a: its suite ended early`, then re-raised. In a targeted whole-run probe, the result was exit 1 even though no actual case had failed; the total mismatch was separately reported as CANNOT RUN. A mutant that crashes a part can therefore be attributed to a synthetic red case instead of being judged as an unusable run. Fix: communicate an infrastructure problem separately from case records, with exit 2 unless an actual case was red.

**CX-5 — MAJOR — [check-explain-waves.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/waves-speed/scripts/mutations/check-explain-waves.json), mutation expectations — claim G.** Eight changed mutations were run as full suites in staged copies, at most two at once. Six produced exactly their expected name. Two did not:

- “on macOS the arguments of a process are read as its environment” produced both its expected parser case and the real cleanup/strangers case on this Mac.
- “the last line of a run with a problem reads as a full pass” produced its expected declared-total case **plus** the duplicate-name and unread-cleanup cases.

The sweep’s whole-name comparison rejects these results. Fix the cases or mutation expectations so each mutation has the required attributable result on the platforms where the sweep runs.

**CX-6 — MINOR — [check-explain-waves.py:178](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/waves-speed/scripts/check-explain-waves.py:178), `free_port` — flagged claim `ecdd60cde4d3`.** The intentional falsy-callable change is a loosening relative to master’s refusal path. With `socket_answers` returning true and a falsy supplied checker returning false, the branch returned port 50123; master’s expression ignored that falsy checker and exhausted its attempts. Fix, if preserving every master refusal is required: reject falsy checkers or retain the old fallback behavior. Otherwise explicitly accept this changed injection contract.

## Held

- **A:** The Linux whole-entry comparison and the ordinary macOS argument/environment separation were inspected. CX-1 refutes the stronger signal-ownership claim.
- **B:** An unreadable process is not itself signalled in the synthetic Linux probe. CX-2 refutes the absence of unrelated-process delays and refusals.
- **C:** `_env`, `_child`, `start_owned`, and the small-world driver propagate the marker; the documented NOT SEEN category covers environments built without it. This was not an exhaustive process-start audit.
- **D:** The normal isolated whole run exited 0 with `441/441`. Duplicate-name, declared-total, cleanup-error, and crash paths were inspected or probed; CX-3 and CX-4 refute the complete claim. `check-plan-code.py` rejects the demonstrated exit 4 as a green control.
- **E:** The staged runs exercised the named cases; the failures in CX-5 show that the attribution claim does not hold. The `ps` race probe also shows an edge the scan stub does not cover.
- **F:** The falsy binder/checker behavior, held-port case, five-run docstring, and part exit-status change match the round-one ruling, subject to CX-6’s explicit master comparison.
- **G:** The manifest contains 396 entries, matching its pin; the growth row’s arithmetic is `42 × 61 + 185 = 2747`. The isolated normal run confirms the docstring’s 441 for this run. CX-5 refutes exact attribution for two of eight mutations.
- **H:** CX-3 and CX-4 were not identified in the round-one ruling.

## Not checked

- Actual Linux `/proc` behavior for zombies, user namespaces, containers, set-uid processes, and a live non-dumpable helper; the Linux refusal reproduction used a synthetic `/proc`.
- Eight concurrent suites on four CPUs, all changed or re-anchored mutations, and a full mutation sweep. No network or workflow was used.
- End-to-end behavior of every named final-line reader under every failure mode; the targeted reader probe covered `check-plan-code.py`’s summary and exit-4 control handling.
- Every process-start path and every possible macOS `ps` truncation or title-change sequence. The temporary staged copies were removed; the repository was not changed.

## Loosening answers
LOOSENING-CHECK 78c8ea4d682f: not a loosening
LOOSENING-CHECK ecdd60cde4d3: finding: a falsy supplied checker can return false and accept a port that master’s fallback checker found occupied
LOOSENING-CHECK df36fbc8ffb9: not a loosening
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
