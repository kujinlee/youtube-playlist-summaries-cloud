Reviewed head: 9a3a48d0d2657e51123374e1b23820ddbc0f5da1

# Round 1 — stop-hook-warning-label — Claude half

Subject: commit 9a3a48d0 on fe274cf0 (backlog #756, #757). Reviewer: Claude, adversarial. Report only.
All experiments ran in scratch copies under `scratchpad/sw-r1-claude/`, never in the worktree.

## What was run

| Check | Result |
|---|---|
| `check-closing-table.py --self-test` (scratch copy of `scripts/`) | 167/167 |
| `bounded_read.py --self-test` (scratch copy, real hook copied in) | 65/65 |
| Edge set, recomputed with `exec_edges` over `git archive` of fe274cf0 and 9a3a48d0 | 363 / afc6586ecae9fac2 → 364 / d7a075fb310d4874; `diff` = exactly one gained line, `scripts/bounded_read.py -> scripts/check-plan-progress.py`, 0 lost. The re-pin is right. |
| Exit-code table (hook lines ~217-223) against each script | Every row holds: banner 0/1/2/4 (`QUIET, WARN, CANNOT_RUN = 0, 1, 2`, `THREAD_BLOCK_RC = 4`); transcript-references 0/1/2; closing-table 0/1/2; ci-watched 0/1/2 (`check-ci-watched.py:157`); plan-progress `WARN = 3` (`:109`), other non-zero blocks; argparse is 2. No observer calls `sys.exit("<str>")`, which would be a silent rc 1. |
| `run-hook.sh` passes stdout and the rc through | Yes, it ends in `exec bash "$hook"`. It already uses `systemMessage` for its own NOT RUN. |
| 4 hand mutations of the hook, run against `bounded_read --self-test` | 2 killed (traceback check removed; `INPUT_RC` guard removed), 2 survived (F2) |
| 6 hand mutations of `check-closing-table.py` | 1 killed by a #757 case, 1 killed only by an unrelated case, 4 survived (F3) |

## Findings

### F1 — MAJOR — a crash that prints no `Traceback` header is labelled "WARNING (not a failure)"
`.claude/hooks/block-idle-stop.sh:251` (`is_warn`), with the claim at `:224-226`.

The hook counts rc 1 as a WARN unless the output contains `Traceback (most recent call last):`. Python does
not print that header for a **SyntaxError, IndentationError or TabError in the script it was asked to run**. It
prints `File "...", line N` / `SyntaxError: ...` and exits 1. Reproduced in a scratch hook, with
`check-closing-table.py` replaced by a file that does not parse:

```
rc=0
{"systemMessage": "Stop hook WARNING (not a failure):\nFile \".../check-closing-table.py\", line 2\n    def (:\n        ^\nSyntaxError: invalid syntax"}
```

A realistic case is an observer left with merge-conflict markers. The check never ran, which makes it a
CANNOT RUN, yet every Stop reports it as "not a failure". That is the mislabel this change exists to prevent,
in the other direction. The comment at `:225-226` ("Forging that line can only make the outcome LOUDER …
so the rule fails safe") covers only a forged header. It says nothing about a crash with no header.

A second gap in the same predicate: **rc 1 with EMPTY output** also counts as a WARN. The empty-text
refusal at `:265` looks only at the whole `COLLECTED`, so it does not catch one silent rc 1 sitting beside
another observer's real warning. Reproduced: closing-table `os._exit(1)` with no output, plus ci-watched
WARN, gives `rc=0` and a systemMessage that carries only the CI text. The silent failure disappears. A
documented WARN always prints its message.

The file already states the root cause at `:192-196`: "Had WARN reused 1, a broken interpreter would have
become a polite non-blocking warning". That is why `check-plan-progress.py` warns with 3. The four
observers still warn with 1, and a text scan of their output cannot reliably separate their WARN from
Python's own crash code.

**Fix options:** (a) the structural fix: move the four observers' WARN off 1 (for example to 3, as
`check-plan-progress` did), so that rc 1 always means a failure; or (b) the minimal fix: count rc 1 as a WARN
only when that observer's own output is non-empty and has neither a Traceback header nor a
`^\s*File ".*", line \d+$` line followed by an `…Error:` line. Add a `bounded_read` case for a SyntaxError
stub and one for a silent rc 1 beside a WARN.

### F2 — MINOR — two hook properties have no case: the observer loop's coverage and the empty-message refusal
`.claude/hooks/block-idle-stop.sh:254`, `:265`; tests in `scripts/bounded_read.py` (the #756 block, from ~`:643`).

- Mutating `for PAIR in "BANNER" "TRANSCRIPT" "TABLE" "CI"` to `for PAIR in "TABLE" "CI"` **survives** (65/65).
  The cases only arm TABLE, CI and PROGRESS. With that mutation, a CANNOT RUN (rc 2) from
  `check-banner-armed` or `check-transcript-references` beside a table WARN would exit 0 as a "WARNING".
  The code is correct today, but nothing would notice it breaking.
- Deleting `if not text: sys.exit(1)` **survives** (65/65). The header promises "refused when empty" (`:45`)
  and the commit says "an empty warning … is exit 1", yet no case drives an rc-1 observer with no output. This
  bites only together with F1's second gap.

**Fix:** arm BANNER=2 and TRANSCRIPT=2 (each beside TABLE=1) in a case that expects exit 1, and add an
"rc 1, empty output, alone" case that expects exit 1.

### F3 — MINOR — four of #757's stated behaviours are untested, and the backlog row presents them as part of the fix
`scripts/check-closing-table.py:945`, `:958`, `:970`, `:908`; `docs/backlog.md:702`.

Each of these mutations kept 167/167 green:

| Mutation | Effect |
|---|---|
| drop `cells[2] != sess` (`:945`) | a warning from ANOTHER session suppresses this one |
| `if not observer_log.col(session) or turn == observer_log.EMPTY:` → `if False:` (`:958`) | with no session or a `-` turn, the lookup matches `-` columns, so an unrelated `-`/`-` line can suppress |
| `act_at <= logged` → `act_at < logged` (`:970`) | the boundary is not pinned. Harmless in practice: `observer_log.now()` truncates to the second, which only biases the check toward warning |
| `_parse_ts` accepts naive times (`:908`) | a naive record time would be compared as UTC |

The "missing act timestamp → warn" branch is killed only incidentally, by `run: the warning was logged`, not by
a #757 case. The backlog #757 row says "a missing act timestamp, a `-` turn or no session warns" alongside
the falsifier, but no case shows any of those three. Practical risk is low: turn ids are uuids, so a
cross-session collision needs a degenerate payload. **Fix:** add three cases (another session, no session,
an act record with no `timestamp`), each expecting WARN, or cut the row's claim down to what the cases show.

### F4 — MINOR — two `check-plan-progress.py` comments are now false: its stdout is no longer swallowed
`scripts/check-plan-progress.py:572-578` (and, more weakly, `:423-424`).

The comment says the hook "surfaces a hook's STDERR to the human on exit 1 and swallows its stdout … ALLOW
keeps stdout: it is the quiet, everything-is-fine channel." The hook now captures `2>&1` and folds every
observer's output into `COLLECTED`, including output from runs that returned 0. Reproduced: a plan-progress
stub that prints an ALLOW line, plus a CI WARN, gives
`{"systemMessage": "Stop hook WARNING (not a failure):\nALLOW stdout line\nCI not watched"}`. In real use, the
`✅ every step … is ticked … Clearing .claude/executing-plan.` line and any `run_optional` "was skipped" line
now reach the human inside the WARNING, or on stderr under exit 1. That is harmless, perhaps even useful, but
two comments now say the opposite, and `:423`'s "reaches NOBODY" is now true only when every observer is quiet.
**Fix:** update both comments, or collect only stderr for rc-0 runs.

### F5 — NIT — the #757 fixture writes a blank line into the log
`scripts/check-closing-table.py` (`seed_log` in the #757 block). `observer_log.record` already ends in `\n`,
and `seed_log` adds a second one. The suppression mutant's failure output shows it: `…OPENER-757\n\nv1…`.
The reader skips the blank line, but it also proves nothing about a reader that would trip on one.

## Attacks with no defect found

- **Stdout before the JSON.** Every child's stdout is captured (`$(…)`), including `bounded_read --stdin` into
  `INPUT` and the `stop_hook_active` probe. The trap is switched off (`EMIT_ON_EXIT=0`) before the single
  `printf`, so only the JSON reaches stdout. Non-UTF-8 output makes the `python3 -c` builder raise, which
  exits 1 and so fails safe. `json.dumps` defaults to `ensure_ascii`, so the JSON is always valid.
- **Block paths.** Plan-progress rc ∉ {0,3} and banner rc 4 still exit 2, and the trap prints every
  collected message to stderr. Signals and other unknown rcs set `NOT_WARN`, so they exit 1. A lost payload
  exits 1 (case killed by a mutation).
- **#757 dedupe in the suppress direction.** `observer_log.now()` truncates microseconds, so a logged
  `when` is never later than the real warning, and an act after a warning cannot fall at or before it.
  Both sides carry an offset (a naive time is None and warns). `newest_act_at` walks newest-first over the
  coalesced window, which `coalesce_injected` keeps in transcript order. An unreadable log (`OSError`,
  `UnicodeDecodeError`) warns with the note. Malformed lines and unparseable `when`s are skipped. Any other
  raise ends in a traceback, which the hook turns into exit 1.
- **Loosening.** Exit 1 and exit 0 are both non-blocking in Claude Code, so moving the warnings to exit 0
  does not open any gate. Suppressing #757 repeats is the owner's request, and it never touches the first
  warning about a given act.

VERDICT: NOT CONVERGED
