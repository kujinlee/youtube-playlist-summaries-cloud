<!-- codex-review: model=gpt-6.1-terra -->

**X1-M1 — Answered-read failures are displayed twice.**  
Severity: MEDIUM · BLOCKER: no · Caused by this branch: yes · [goal-tree.py:1522](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/goal-tree-needs-lows/scripts/goal-tree.py:1522)

A snapshot with `needs_mark_not_read: "ValueError: UNIQUE_FAILURE"` and `cannot: ["answered asks: ValueError: UNIQUE_FAILURE"]` renders `UNIQUE_FAILURE` twice in `render_text`: once in the new answered-ask mark warning and once in the tree’s CANNOT RUN line. The served page likewise includes the failure in both the mark warning and live-read failure banner. This violates the requested once-only reporting, although the failure remains visible and prevents logging.

Fix: retain the failure in `cannot` for the logging guard, but suppress its duplicate detail in the general rendered failure output when the mark warning already reports it. Add a test against the complete print and page output.

## Commands run

- `git diff --stat`, `git diff --name-only`, and targeted `git diff` and `sed` reads: inspected the branch changes, backlog rows, and relevant source. The four files named in the loosening checks have no changes in this diff.
- Repository-wide `rg` searches for snapshot fields, log consumers, and stale-page handling: inspected the goal-tree, agenda, session-state, compaction-related and served-page references.
- `python3 scripts/goal-tree.py --self-test`: **772/772 passed**.
- `python3 scripts/regen-pages.py --self-test`: first run **132/133 passed**, with the process-group timeout case failing; rerun **133/133 passed**. The branch changes only a comment in this script.
- Python `render_text` probe with the snapshot described in X1-M1: counted **two** occurrences of the failure.
- Scratch-copy mutation of the #903 answered-problem filter: its named test failed; **771/772 passed**.
- Scratch-copy mutation reverting the #907 heading line rule to `splitlines`: its named test failed; **771/772 passed**.
- `git status --short`: no tracked changes reported.

The cross-worktree cases and large-document performance were inspected but not independently exercised with a concrete fixture in this review.

## Loosening answers
LOOSENING-CHECK cc3623cd6002: not a loosening
LOOSENING-CHECK afcccd35f3e6: not a loosening
LOOSENING-CHECK 8a4cbddad280: not a loosening
LOOSENING-CHECK 91913fc74d7f: not a loosening
LOOSENING-CHECK 152e34d9cb4c: not a loosening
LOOSENING-CHECK 7d578f65c6d6: not a loosening
LOOSENING-CHECK 1ed337ceb1c7: not a loosening
LOOSENING-CHECK ef4daaad40a7: not a loosening
LOOSENING-CHECK d4e0ae461ea4: not a loosening
LOOSENING-CHECK b1f809157b33: not a loosening
LOOSENING-CHECK 2ec1bbb14bee: not a loosening
LOOSENING-CHECK 2f311d3fb2a0: not a loosening
LOOSENING-CHECK cb8bb9964f53: not a loosening
LOOSENING-CHECK e2f0f7d1def4: not a loosening
LOOSENING-CHECK 0ff156a500b8: not a loosening
LOOSENING-CHECK 899d06733e93: not a loosening
LOOSENING-CHECK 81f8151941a8: not a loosening
LOOSENING-CHECK a23bc952b45b: not a loosening
LOOSENING-CHECK a14a3544f184: not a loosening
LOOSENING-CHECK 0b68adfd823a: not a loosening
LOOSENING-CHECK dda7b5238d9f: not a loosening
LOOSENING-CHECK c8963d93078b: not a loosening
VERDICT: NOT CONVERGED
