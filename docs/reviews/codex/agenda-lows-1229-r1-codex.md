<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — Major — NEEDS YOU omits the newer agenda unless the snapshot’s agenda has expired.**  
[scripts/goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/agenda-lows-1229/scripts/goal-tree.py:4990)

Input: replay a snapshot holding agenda A, ending `2026-12-18 02:00`, at `2026-12-18 01:45`; the log also holds agenda B, recorded at `01:30`. A bare `--print` says under A’s heading that B is newer, but NEEDS YOU says “nothing waits on you” without mentioning B. The page’s NEEDS YOU renders “Needs you — nothing,” while its agenda section reports B. The same omission occurs when the snapshot recorded no agenda; unread and older-format snapshots report their own uncertainty but not the log’s newest agenda.

Evidence: I drove `main --print` with a temporary log and stubbed checkout/tree dependencies, then rendered `needs_html` and `agenda_html` with the same snapshot. `agenda_note` incorporates the gap only in its `expired` branch.

Fix: have `agenda_note` report `agenda_gap` for every snapshot state when present, preserving any separate unread or expiry information, and add text and page cases for a still-current agenda and an unheld agenda.

**CX-2 — Major — A restored log is described as containing a newer agenda without evidence that it was recorded later.**  
[scripts/goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/agenda-lows-1229/scripts/goal-tree.py:4488)

Input: a snapshot taken at `2026-12-18 01:00` has `"agenda": null`. Restore an agenda log containing only agenda ID 1, recorded at `2026-12-17 20:00`, then run bare `--print`. It says “a newer agenda was recorded 2026-12-17 20:00.” The snapshot has no stored agenda identity to compare with the log, and the log does not establish that this record was made after the snapshot.

Evidence: the temporary-root `main` replay produced that output for the `none`/`same` matrix cell. The branch labels every `kind == "none"` result “newer,” regardless of the log’s provenance.

Fix: for a snapshot with no agenda identity, say “the newest agenda was recorded …” rather than “a newer agenda,” unless there is stored evidence establishing the ordering. Add a restored-log case.

**CX-3 — Major — Missing and empty logs are silent for two snapshot shapes.**  
[scripts/goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/agenda-lows-1229/scripts/goal-tree.py:4484)

Input: replay either a snapshot with `"agenda": null` or an older snapshot with no `agenda` key, with the agenda log absent or empty. Bare `--print` exits 0 but gives no indication that the log is missing or empty. This contradicts the stated claim that an absent or empty log is said.

Evidence: all four combinations were run through `main` in the temporary-root matrix. The `kind in AGENDA_UNHELD` return suppresses the note; the added self-test explicitly expects that suppression for the no-agenda/no-log case.

Fix: return and render an explicit missing-or-empty-log note for these shapes too, and update the no-agenda/no-log expectation to check it.

## Held

- The required checks passed: `python3 scripts/goal-tree.py --self-test` reported **1137/1137**, and `python3 scripts/check-plan-code.py --anchors .` reported all **11,354** anchors and pins valid. The time-limited fetch case did not fail.
- I exercised all 30 requested snapshot/log combinations through `main --print` with a temporary root and stubbed checkout/tree dependencies. Apart from the findings above, the held-agenda same-log and ticked-log cases had no gap; malformed logs did not take print down.
- The gap text is HTML-escaped in a direct agenda rendering check. The owner’s `/agenda` awk filter retains its warning text.
- I applied the non-`Malformed` exception mutation on a temporary archive. Its named case went red and the suite stopped with exit 5.
- Direct `home_path` checks covered relative, absolute, `~/`, `~root`, an unknown tilde-prefixed name, and unset `HOME`. The required self-test also passed its two option-specific home-path cases.

## Not checked

- I did not run the full 30-cell matrix through `main --page`, or independently exercise the regeneration hook and every combined snapshot/replay mode.
- I did not manually run every new mutation, or drive every tilde-path variant through both command-line options.
- I did not independently verify every changed prose claim or every reader of the old output words; the repository search found no matching readers outside the script.

VERDICT: NOT CONVERGED
