<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — BLOCKER — [scripts/check-plan-code.py:808](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-code-1097/scripts/check-plan-code.py:808), `DATA_PATHS` — claims A, B and I**

The new declarations omit `check-plan-code.py` itself, although its self-test lists the marketplace directory and opens its files. I traced the real staging path used by the self-test: it issued `os.scandir` on `docs/marketplace` and opened, among others, `wave-3-acceptance.md` and `spend-log-wave-3-check.txt`.

This dependency can affect the test result. In an isolated miniature tree, replacing `wave-3-acceptance.md` with a dangling symlink made the same `sampled_root` and `stage_tree` path raise `shutil.Error`. Yet the real selector for a change to that file selects only `check-canonical-source.py`, so the `check-plan-code.py` mutations are not swept. The row’s closing claim that each record has one reader is also false under the requested definition of reader.

**Fix:** Include `check-plan-code.py` for the affected declarations, and audit the other self-tests and mutated scripts for directory listings, existence checks and Git reads before settling the reader lists. Update the closing text to match the measured result.

**CX-2 — MINOR — [scripts/check-plan-code.py:1822](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-code-1097/scripts/check-plan-code.py:1822), `failing_cases` — claims E, H and I**

The matcher does not cover every real failure format, and it can label ordinary text as a failure. `backlog_vocab.py` exits 1 on a count mismatch with a `[DRIFT] ...` line; a direct call to `failing_cases` omitted that line. The same call included the ordinary line `FAIL if a condition holds` as a failure. The 300-character cut can also truncate a long case name. Thus the new case named “every form the real suites print a failure in” and row 1090’s promise to name every failing case overstate what is established.

**Fix:** Inventory the actual self-test failure formats, cover the missing formats and false positives with examples from real suites, and either preserve complete case names or qualify the documented limit.

**CX-3 — MINOR — [scripts/check-plan-code.py:2867](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-code-1097/scripts/check-plan-code.py:2867), `anchor_problems` and `home_escape_problems` — claim D**

The removed checks were not unreachable from the functions themselves. Calling each directly with `{"name": "x", "file": "x", "edits": [["hello", 42]]}` and a reader returning `"hello"` produced a problem line on master; on this branch both raise `TypeError`. The production callers I found load manifests first, and the existing direct self-test callers pass valid edits, so I did not establish a production failure from this regression.

**Fix:** Restore defensive validation in these callable functions, or make their validated-input contract explicit and test every direct caller against it.

**CX-4 — MINOR — [docs/backlog.md:1069](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-code-1097/docs/backlog.md:1069), row 1098 closing text — claim I**

The closing text says every malformed entry is refused by manifest and entry **name**. When the name is missing, invalid or cannot be encoded, `load_manifests` deliberately identifies the entry by its position. That is a sensible choice, but the closing text does not describe it.

**Fix:** Say the refusal names the manifest and identifies the entry by name or position.

## Held

- **B:** Using the real selector and current source set, `wave-3-acceptance.md` selects one manifest on the branch and 77 on master. The 25 files of commit `3c9ac043d` select 18 and 77 respectively. A new unknown marketplace file selected 77; `components.json` selected the full sweep. The omitted staging reader is CX-1.
- **C:** All real manifests loaded: 11,001 entries and no problems. Isolated probes with an additional `expect` field refused null, numeric and empty edits, a non-pair, a non-text member and an unencodable replacement by manifest and entry name, without a traceback.
- **F:** The added extracted lines are prefixed with `>`, so they do not themselves start with `[FAIL]` or a shard verdict. The existing tail remains separately printed.
- **G:** The selection implementation outside the new marketplace keys is unchanged in the diff. The production validation changes refuse additional malformed entries.
- **H:** The manifest contains 552 entries, matching the pin. The growth row’s arithmetic is correct: 35 additions less two retirements at 35 seconds each is 1,155 seconds. Both retired mutations targeted checks removed in this diff.
- **I:** Apart from the closing cells, the three backlog rows’ prior text is unchanged in the diff.

## Not checked

- **A:** I did not dynamically trace every suite, its subprocesses and every mutated script, including Git accesses. CX-1 is a measured omitted reader, not an exhaustive reader inventory.
- **B:** I did not independently establish every reader of every settings, inventory and shipped file.
- **C:** I did not exercise every requested malformed shape through every manifest-loading CLI mode. The probes above and the new cases cover only a subset.
- **D:** I did not find a production caller that supplies malformed edits without loading manifests; CX-3 is a direct-call regression.
- **E:** I did not enumerate every suite format on both streams. CX-2 gives a real missed format and a false-positive probe.
- **F:** I inspected the relevant parser boundaries but did not run an end-to-end shard, saved-record, CI join and cost-parser collision test.
- **G:** I did not exhaustively compare every outside path or every exit code.
- **H:** I did not run each new case with its stated behavior removed, or individually verify every new mutation. The 69 unrun mutations identified in the request are not a finding.
- **I:** The closing claims have the limitations identified in CX-1, CX-2 and CX-4.

## Loosening answers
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
VERDICT: NOT CONVERGED
