<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Minor** — [check-features.py:1630](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t2/scripts/check-features.py:1630), entry-point dispatch. Claim B says an unknown argument is refused by name with exit 2 before files are read. Instead, `--self-test` dispatches before `main()` validates arguments. In a copied tree, `--self-test --goaltree` ran the suite, read files, and exited 1 with 140/146 cases passing; it did not identify the unknown argument. This matters because a mistyped option produces misleading suite failures rather than an argument error, though it does not produce a false validation pass in the run tested. Round 1 introduced the argument validation but left this dispatch outside it. Validate arguments before dispatching to either entry point, retain validation for direct `main()` callers, and test the combined invocation.

## Held

- **A:** The strict path forces the reads regardless of the later `goal_tree_kept()` result. In the copied suite, removing each read separately made L11 fail; restoring the pre-fix guard made both L11 subcases fail.
- **B, apart from CX2-1:** L12 passed its unknown-argument cases, including a missing-files case. Searches of the requested locations found no current caller passing an unknown argument or importing the module to call `main()` with its own arguments.
- **C:** The parser splits on newline and recognizes `done:` at column zero. The revised substitution removes those lines, including the final line without a newline. Restoring the old pattern made the new two-text case fail.
- **D:** In one copied tree, the immediate pre-fold and post-fold scripts produced identical exit codes, stdout and stderr for sound and faulting trees, both with and without the goal-tree files.
- **E:** A copied-suite probe made `main()` raise inside `_drive_world` and checked the identities of every replaced global and `sys.argv` afterward. The probe and suite passed, 146/146.
- **F:** Applying each new manifest edit in the copy produced a failure in its named case. The clean suite passed 146/146; the manifest has 96 entries. Fifteen mutations at 5.055 seconds round up to the growth row’s 76 seconds.
- **G:** The required list contains the 21 targets outside the six in `W3_NOT_YET_REQUIRED`; the changed comment describes that partition and the ratchet.
- **H:** Inspection found the intended plain-run exception for neither goal-tree file. The repository CI adds a strict `--goal-tree` step, so that exception does not let a missing goal tree pass that step.

## Not checked

- **A and H:** The targeted runs and code inspection do not exhaust every possible concurrent filesystem schedule or every possible tree fault.
- **F:** I applied the two mutation edits directly in the copy and ran their suites; I did not run the full mutation sweep or the mutation runner’s attribution machinery.

## Loosening answers
LOOSENING-CHECK d24c6b4aa1cc: not a loosening
LOOSENING-CHECK 20f1035d4c27: not a loosening
LOOSENING-CHECK 35bace0646a3: not a loosening
LOOSENING-CHECK 863a72fa4326: not a loosening
LOOSENING-CHECK 96de42ed1f4b: not a loosening
LOOSENING-CHECK f147366b062d: finding: a plain run can pass when neither goal-tree file exists, which master refused
LOOSENING-CHECK d1afff47f247: finding: a plain run can pass when neither goal-tree file exists, which master refused
LOOSENING-CHECK 644986bc2d5a: finding: a plain run can report success when neither goal-tree file exists, which master refused
LOOSENING-CHECK 8e19d84aedca: not a loosening
LOOSENING-CHECK ffb035de8d42: not a loosening
LOOSENING-CHECK b6c18952eba4: not a loosening
LOOSENING-CHECK 67adc62d1d92: not a loosening
LOOSENING-CHECK 4466cfa6e448: not a loosening
LOOSENING-CHECK ab0473a089cf: not a loosening
LOOSENING-CHECK c0c8a2255748: not a loosening
LOOSENING-CHECK d3115f672106: not a loosening
VERDICT: CONVERGED
