<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX2-1 — MAJOR — [scripts/batch-ci.py:185](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-code-1097/scripts/batch-ci.py:185), `QUOTED_LINE` and `failures` — claim E**

The filter can discard part of a real mutation report. Manifest names may contain newlines, and the harness prints a survivor’s name directly in `mutation SURVIVED — {name}: ...`. In a direct run of the real `failures` and `attribute` functions, I supplied two survivor reports: one named `first\n  > second` for `scripts/a.py`, and one named `other` for `scripts/b.py`. The filter removed the second line of the first report. `failures` returned only `other`, and `attribute` returned `('eject', [2])`, omitting the owner of the first survivor.

**The round 1 fold caused this:** before the filter, the complete multiline name remains in the log and matches. This is a wrong attribution, not just a missing diagnostic.

**Fix:** Make quoted control output unambiguously distinguishable from harness report content, including multiline names, and parse it without removing real report lines. Add a case with two failures that checks the resulting attribution.

## Held

- **A:** The loader catches the three specified parse failures by manifest name. Its `file` comparison rejects odd types and paths that differ from the manifest-derived target. This is a limited code review, not proof for every JSON value or loading mode.
- **B:** The changed `--anchors` path returns rc 1 for undecodable manifest bytes and retains rc 2 for an `OSError`. The CI step and pre-push hook treat nonzero as failure; I found no contrary behavior in the callers inspected.
- **C:** The shape check rejects the tested numeric, empty-list and invalid-list `expect` values; it accepts blank text and a lone surrogate. All **11,017** real entries loaded with no problems.
- **D:** Replacing `edits` and `expect` for the naming check leaves a sound name available when either field is malformed; an unsound name is identified by position.
- **E:** The filter removes a bare quoted line and the tested job/step/UTC-timestamp form. The plain tail can still introduce a false target; that tail risk existed on master. See CX2-1 for a fold-induced failure.
- **F:** `[DRIFT]` is recognized. The source instances inspected use it for count drift.
- **G:** The rewritten `#790 r1 CL-L2` case still exercises the unreadable-manifest rc-2 path. The new separate anchors case checks undecodable bytes as rc 1. The CI Python setup entries inspected pin 3.12.
- **H:** The real manifests contain **563** and **193** entries for the two affected targets, matching their pins. The growth row’s arithmetic is 44 × 35.0 + 5 × 26.7 = 1673.5 seconds, rounded to **1674**.
- **I:** The three backlog closing cells and changed docstrings were read in context; CX2-1 limits the batch parser’s claimed behavior.

## Not checked

- **A:** I did not exhaustively exercise arbitrary JSON values through every listed CLI mode and importing script, or prove that the wider exception cannot hide an unrelated `ValueError`.
- **B:** I did not execute every wrapper or independently establish all possible callers.
- **C:** I did not run every accepted `expect` shape through a complete mutation run, or independently compare all entry counts with master.
- **D:** I did not enumerate every malformed entry combined with every possible name.
- **E:** A direct parser probe showed that BOM, ANSI color and an offset timestamp prefix can leave a quoted line matchable as a failure. I did not establish that `gh run view --log` or `--log-failed` emits those forms here. I did not run the long batch-ci self-test.
- **F:** I did not execute every suite to prove that no ordinary output line begins with `[DRIFT]`.
- **G:** I did not individually remove each behavior and rerun its named case, verify both declared case counts by running both suites, or audit every possible CI job outside the inspected setup entries.
- **H:** I did not individually apply the new or changed mutations; the author’s reported kills and CI sweep remain the evidence for those.
- **I:** I did not independently re-audit every marketplace reader or every assertion in the long backlog rows.

## Loosening answers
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
VERDICT: NOT CONVERGED
