<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX4-1 — Major — heartbeat scan treats every `FileNotFoundError` as a missing folder.** Claims A, D and G. This was present before the last repair.

[`fresh_watches`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/scripts/agent-watchdog.py:757) returns an empty set for `FileNotFoundError` from anywhere in the scan, including an error during iteration after the folder was opened. The hook can consequently say that no heartbeat that counts names a builder even though the scan failed before establishing that. The changed test calls its promise “whatever the error” but injects `FileNotFoundError` only as the supposedly gone-folder case.

Evidence, injecting that error while the directory exists:

```text
$ python3 - <<'PY'
import importlib.util, sys, tempfile, os
from unittest.mock import patch
s = importlib.util.spec_from_file_location('wd', 'scripts/agent-watchdog.py')
w = importlib.util.module_from_spec(s)
sys.modules[s.name] = w
s.loader.exec_module(w)
with tempfile.TemporaryDirectory(prefix='idle-scan-') as d:
    with patch.object(w.os, 'scandir',
                      side_effect=FileNotFoundError(2, 'entry vanished')):
        print('folder exists:', os.path.isdir(d))
        print('scan failure result:', w.fresh_watches(d, 0))
PY
folder exists: True
scan failure result: set()
```

Smallest fix: distinguish failure to open an absent directory from errors after the scan has begun; report an incomplete scan as `CannotRun`. Add a case that injects `FileNotFoundError` during iteration and expects that result.

**CX4-2 — Minor — backlog describes the superseded remedy as current.** Claim F. The last repair caused this.

[`docs/backlog.md:829`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/idle-stop-1128/docs/backlog.md:829) says an unread ledger’s message gives “a by-name arm command, never `--from-ledger`.” The current constant does the opposite.

```text
$ rg -n 'by-name arm command, never' docs/backlog.md
829:| 848 | … its message names the repair and a by-name arm command, never `--from-ledger` …
```

Smallest fix: update that current-behavior description to describe the constant `--from-ledger` remedy and its loud failure on an unread ledger.

## Held

- **A:** I printed and read all 64 combinations of seen, NOT MEASURED, NOT READ, worktree-less, ledger problem, and unread-heartbeat inputs to `watch_message`. Their fact composition held for those inputs. CX4-1 is an upstream scan failure that can supply a misleading empty coverage set.
- **B:** In a scratch Git project, `python3 scripts/agent-watchdog.py 30 --from-ledger` stayed running over a dirty builder; `session-state.py --done=builder` exited 0; rerunning the watchdog with the empty ledger exited 2 and named the absence of an in-flight builder. This does not establish every state in the claim.
- **C:** The changed decision path still blocks on uncovered builders or a ledger problem. I found no additional decision change beyond the reserve and previously ruled points.
- **D:** The repository search found the hook as the production caller. Missing folders, other listing errors, individual unreadable files and the cap have the documented handling, subject to CX4-1.
- **E:** The hook passes `started + LEDGER_BUDGET_S - BEAT_RESERVE_S` to the ledger and `started + LEDGER_BUDGET_S` to the heartbeat read. The accepted directory-listing overrun bound still applies.
- **F:** The changed file descriptions reflect the separate deadlines and constant remedy, subject to CX4-2.
- **G:** Both self-tests passed: `171/171` for the watchdog and `118/118` for the hook. The refusal table uses its own literal expected remedy. CX4-1 identifies an error omitted from the listing-failure case.
- **H:** `python3 scripts/check-plan-code.py --anchors .` reported: `every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11426 entries read under .`
- **I:** **Not a loosening** at the flagged documentation and test rewrites. The heartbeat read can now credit a heartbeat during the reserved interval; that is the repair described in the brief.

## Not checked

- **A:** I did not independently reproduce every possible operating-system failure during a heartbeat scan.
- **B:** I did not run the remedy through every state in the architecture review, including an unreadable ledger, an unwatchable worktree beside a good one, and every special-character identifier.
- **C:** I did not repeat the prior round’s full comparison against `49d96eba9`.
- **D:** I did not exercise the entry cap or unreadable heartbeat files independently of the self-tests.
- **E:** I did not measure timing under load.
- **F:** The text search was targeted; it was not a semantic reading of every file under all three directories.
- **G:** I did not independently force every changed case red or establish independence from every machine and ordering condition.
- **H:** I did not run mutations, as prohibited. Anchor and pin validation alone does not establish that every `expect` kills its mutation or that the growth estimate is accurate.
- **I:** I did not run the merge gate itself. The answers below are based on reading the flagged changes in context.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK ec7a3ce54b17: not a loosening
LOOSENING-CHECK 95854d3e9c5e: not a loosening
LOOSENING-CHECK 038f1d0549a3: not a loosening
VERDICT: NOT CONVERGED
