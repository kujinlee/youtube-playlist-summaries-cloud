<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — BLOCKER** — [scripts/check-plan-code.py:11053](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/record-paths-1087/scripts/check-plan-code.py:11053), `_self_test_body`; [DATA_PATHS](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/record-paths-1087/scripts/check-plan-code.py:796). Claims A and B say the checker’s self-test outcome does not depend on review files and it can be omitted from their readers. A PR can add a Git symlink under `docs/reviews/` pointing to another review directory. `sampled_root` follows that directory symlink, while the test’s `os.walk` count does not. In a temporary reproduction with two files in the target directory, staging succeeded but the test’s expected count was 2 and its actual count was 4. For `docs/reviews/link`, the real selector chose 8 manifests and omitted `check-plan-code.py`, reporting the declaration as current. Replacing file text with one word did not test this file-shape change. Fix the test so its two traversals agree about directory symlinks, or include the checker among review readers and report the dependency.

The reproduction establishes the direct self-test dependency. The mutation sweep’s initial whole-tree staging dereferences symlinks, so I did not establish that this particular symlink remains a failing shape inside a staged mutation run.

**CX-2 — MINOR** — [scripts/check-explain-waves.py:2733](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/record-paths-1087/scripts/check-explain-waves.py:2733), `accept_world`. For flagged line `315b11ea24c0`, master passed the first injected `find_port` result directly to `world_refusal`; if it was 7391, the acceptance refused. The branch passes the finder through `free_port`, which skips 7391 and can continue with its next candidate. This is a loosening of the injected-finder path, although it still does not use the live port. If refusal on the first bad candidate is required, preserve the old behavior for an injected finder; otherwise document the changed contract. This change is outside the requested `645a54922..1c1e5d043` diff but is relevant to the requested merge-gate answer.

## Held

- **C:** The current tree prefixes include the trailing slash, so the inspected look-alike paths do not match. Exact file keys take precedence. CI uses `--no-renames`, preserving both sides of a rename.
- **D:** The inspected stale path retains live declared readers, adds new holders, applies ordinary rules, and emits a stale notice.
- **E:** The selection loop unions data readers with selections from other changed paths; full-selection returns also preserve the data notes.
- **F:** An AST comparison against `645a54922` found identical reader and holder sets for both existing keys: backlog 5/66 and explainers 5/124.
- **G:** `_quotes_dir` is cached by both source text and directory argument.
- **H:** The changed ordinary-rule calls explicitly use the same empty declaration map on both sides of their comparisons.

## Not checked

- **A:** I did not independently audit every target and child process on both platforms. CX-1 refutes completeness for the checker’s direct self-test.
- **B:** CX-1 refutes the stated independence; I did not test every record-file shape.
- **C:** I did not exhaustively test arbitrary overlapping future declarations or every multiple-key diff.
- **D–E:** I inspected the control flow but did not exhaustively run every sampled mixed-diff combination.
- **H:** I did not independently make every ordinary-rule case red by removing its named behavior.
- **I:** I did not run the five new and three re-anchored mutations, independently validate all case sensitivity, or verify the growth estimate.
- **J:** I did not reproduce the `--plan-shards` figures or audit every statement in the documentation rows. The checker-independence statement is refuted by CX-1.

## Loosening answers
LOOSENING-CHECK 08b189886428: not a loosening
LOOSENING-CHECK 185a044528c4: not a loosening
LOOSENING-CHECK 315b11ea24c0: finding: an injected finder can return 7391 first and a safe port second, allowing the run to continue where master refused
LOOSENING-CHECK f58123870c5f: not a loosening
LOOSENING-CHECK b0f5d92ebeeb: not a loosening
LOOSENING-CHECK 304fa38901ee: not a loosening
LOOSENING-CHECK 41554507c53e: not a loosening
LOOSENING-CHECK 0572680478a8: not a loosening
LOOSENING-CHECK 72a5a8bd08dc: not a loosening
LOOSENING-CHECK fda55157a069: not a loosening
LOOSENING-CHECK c37a9dc5ef4c: not a loosening
LOOSENING-CHECK 82ae5fee872c: not a loosening
LOOSENING-CHECK 140760ad7615: not a loosening
LOOSENING-CHECK 8c68f68a4799: not a loosening
LOOSENING-CHECK aed525a24598: not a loosening
LOOSENING-CHECK 47c5db3dad88: not a loosening
LOOSENING-CHECK d0e13cfce59c: not a loosening
LOOSENING-CHECK 6c1c3e063ae4: not a loosening
LOOSENING-CHECK 0080558c7e75: not a loosening
LOOSENING-CHECK 538ba4b696f9: not a loosening
LOOSENING-CHECK 93010aaad4bd: not a loosening
LOOSENING-CHECK 95690c6aa3c2: not a loosening
LOOSENING-CHECK 48705d6135d4: not a loosening
LOOSENING-CHECK d4d689fb8163: not a loosening
LOOSENING-CHECK 1ef15d876fa7: not a loosening
LOOSENING-CHECK 53ba64738ea5: not a loosening
LOOSENING-CHECK f0c89946aa74: not a loosening
LOOSENING-CHECK f4c06d219336: not a loosening
LOOSENING-CHECK 8bbb8461385c: not a loosening
LOOSENING-CHECK 0bfe361f1a83: not a loosening
LOOSENING-CHECK 8d4ef76948fe: not a loosening
VERDICT: NOT CONVERGED
