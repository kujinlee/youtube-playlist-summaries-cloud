<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — MAJOR — `scripts/goal-tree.py:2741`, claim A.** The fallback silently passes over cyclic symbolic refs and symbolic refs pointing to an absent but valid ref name. The docstring only states the limitation for a symbolic ref pointing to a *name Git refuses*.

In a scratch repository with the fake old Git and fake `gh`, I wrote each ref and ran the fallback:

```text
dangling for-each-ref: 0 '' refs_problem: None
loop for-each-ref: 0 '' refs_problem: None
```

The calls were `git for-each-ref` and `refs_problem(m._SS._run, p, lambda: 5)`; the ref contents were respectively `ref: refs/heads/absent` and `ref: refs/heads/loop`. The smallest fix consistent with claim A is to document these additional blind spots in the docstring, or detect and report them.

**CX1-2 — MAJOR — `scripts/goal-tree.py:2752`, claim B.** When `git refs verify` fails on a modern Git and the subsequent version command times out, the answer retains the refusal but its words change. The scratch trial called `refs_problem` with a runner returning `(255, "error: broken ref")` for verification and `(124, "timed out")` for the version probe:

```text
refs_problem modern verify fails, version times out: 'a ref git cannot parse is NOT READ (git refs verify exited 255: error: broken ref); the version of git could not be read either: git version exited 124'
before: 'a ref git cannot parse is NOT READ (git refs verify exited 255: error: broken ref)'
```

The smallest fix is to reconcile the stated contract with the intended unreadable-version diagnostic: either preserve the original message or narrow the claim that the words are unchanged.

## Held

- **A:** The local missing-object trial was reported, rather than passed over: `git for-each-ref` exited 128 with `fatal: missing object … for refs/heads/missing`, and `refs_problem` returned a NOT READ message.
- **C:** The existing cases for an unreadable version and a failed version command passed in the scratch trial. They do not establish all requested real-world version formats.
- **D:** The scratch trials exercised `/bin/sh -c` through the same runner with the fake Git on `PATH`.
- **E:** All seven `_cases_1144` cases passed in the scratch trial. Each of the nine new mutations made its whole named case fail when run individually through that case block. `python3 scripts/check-plan-code.py --anchors .` reported: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 127 manifests, 11836 entries read under .`
- **F:** The growth row charges nine added mutations at 14 seconds each, for 126 seconds; the anchor check confirmed the manifest counts match their pins.
- **G:** The named flagged files have no changes in `git diff e1109e38f..HEAD`.

## Not checked

- **A:** Unreadable ref files, packed-ref variants, linked worktrees, and reftable repositories were not exhaustively exercised.
- **B:** Every possible `git refs verify` result was not exercised; CX1-2 is a counterexample to identical wording.
- **C:** Actual Apple, Windows, release-candidate, localized, and prefixed version output was not tested.
- **D:** The complete pass budget was not measured under timeout and loaded-machine conditions.
- **E:** Linux, root, another locale, Git 2.56, the full self-test suite, and the re-bound mutation’s named case were not verified.
- **F:** The setup page was not followed end to end by a stranger; the full docstring case count was not independently counted.
- **G:** The answers below concern the subject diff from `e1109e38f`, not a fresh review of the earlier branch’s changes against master.

## Loosening answers
LOOSENING-CHECK 7e2a18af52ac: not a loosening
LOOSENING-CHECK c103a75293a5: not a loosening
LOOSENING-CHECK 4783d88fb981: not a loosening
LOOSENING-CHECK e06ddb29387d: not a loosening
LOOSENING-CHECK 2d23b98a388e: not a loosening
LOOSENING-CHECK 63894ade3bc9: not a loosening
LOOSENING-CHECK 6e6e6be7d0b2: not a loosening
LOOSENING-CHECK 217a44539ad8: not a loosening
LOOSENING-CHECK ffcd4421c7b7: not a loosening
LOOSENING-CHECK 1b3a1c3b0f62: not a loosening
LOOSENING-CHECK 5c8228e8ab34: not a loosening
LOOSENING-CHECK 14643cf163d1: not a loosening
LOOSENING-CHECK 4af73b922b10: not a loosening
LOOSENING-CHECK 18528eee3a6c: not a loosening
LOOSENING-CHECK f0483b0cc088: not a loosening
LOOSENING-CHECK 4cd40a6d1e7f: not a loosening
LOOSENING-CHECK 54285fe31f17: not a loosening
LOOSENING-CHECK 7fc114051fdb: not a loosening
LOOSENING-CHECK 32f7d32bd41f: not a loosening
LOOSENING-CHECK 2282d0a59056: not a loosening
LOOSENING-CHECK a9e48f41e646: not a loosening
LOOSENING-CHECK c3ce8150506a: not a loosening
LOOSENING-CHECK f7ce2083a59f: not a loosening
LOOSENING-CHECK 2b2328349bd1: not a loosening
LOOSENING-CHECK b5b7eec2b60d: not a loosening
LOOSENING-CHECK 3e5a30bba213: not a loosening
LOOSENING-CHECK f87c6e435367: not a loosening
LOOSENING-CHECK e559b3f3448c: not a loosening
LOOSENING-CHECK 998d005f01fb: not a loosening
LOOSENING-CHECK 2e09a20ae366: not a loosening
LOOSENING-CHECK 580e3de4af87: not a loosening
LOOSENING-CHECK 14d44e4c6dfc: not a loosening
LOOSENING-CHECK 85755010fdd8: not a loosening
LOOSENING-CHECK 7fecaf926958: not a loosening
LOOSENING-CHECK 339cff510ed9: not a loosening
LOOSENING-CHECK c9601067c4d3: not a loosening
LOOSENING-CHECK 1c2aa8119a20: not a loosening
LOOSENING-CHECK 1cedf31d87b5: not a loosening
LOOSENING-CHECK 64c448f538ee: not a loosening
LOOSENING-CHECK 4e9c024e07d4: not a loosening
VERDICT: NOT CONVERGED
