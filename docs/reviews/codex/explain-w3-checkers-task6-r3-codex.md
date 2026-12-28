<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX3-1 — Major** — [scripts/check-explain-waves.py:9893](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t6/scripts/check-explain-waves.py:9893), `_w3_accept_cases`; claim C.

Two concurrent acceptance runs can select the same port and make a case fail intermittently. `free_port` closes its bound socket before returning; `accept_world` checks the port but does not reserve it, and `served` starts the server later. The `ports` list records some selections but does not prevent duplicates. A second run can therefore pass the free-port check before either server binds, then encounter the other run’s server or a bind failure.

The race existed at `d162ae0bd`, but Task 6 adds five concurrent runs that reach server use: four failing-command runs and `one world`. That increases the number of such runs from 10 to 15, and the number of possible colliding pairs from 45 to 105, an increase of 60 pairs, or 133%. This is a comparison of collision opportunities; it is not a measured failure probability, which also depends on port selection and timing.

Fix: allocate distinct ports for the entire pool before launching its runs, holding sockets while choosing them, and pass one port to each run. Preserve protection against unrelated processes taking a released port, for example by retrying a failed bind or retaining ownership through server startup.

## Held

- **A:** The revised sentence matches `suite_seen` and `w3_suite_world_rule`: they compare the before-and-after file names, excluding the documented cache and audit-log paths, rather than file contents. The other docstring statements held on the traced paths.
- **B:** `git show HEAD -- scripts` changes only the docstring. The explain-waves self-test passed **408/408**. `check-plan-code.py --anchors .` passed for **11,126 entries in 126 manifests**. The added mutation entries and their expected cases were inspected.
- **D:** The four new acceptance steps pass the acceptance world, tree and runner to the existing observations and rules, and the loop stops at the first non-MET result. I found no other change in the Task 6 diff that accepts a world with one of those steps unmet.

## Not checked

- **A:** No separate end-to-end run against a real new project was performed.
- **B:** The mutation sweep was prohibited and was not run. Anchor resolution does not establish that every mutation is killed. `check-plan-code.py --self-test` was not run because this worktree lacks `node_modules`.
- **C:** The race was established by tracing allocation and startup; I did not force or measure a collision.
- **D:** This was a review of the diff and relevant called rules, not an exhaustive enumeration of all possible worlds.

The loosening answers below compare the flagged paths with master, including settled changes preceding `d162ae0bd`; those earlier changes are outside the finding scope of this review.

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
LOOSENING-CHECK 1dc6e0473b2f: not a loosening
LOOSENING-CHECK f147366b062d: finding: a sound project with neither goal-tree file and no done node can pass without reading the threads file
LOOSENING-CHECK d1afff47f247: finding: a sound project with neither goal-tree file can pass without reading the answers file
LOOSENING-CHECK 644986bc2d5a: not a loosening
LOOSENING-CHECK 8e19d84aedca: not a loosening
LOOSENING-CHECK ffb035de8d42: not a loosening
LOOSENING-CHECK b6c18952eba4: not a loosening
LOOSENING-CHECK 67adc62d1d92: not a loosening
LOOSENING-CHECK 4466cfa6e448: not a loosening
LOOSENING-CHECK ab0473a089cf: not a loosening
LOOSENING-CHECK 3e224a28fe50: finding: the real-table probe can run with no row 381 in the backlog
LOOSENING-CHECK f471f18f700b: finding: the real-table probe can run with no row 381 in the backlog
LOOSENING-CHECK ed212f61b52c: finding: the real-table probe can run with no row 381 in the backlog
LOOSENING-CHECK 02587e893496: finding: the real-table probe can run with no row 381 in the backlog
LOOSENING-CHECK af8d72b26d89: finding: the real-table probe can run with no row 381 in the backlog
LOOSENING-CHECK 7c0a8f68a6b5: finding: the real-table probe can run with no row 381 in the backlog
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
