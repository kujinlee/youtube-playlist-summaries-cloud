Reviewed head: 18af075ea9218ea7042304d7b104d349a8c251a0

# Round 4 — `fix-869-selftest-counts` — Claude half

Scope: the round 3 fold (18af075e), which rewrote the NODE_BINARY_ONLY bound in `scripts/check-selftest-counts.py`
after R3-CX-L1. Round 4 is past the cap, so a finding is FILED unless it is a BLOCKER. None of these is.

## Q2 — did 18af075e change anything but comments?

`git diff 9e2bb9b9 18af075e --stat`: 4 files. Three are new review records (the Codex r3 review, its verdict JSON and
the coordinator's decision). The fourth is `scripts/check-selftest-counts.py`, `8 ++--`. Running
`git diff 9e2bb9b9 18af075e -- scripts/ | grep -E '^[+-][^+-]' | grep -vE '^[+-]\s*#'` printed nothing, so every
changed line in the script is a comment. No code, case or mutation changed.

## Q3 — self-test

`python3 scripts/check-selftest-counts.py --self-test` → `76/76 self-test cases passed`, rc=0.

## Q1 — is the new wording true? Attempted refutation

The new sentence (`scripts/check-selftest-counts.py:640-642`): "A wrong entry whose suite reaches node on EVERY run
is loud: without `node_modules` it runs and reads RED".

### R4-CL-L1 (LOW, file): "reaches node on EVERY run" does not imply RED — refuted by a suite that reaches node every time

`scripts/check-selftest-counts.py:640-642`. Reaching node is not the same as needing node to SUCCEED. Some cases
assert a failure, such as "malformed input is rejected, rc != 0". When the package is missing, node also exits
non-zero, so such a case passes for an unrelated reason. I built a scratch suite in
`$SCRATCH/r4-869/outer/clone/`, with no `node_modules` in it or above it. It runs
`node -e "const {JSDOM}=require('jsdom'); ..."` unconditionally, and its one case asserts `returncode != 0`:

```text
ls: ../node_modules: No such file or directory
ls: node_modules: No such file or directory
jsdom unresolved
1/1 self-test cases passed
rc=0
```

It reaches node and requires jsdom on every run, and it still reads GREEN with rc 0 and its declared count. That is
the same family as Codex's env-var suite: the dependency is only load-bearing on a path whose failure the suite
notices. So the "every run ⇒ loud" half of the dichotomy is still too strong. Suggested wording: "a wrong entry is
loud only if some case of its self-test needs a node call that imports a package to SUCCEED. A suite that reaches
node only on some path, or whose cases tolerate a failing node (a negative case asserting rc != 0), can read
GREEN". The filed re-check shares this limit too. This is the accepted limitation (PARTITION, not
CLASSIFICATION), restated less categorically, so it is a comment fix, not a defect in the gate.

### R4-CL-I1 (INFO): "without `node_modules`" means "where node cannot resolve the package", and Node resolves upward

`scripts/check-selftest-counts.py:641` (and the "clean clone with no `node_modules`" measurement at `:638-639`).
Node's `require` walks parent directories. With a `node_modules` one level ABOVE a checkout that has none:

```text
resolves via ancestor: /Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/node_modules/jsdom/lib/api.js
ls: .../r4-869/outer/clone/node_modules: No such file or directory
```

So in a checkout nested under one that has packages, a misfiled suite reads green. The suites that import directly
read green for a TRUE reason: the package really is reachable. This is not a false pass. The probe reads only
`<root>/node_modules/<pkg>/package.json`, so the probe and node can disagree in such a layout, and the words "without
`node_modules`" are looser than the condition that matters. Both are informational; nothing to change at round 4.
Worktrees here currently symlink `node_modules` (`ls -ld node_modules` → a symlink to the main checkout), so the
original #869 path is not exercised from them either way.

### Other sentences in the bound block

I re-read `:629-655`. The PARTITION sentences (`:636-638`), the "presence, not integrity" probe bound (`:644-646`) and
the live-tree drift note (`:647-650`) are not contradicted by the new wording or by either probe above. The
"filed re-check shares that limit" clause at `:643` is consistent with R4-CL-L1, which widens the limit it shares.

## Summary

Comment-only fold, 76/76. One LOW wording overclaim remains (R4-CL-L1), now about the "every run" half. One INFO
note. Under the round cap both are FILED, not folded. Neither is a BLOCKER, and the gate's behaviour is unchanged
and correct within its stated PARTITION bound.

VERDICT: CONVERGED
