#!/usr/bin/env bash
# PostToolUse hook — rebuild EVERY generated page after a Bash command whose TEXT contains `gh pr merge`
# (owner decision D3, 2026-10-28). A plain substring, deliberately over-eager: a false fire costs one rebuild
# (~18 s); a miss needs `eval`, an alias, or a merge spelled without that text. No shell is parsed.
# Registered under BOTH PostToolUse and PostToolUseFailure (round 4 W1): a merge followed by a failing
# command exits non-zero and is delivered to the failure event.
# and the goal tree alone after an edit of docs/goal-threads.md (backlog #363). The decisions and the
# runner live in scripts/regen-pages.py, which has the cases; this file only hands it the payload.
# ⛔ backlog #408: every page is built from a FRESH origin/master tree (a new private temp tree each run), never from
# the checkout this hook runs in — that checkout may be behind master and hold uncommitted edits.
#
#     bash .claude/hooks/regen-pages.sh --self-test     # runs scripts/regen-pages.py --self-test
#
# NEVER BLOCKS, NEVER FAILS THE TOOL CALL (PostToolUse and PostToolUseFailure run after it). Each generator
# has its own timeout and one failing never stops the others; every page NOT rebuilt is named in the output.
# ⟳ backlog #493: the exit code now carries information — 0 when every page rebuilt (or none was due, silent
# unless the runner spoke), 2 when any did not, with the whole report on stderr.
# ⟳ backlog #493: A FAILURE EXITS 2 WITH ITS MESSAGE ON STDERR. Before, it printed "NOT regenerated … STALE" on
# stdout and exited 0 — and PostToolUse stdout at exit 0 reaches nobody (measured 2026-09-11, the GROUPS refusal:
# docs/memory/a-gates-channel-can-be-weaker-than-the-gate.md). Claude Code's hook reference, PostToolUse at exit 2:
# "Shows stderr to Claude; the tool already ran" — so it reaches the model and still cannot fail the tool call.
# The page itself says so too: regen-pages.py leaves `<page>.html.regen-failed` beside it, and the server's
# `/_stale` banner reads it. Success stays silent on stderr and exits 0.
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

if [ "${1:-}" = "--self-test" ]; then
  exec python3 "$REPO/scripts/regen-pages.py" --self-test
fi

OUT=$(python3 "$REPO/scripts/regen-pages.py" --hook 2>&1)
RC=$?
if [ "$RC" -ne 0 ]; then
  {
    [ -n "$OUT" ] && printf '%s\n' "$OUT"
    # fix-493 r1 (Claude L1): no claim about banners here — the runner says which pages carry one, and when none
    # could be raised (the server did not load).
    echo "⚠  regen-pages.py exited $RC — the pages it names above were NOT rebuilt and are STALE."
  } >&2
  exit 2
fi
[ -n "$OUT" ] && printf '%s\n' "$OUT"
exit 0
