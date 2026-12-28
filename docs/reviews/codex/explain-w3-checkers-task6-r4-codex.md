<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX4-1 — Major** — [scripts/check-explain-waves.py:9957](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t6/scripts/check-explain-waves.py:9957), `_w3_accept_cases.unshared`: Claim C does not hold. If `free_port` keeps returning a port already in `handed`, `unshared` retries indefinitely while holding `handing`; other pool callers wait on that lock, and the suite cannot finish. In a probe extracted from a copy of the file, one thread kept receiving the same previously handed-out port while a second waited; both remained blocked after approximately 897,000 source calls. The probe then stopped the source and joined both threads. Bound the duplicate retries and raise `NotRun` when no new port is found.

## Held

- **A:** In the copied-file probe, six concurrent callers received six distinct ports despite repeated source answers. The lock and `handed` set also prevent duplicate returns by inspection.
- **B:** Tracing `accept_wave3`, `accept_world`, `world_served`, and `served` shows that server-starting pool runs get their port through `unshared`, `own`, or `finder`. The explicit `port=free` run is refused for its nonempty world before starting a server.
- **C, exception path:** An injected `NotRun` propagated out of `unshared`, and a subsequent call acquired the lock and returned. The repeated-port liveness claim fails as described in CX4-1.
- **D, passing cases:** The self-test passed **408/408**, including the first-port-taken and four-port cases.
- **E, anchors and counts:** `check-plan-code.py --anchors .` passed; the manifest has 347 entries, matching its pin, and the declared self-test count is 408.

## Not checked

- **A:** The probe exercised repeated answers and concurrent callers, but cannot exhaust every possible source behavior.
- **D:** I did not individually mutate every acceptance case to establish that each still goes red.
- **E:** I did not run the mutation sweep. `check-plan-code.py --self-test` was not run because this worktree lacks `node_modules`, as stated in the request.

The two merge-gate findings below describe the earlier, intentional no-goal-tree behavior relative to master; those changes precede `d162ae0bd` and are outside the Task 6 review scope.

## Loosening answers
LOOSENING-CHECK 3d338578ae83: not a loosening
LOOSENING-CHECK 79fec6ba784c: not a loosening
LOOSENING-CHECK 90c3fda8e456: not a loosening
LOOSENING-CHECK efc269781c29: not a loosening
LOOSENING-CHECK 8eae342e57cd: not a loosening
LOOSENING-CHECK 79e095a997f9: not a loosening
LOOSENING-CHECK 15a158b15b6d: not a loosening
LOOSENING-CHECK af2a3e72d5a5: not a loosening
LOOSENING-CHECK a1abffa19779: not a loosening
LOOSENING-CHECK bf39f0dbc64c: not a loosening
LOOSENING-CHECK 74d196275a97: not a loosening
LOOSENING-CHECK 8ca35b887619: not a loosening
LOOSENING-CHECK e35eeddf9867: not a loosening
LOOSENING-CHECK fdce4453735d: not a loosening
LOOSENING-CHECK 96de42ed1f4b: not a loosening
LOOSENING-CHECK 771d4701bbb0: not a loosening
LOOSENING-CHECK 2387b45deafa: not a loosening
LOOSENING-CHECK 311a07058152: not a loosening
LOOSENING-CHECK 2e508cc18aa5: not a loosening
LOOSENING-CHECK 80d4df3a2f8d: not a loosening
LOOSENING-CHECK 409843f60bbc: not a loosening
LOOSENING-CHECK e4e14d8702b2: not a loosening
LOOSENING-CHECK 0b0101390dd4: not a loosening
LOOSENING-CHECK 6ee6a327c709: not a loosening
LOOSENING-CHECK 8b86d2d9da40: not a loosening
LOOSENING-CHECK 1dc6e0473b2f: not a loosening
LOOSENING-CHECK f147366b062d: finding: a sound feature tree with both goal-tree files absent and no done lines can pass without reading the threads file, which master refused
LOOSENING-CHECK d1afff47f247: finding: a sound feature tree with both goal-tree files absent and no done lines can pass without reading the answers file, which master refused
LOOSENING-CHECK 644986bc2d5a: not a loosening
LOOSENING-CHECK 8e19d84aedca: not a loosening
LOOSENING-CHECK ffb035de8d42: not a loosening
LOOSENING-CHECK b6c18952eba4: not a loosening
LOOSENING-CHECK 67adc62d1d92: not a loosening
LOOSENING-CHECK 4466cfa6e448: not a loosening
LOOSENING-CHECK ab0473a089cf: not a loosening
LOOSENING-CHECK 3e224a28fe50: not a loosening
LOOSENING-CHECK f471f18f700b: not a loosening
LOOSENING-CHECK ed212f61b52c: not a loosening
LOOSENING-CHECK 02587e893496: not a loosening
LOOSENING-CHECK af8d72b26d89: not a loosening
LOOSENING-CHECK 7c0a8f68a6b5: not a loosening
LOOSENING-CHECK 37d43ece1936: not a loosening
LOOSENING-CHECK bf9bb10420c4: not a loosening
LOOSENING-CHECK 1ab651746bfc: not a loosening
LOOSENING-CHECK c0c8a2255748: not a loosening
LOOSENING-CHECK d3115f672106: not a loosening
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
LOOSENING-CHECK b0c183b9a3bb: not a loosening
LOOSENING-CHECK 1dc528c6fdaf: not a loosening
VERDICT: NOT CONVERGED
