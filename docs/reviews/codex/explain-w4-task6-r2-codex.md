<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — MAJOR — [gen-backlog-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t6/scripts/gen-backlog-page.py:1376) — Claim A.** The refusal says to begin the cell with a status word and that “any text can follow it,” but the parser requires whitespace after the word if text follows. Following the instruction with `open, text` is refused again.

In a scratch copy with no migration record, importing the page parser and calling `parse` with that Status cell produced:

```text
open, text => backlog #7: its Status cell starts with `open,`, which is not a status word; begin the cell with one of these (open, parked, needs-you, done), and any text can follow it
```

Smallest fix: say that the word must be followed by whitespace before any additional text, and test a literal repair of a comma-form cell.

**CX2-2 — MINOR — [backlog_vocab.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t6/scripts/backlog_vocab.py:245) — Claim E.** The new cases do not detect an implementation that treats a directory at the record path as an absent record. I inserted this branch before the `lexists` check in a scratch copy and ran its self-test, then imported it with a directory at the record path:

```python
if os.path.isdir(RECORD_PATH):
    return {}
```

```text
mutant self-test rc: 4
1 cases NOT RUN

11/11 passed
directory record rc: 0 output: {}
```

The skipped case was the source-repository-only case; every runnable case passed. Smallest fix: add a directory-at-record-path probe that expects an exception.

## Held

- **A:** The refusal names the row and lists the four words; the literal repair instruction has CX2-1.
- **B:** The implementation reads a present path with `lexists`. A scratch `check-docs.py` run against a record without `pending` ended in a bare traceback with `KeyError: 'pending'`; it did not silently treat the record as absent.
- **C:** The text and page use `SETTLED_REMEDY`; the skill describes the older-form exception.
- **D:** The named case, inverted mutation, pin comment and inventory note reflect the new rule. The searched present-tense references did not reveal another obsolete statement.
- **E:** The worktree self-tests passed: vocabulary **12/12**, status **107/107**, and backlog page **355/355**. CX2-2 identifies a wrong implementation that the new runnable cases miss.
- **F:** `python3 scripts/check-plan-code.py --anchors .` reported: `every mutation anchor resolves exactly once ... 126 manifests, 11396 entries`. The manifest counts match their pins.
- **H:** **Not a loosening** at `check-group-claims.py`, under the coordinator’s CX-2 ruling.

## Not checked

- **A:** I did not exhaust every possible cell or every present-tense reader.
- **B:** I did not run every importing program against every malformed-record variant, or reproduce an unreadable file.
- **C:** I did not run both goal-tree renderers against pending and non-pending scratch rows.
- **D:** The text search does not prove that every sentence in the requested directories is current.
- **E:** I did not establish independence from every machine, clock, load, or case-order condition.
- **F:** I did not run the mutation sweep or independently time the 19-second growth estimate.
- **G:** I did not compare the repository’s generated page, goal tree, and all backlog gates against the base.
- **H:** The answers below cover the flagged paths; they do not establish that every other check is unchanged.

## Loosening answers
LOOSENING-CHECK 891bfebe92bb: not a loosening
LOOSENING-CHECK ae301f0f8ae3: not a loosening
LOOSENING-CHECK 8a4c408f8dab: not a loosening
LOOSENING-CHECK b0d470a586a9: not a loosening
LOOSENING-CHECK bd7167c6099c: not a loosening
LOOSENING-CHECK 32f293323ffb: not a loosening
LOOSENING-CHECK 08521a3c1a94: not a loosening
LOOSENING-CHECK bbeb6943b6a3: not a loosening
LOOSENING-CHECK 10e4d3fc6018: not a loosening
LOOSENING-CHECK 2ee3a62ea535: not a loosening
LOOSENING-CHECK ba6e3033008f: not a loosening
LOOSENING-CHECK e625d61f4336: not a loosening
LOOSENING-CHECK 10f1d57f7a89: not a loosening
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
