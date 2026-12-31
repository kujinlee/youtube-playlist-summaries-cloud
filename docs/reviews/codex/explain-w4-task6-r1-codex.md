<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — [backlog_vocab.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t6/scripts/backlog_vocab.py:95) — claim A**

A new project containing an older status cannot build its backlog page. In a scratch copy with no record, a row whose status was `BUILT in PR 3` produced:

```text
$ HOME=<scratch-home> EXPLAINER_SERVE_ROOT=<scratch-pages> python3 <scratch>/scripts/gen-backlog-page.py --out <scratch-pages>/out.html
REFUSED: backlog #7: its Status cell starts with `BUILT`, which is not one of open, parked, needs-you, done, and the row is not pending
Nothing was written; the existing page is left as it was.
rc=1
```

A direct parser comparison on the same row returned `[(None, False)]` under `EVERY_ROW` and raised that `ShapeError` under `{}`. Empty and unknown status cells likewise changed from accepted to refused. The message names the permitted words, but does not tell the owner how to migrate an older row. A missing Status column was refused under both modes.

Smallest fix: decide and document a migration path for existing old-form rows, and make the refusal tell the owner how to apply it. If old-form rows must continue to build, the plan’s strict no-record behavior needs revisiting.

**CX-2 — MINOR — [check-group-claims.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t6/scripts/check-group-claims.py:254) — claims B and H**

This is **a loosening** of a check. In a scratch probe, two rows with status `open ✅ old work` and a group containing both were passed through `load_rows` and `claim_errors` under each pending mode:

```text
EVERY_ROW open [] errors ["'Group': 0 open member(s), needs 2. Retire it and let the item render in the index"]
{} open [7, 8] errors []
```

The group check now accepts this input where the former reading rejected it. The closure hygiene check also changes its observation for a `done` row without a tick: its `findings` result changed from `(['7'], [])` to `([], [])`. That check is warn-only.

Smallest fix: explicitly accept this consequence in the contract or preserve the former check behavior where it is required; add a regression case for the chosen behavior.

**CX-3 — MINOR — [backlog_vocab.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t6/scripts/backlog_vocab.py:276) — claims C and D**

The new record-presence case detects a missing or empty record, but not partial loss of decided entries. In a scratch copy of this repository’s record, retaining one of 92 `decided` entries:

```text
pending 0 decided 1
$ python3 <scratch>/scripts/backlog_vocab.py --self-test
  ok     explain wave 4 cut 3: our own record file is present
11/11 passed
rc=0
```

This matches the plan’s “at least one” assertion, but means a valid truncated record can pass silently. With the record absent, `backlog_status.py --check` without a base also returned `no migration record — the migration has not run`, rc 0; the vocabulary self-test did fail. A dangling link failed that self-test; a directory caused an import-time `IsADirectoryError`.

Smallest fix: if protecting the 92 decisions is intended, validate the expected decided entries or compare against the base record, rather than checking only non-emptiness.

**CX-4 — MINOR — [gen-backlog-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t6/scripts/gen-backlog-page.py:4606), [backlog_vocab.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t6/scripts/mutations/backlog_vocab.json:69), and [inventory.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t6/docs/marketplace/inventory.json:1898) — claims D and F**

Beyond the two known comments, these current descriptions became false:

```text
$ rg -n 'with no migration record every row is read|no record PENDING is \{\} instead|with no record beside it every row|no-record EVERY_ROW' scripts docs/marketplace/inventory.json
scripts/gen-backlog-page.py:4606: case("with no migration record every row is read by today's rule",
scripts/mutations/backlog_vocab.json:69: "name": "backlog #471: with no record PENDING is {} instead of EVERY_ROW",
scripts/mutations/expected_mutations.py:664: # calling `_BS.is_pending`, so the no-record EVERY_ROW is not honoured (3.25).
docs/marketplace/inventory.json:1898: ... with no record beside it every row is pending (today's rule) ...
```

The page case passes because it explicitly binds `EVERY_ROW`, not because the record is absent. The inverted mutation now changes `{}` to `EVERY_ROW`, the reverse of its name.

Smallest fix: rename the case and its mutation expectation together, rename the inverted mutation, and update the current inventory and mutation-pin comment. Historical plan statements should remain identifiable as historical.

## Held

- **A:** The template-shaped `needs-you` row parses as `needs-you` under the empty map. Older, empty and unknown statuses have the failure described in CX-1. A missing Status column was refused in both modes.
- **C:** The actual record has `0` pending and `92` decided. The vocabulary self-test passed `11/11`; absent and dangling records made its new case fail, and a directory failed at import. Partial valid loss is CX-3.
- **D:** Outside the source repository, the vocabulary suite reported `10/10 passed`, one NOT RUN, and rc `4`, matching `fixture_git.suite_rc`. A deliberately wrong implementation that filters out pending row `42` still passed all `11/11` cases in the source-shaped scratch copy.
- **E:** `python3 scripts/check-plan-code.py --anchors .` reported every anchor resolves once and every manifest count matches its pin: 126 manifests and 11,395 entries. The changed absent-record mutation and both new mutations failed their named cases in scratch trials. The pins are 9 and 120; the growth row records 18 seconds.
- **F:** The additional false current descriptions found are in CX-4. The two comments identified by the requester are excluded.
- **H:** A loosening, at `check-group-claims.py`, as shown in CX-2.

## Not checked

- **A:** I did not build both complete pages for every template row or run the goal tree in the scratch project.
- **B:** I inspected the principal pending-set readers, but did not execute every named suite or every `backlog_status.py` mode.
- **C:** I did not compare this repository’s built backlog page against `WAVE4_PAGE_BASE`.
- **D:** I did not establish whether every case is independent of machine, clock, load and ordering.
- **E:** I did not run the full mutation sweep, as requested.
- **F:** The search found the current statements in CX-4 and historical plan statements; I cannot establish that every relevant sentence under all of `docs/` was found.
- **G:** I did not run all nine suites or the page comparison required to establish every Task 6 table row and FAILS IF condition.

## Loosening answers
LOOSENING-CHECK 891bfebe92bb: not a loosening
LOOSENING-CHECK ae301f0f8ae3: not a loosening
LOOSENING-CHECK 8a4c408f8dab: finding: the group-claims check accepts a group with two open status words and old tick marks that the former pending reading rejected for having zero open members
LOOSENING-CHECK b0d470a586a9: not a loosening
LOOSENING-CHECK bd7167c6099c: not a loosening
LOOSENING-CHECK 32f293323ffb: not a loosening
LOOSENING-CHECK 10e4d3fc6018: not a loosening
LOOSENING-CHECK 2ee3a62ea535: not a loosening
LOOSENING-CHECK ba6e3033008f: not a loosening
LOOSENING-CHECK e625d61f4336: not a loosening
LOOSENING-CHECK 10f1d57f7a89: not a loosening
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
