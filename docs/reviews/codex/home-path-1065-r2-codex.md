<!-- codex-review: model=gpt-6.1-terra effort=high -->

Reviewed head: 2962893ac6e4f126af39467b5a92685694797a01

## Findings

**Major — an entry with no edits receives an anchor all-clear** ([scripts/check-plan-code.py:2050](scripts/check-plan-code.py:2050), [scripts/check-plan-code.py:2804](scripts/check-plan-code.py:2804)). With target `scripts/am.py` containing `value = 1` and a manifest containing `{"name":"test","file":"scripts/am.py","edits":[],"expect":"x"}`, `load_manifests` accepts the entry and `--anchors` exits 0 saying every mutation anchor resolves exactly once. It checked no edit for that entry. This behavior also occurred at `83b28716e`; it is inherited, but refutes the requested no-silent-pass condition.

## Checks

- **Round 1 CX-1:** A numeric replacement now exits 1 with `REPLACEMENT is not text` and `NOT CHECKED`, without a traceback. The self-test also passed its surrogate, NUL, and simulated UnicodeError/SystemError cases.
- **Round 1 CL-1:** Invoking the hook with a home path as the only problem exited 1 and ended with the new “`--anchors did not pass`” line. The same line was true for an unbound anchor and for an empty manifest directory producing `CANNOT RUN`.
- **Round 1 CL-2:** The usage line, `--help`, and process checklist describe the home-path scan. The closed historical backlog entry at `docs/backlog.md:739` still describes the original anchors-only behavior.
- **Round 1 CL-4:** A home path in a later manifest’s target or its last replacement was refused by the corresponding cases. Restricting the scan to the first entry made both named cases fail.
- One- and three-member edits, null or numeric `edits`, and a list-valued find text crashed in `load_manifests`; each also crashed at `83b28716e`. Numeric and list-valued `file` fields and an extra target were refused. A missing name passed when its anchor was otherwise valid, also as before.
- For the tested numeric replacement and numeric find text, `--mutate` refused with **NOT MEASURED**; the pre-feature version raised a traceback. The small valid-manifest probe also refused because its count pins did not match, with the same final status on both versions. **NOT RUN:** exhaustive valid-input and message-equivalence testing, or a mutation run with matching pins for the empty-edit entry.
- The unmodified self-test passed **753/753**. All five new mutations, applied individually, made their named cases fail. The tokenizer stand-in is restored in `finally`. **NOT RUN:** an exhaustive proof over every tokenizable text or every possible source of `UnicodeError` and `SystemError`.
- The checks used an isolated clone with its own Git data and linked `node_modules`. Some initial setup and read-only inspection commands inherited the existing `HOME`; therefore the requested HOME isolation was not maintained for every command.

## Loosening answers
LOOSENING-CHECK 280d9ada3a74: not a loosening
LOOSENING-CHECK 29f66d43475f: not a loosening
LOOSENING-CHECK 158ea0b1bf46: not a loosening
LOOSENING-CHECK 8fcc6be9bcbc: not a loosening
VERDICT: NOT CONVERGED
