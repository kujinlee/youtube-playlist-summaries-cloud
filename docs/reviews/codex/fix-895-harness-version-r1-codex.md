<!-- codex-review: model=gpt-6.1-terra -->

**X1-H1 — Conflicting headers can be reported as current**

Severity: HIGH. **BLOCKER: yes. Caused by this branch: yes.** [check-publishability.py:974](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-895-harness-version/scripts/check-publishability.py:974)

With a fake `claude` reporting `2.1.323`, a tool list containing both `# claude --version: 2.1.323` and `# claude --version: 2.1.340` was accepted and classified `current`. The first match wins, so an ambiguous or stale list can produce a false green. A version header placed after `TaskList` was also accepted as a header and classified current.

Fix: require exactly one version header in the header block before the tool names; classify duplicates and misplaced headers as not checked or refuse the scan. `f80fc68e` also accepted both files, but did not claim their versions were current.

**X1-M1 — The inventory reader silently discards the check status**

Severity: MEDIUM. **BLOCKER: no. Caused by this branch: yes.** [check-inventory.py:646](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-895-harness-version/scripts/check-inventory.py:646)

I added `tool_list: {"status":"not checked","listed":"2.1.323","installed":null}` to a scan report. `check-inventory.py` accepted the new key and proceeded without mentioning it; its loader returned only the component entries. The full command failed on four unrelated inventory errors, so I did not demonstrate a successful inventory verdict on that fixture. A reader using that loader nevertheless has no indication that detector 4’s list was unchecked.

Fix: propagate the status to inventory evaluation and visibly qualify its result, or refuse a verdict that relies on an unchecked list. `f80fc68e` had no status to propagate and likewise supplied no indication of this uncertainty. The CLI’s explicit `NOT CHECKED` line is honest for an interactive reader, but it is not an adequate substitute for the requested CANNOT RUN for report consumers that discard it.

**X1-L1 — Subprocess output has no size bound**

Severity: LOW. **BLOCKER: no. Caused by this branch: yes.** [check-publishability.py:984](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-895-harness-version/scripts/check-publishability.py:984)

A fake `claude` emitting three million bytes returned all three million to `installed_claude`, which captures stdout and stderr in memory before validating them. The result was `not checked`; I did not demonstrate an out-of-memory failure. A time limit alone does not bound output volume.

Fix: read a small bounded amount and terminate or reject the subprocess when it exceeds that limit. `f80fc68e` did not execute `claude`, so it did not have this exposure.

**Commands run**

- `git diff f80fc68e..035bf2b1` and targeted source searches: inspected the branch, backlog row 895, the flagged paths, and report readers. The code search identified `check-inventory.py` as the scan-report reader.
- `python3 scripts/check-publishability.py --self-test`: **185/185 passed**.
- `python3.12 scripts/check-publishability.py --self-test`: **185/185 passed**.
- Ran a scan with a fake `claude` first on `PATH` and `--out`: completed with all 43 components scanned and a `NOT CHECKED` line. The fake was changed during this run, so this does not establish the matching-version CLI case.
- Ran controlled version probes using a fake `claude`: a two-line version, stderr-only version, invalid UTF-8, and terminal control characters produced `not checked`; a three-megabyte output was captured and rejected as unexpected. A sleeping child was stopped at the 0.3-second limit. Whitespace around a version was accepted; a version suffix was distinguished; a prefix was rejected. The duplicate and misplaced-header results are in X1-H1. The terminal-control probe did not put control characters in the resulting status.
- Ran `check-inventory.py --root` against a scratch report carrying the new key: the reader accepted the key, then reported four unrelated inventory errors. Its `load()` returned 48 component entries without the age status.
- Applied the first five new mutations individually to the scratch copy and ran their self-tests: all five exited 1 and the case named by each mutation went red. The first attempt lacked a scratch dependency and did not constitute a mutation test; it was rerun after adding that dependency.
- Attempted a memory-limit probe, but the host rejected the requested resource limit; no memory-exhaustion result was established.
- `git status --short`: clean. The scratch directory was deleted.

The probes did not exhaustively compare every exit code and output line with `f80fc68e`, nor did they independently test all 11 mutations. The requested grandchild case was covered by the passing self-test; my separate timeout probe used a sleeping child.

## Loosening answers
LOOSENING-CHECK 6622a7e963b7: not a loosening
LOOSENING-CHECK 67d8eefa80c1: not a loosening
LOOSENING-CHECK c5042e378922: not a loosening
LOOSENING-CHECK 935d7b887b81: not a loosening
VERDICT: NOT CONVERGED
