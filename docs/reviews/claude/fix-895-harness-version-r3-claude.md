Reviewed head: 128872473aa83f9404615e26e2c116076ff122e1

# fix-895-harness-version, round 3, Claude half

Two Lows, no High, no Medium, no BLOCKER. The code does what it claims through the real command line.

## Findings

### CL3-L1 (Low, not a BLOCKER): the refresh the WARNING prescribes, followed literally, loses a real finding and then reads as `current`

- Where: `scripts/check-publishability.py`, `age_lines`, the `stale` line: "To refresh: replace its names with the tool
  list of a session on <version>, then its `date`, `claude --version` and `source` headers".
- The committed list has a second block (`TaskList`, `TaskCreate`, `TaskUpdate`) that did NOT come from a session. Its own
  header says these stand apart "so the scan still reports them". The WARNING's "replace its names" covers them too.
- Input (RUN, full CLI, fake `claude` 2.1.340): the headers updated to 2.1.340, the first block kept as the session's
  list, the second block gone. Result: rc 0, no warning, `tool_list` is `current`, and detector 4 has 2 `tool-name`
  findings in place of 3 (41 mentions in place of 44). The lost finding is `TaskList` at
  `.agents/skills/shared/explainer-delivery.md:392`.
- Control (RUN): the same refresh with the second block kept gives `current`, 3 findings and 44 mentions.
- Expected: the instruction keeps the names that are not from a session.
- Why Low: the person who edits the file has the header that explains the second block in front of them.
- Base: prints no instruction. Present since round 1's code, not caused by the fold.
- Suggested fix: "replace the names of its first block with ...", and keep the block below it. Text only.

### CL3-L2 (Low, not a BLOCKER): four correct behaviours have no case that fails when they break

Mutations of my own, not in the manifest, each RUN against the whole self-test. All four stayed 190/190:

| Mutation | What would go wrong unnoticed |
|---|---|
| `r.stdout.decode()` without `errors="replace"` | by reading: a `claude` that prints undecodable bytes raises `UnicodeDecodeError`, which `main` does not catch |
| stdout and stderr joined in `installed_claude` | a notice on stderr turns a good answer into `not checked`, and a version on stderr only counts |
| the age line printed only when every component was scanned | an rc 2 scan loses its WARNING |
| `why or unread` in place of `unread or why` | with both faults, the list's own fault is hidden behind `claude`'s |

The shipped code is right in each: I ran the rc 2 scan, and rounds 1 and 2 ran the bytes and stderr inputs. Two more
survivors are not worth a case: no `stdin=DEVNULL`, and `ASK_LIMIT` at 2000. Base: no such code. Not caused by the fold
alone. Suggested fix: one case for undecodable bytes plus text on stderr; optional.

## What held

| Attack | Result |
|---|---|
| Full CLI, six `claude` programs: same, newer, absent, exit 1, hanging, interpreter missing | rc 0 in all; `current`, `stale`, then four `not checked`, each with a true reason. Hanging: 80 s against about 61 s |
| The saved report | the six reports are equal once `tool_list` is removed, and equal to the report of `f80fc68e` |
| The form CI runs (`--out /dev/null`), no `claude` on PATH | rc 0, NOT CHECKED as the last line |
| A declaration that lacks one package, newer `claude` | rc 2, 7 CANNOT RUN, and the WARNING is still printed |
| A map that does not exist | rc 2, one line, no report written |
| A refresh that adds a block with its own `claude --version:` line | `not checked`, "it has 2 ... lines, not one" |
| Readers of the report in `scripts/` | by search, `check-inventory.py` is the only program that reads it. Same rc (3, its existing checkpoint) and same output with no `tool_list` and with each status |
| Readers of `harness_tools` | none outside `check-publishability.py` |
| The manifest | all 20 new entries and the re-anchored `_names_a_tool` entry: the named case went red in each; the control was 190/190 |

## The backlog rows

- **Row 895's closing note is true.** The comparison, the warning naming both versions, NOT CHECKED with rc 0 and no `claude`
  were each run. The installed `claude` is 2.1.340 and the committed header says 2.1.323. No workflow installs `claude`
  (by search). `PR TBD` is still to be filled in; two older closed rows carry the same text.
- **Row 925 is true.** `check-inventory.py` ignores the field, as above. One fact its builder needs: neither committed
  `scan-<date>.json` has been remade, and the latest, 2026-11-21, has no `tool_list` at all, so "not `current`" must
  include an absent field.

## What I ran

- `python3 scripts/check-publishability.py --self-test`: 190/190 on Python 3.14.4, and on Python 3.12 with no `claude` on PATH.
  No `publishability-claude-*` directory was left in the temporary directory.
- The full CLI on a scratch clone, 13 complete scans as described above, and one on a missing map.
- 21 manifest mutations, 10 of my own and one control, each with the whole self-test. Of my own, 4 were killed and 6 survived.
- `check-inventory.py` on four versions of the scan report.
- rc 0 from `check-fixture-variation.py`, `gen-backlog-page.py --self-test` (254/254), `check-docs.py`,
  `check-ratchet-contract.py`, `check-reference-namespace.py --base f80fc68e`, `check-sweep-growth.py`,
  `check-backlog-closure.py` (it warns, about 13 rows, and never fails) and `check-review-rounds.py`.

## Not run

- Linux. "What CI sees" is a macOS run with `claude` absent from PATH.
- The manifest's other 232 mutations, and `check-selftest-counts.py`.
- A refresh from a real 2.1.340 session's tool list: my refreshes reuse the committed names.
- The `UnicodeDecodeError` crash named in CL3-L2, under the mutation: it is read, not run.

## Loosening answers
LOOSENING-CHECK fcb4a6237095: not a loosening
LOOSENING-CHECK 6622a7e963b7: not a loosening
LOOSENING-CHECK 67d8eefa80c1: not a loosening
LOOSENING-CHECK c5042e378922: not a loosening
LOOSENING-CHECK 935d7b887b81: not a loosening

VERDICT: CONVERGED
