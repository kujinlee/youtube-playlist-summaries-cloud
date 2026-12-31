<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Held

**A.** In a scratch copy, the unmodified self-test passed **240/240** cases. With the named mutation applied, it reached the final count, exited 1, and the named case failed with `raised SystemExit` among its results. The mutated run passed 238/240; one other case also failed.

**B.** None of the 203 mutation entries contains a `SystemExit` or early-suite expectation, and none expects the value `raised SystemExit`. The relevant `safe` calls are:

- `with_slow_words` at [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:2012) deliberately raises `SystemExit` in its failing-record fixture. The unmutated product captures it within the worker; under the named mutation, `safe` catches it and the named case fails.
- The `hook2`, `main --handoff-age`, and `main --snapshot` calls at lines 3224, 3229, 3608, and 3701 reach `argparse`, which can raise `SystemExit` on invalid arguments. These calls use valid fixed arguments; if an exit nevertheless reaches `safe`, their expected results do not match `raised SystemExit`.
- The other `safe` calls do not deliberately raise `SystemExit` in their fixtures. Their expected values do not accept `raised SystemExit`; an unexpected exit therefore fails the comparison or subsequent use.

**C.** The anchor check passed in the scratch copy: 126 manifests and 11,456 entries. The specified scripts diff changes only the exception handler inside `_self_test_body`; no product line changed.

**D. Not a loosening**, at `safe` in `_self_test_body`. The newly caught exit becomes a value that the affected case rejects, allowing the suite to report the failure by name.

## Not checked

**A–D.** No full mutation sweep was run. The hand-applied named mutation, manifest expectations, call paths, and anchor check were inspected as described above. The scratch folder was deleted.

The answers below compare the flagged paths with master, including changes covered by the settled earlier rounds.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK ec7a3ce54b17: finding: a slow ledger pass can leave time to read a covering heartbeat and allow a stop that master blocked after the shared deadline expired
LOOSENING-CHECK 95854d3e9c5e: not a loosening
LOOSENING-CHECK 038f1d0549a3: not a loosening
LOOSENING-CHECK efd402e621ef: finding: queued human messages are accepted as owner prompts where master omitted them
LOOSENING-CHECK 3f8bc8969376: finding: a human turn containing an empty command-name wrapper can now be shown as a prompt where master reported NOT EXTRACTED
LOOSENING-CHECK 12c47a19a0d1: not a loosening
LOOSENING-CHECK 9e0e8b2207ac: not a loosening
VERDICT: CONVERGED
