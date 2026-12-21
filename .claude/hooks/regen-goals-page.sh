#!/usr/bin/env bash
# PostToolUse hook — regenerate the goals view whenever one of its SOURCES is written.
#
# WHY A HOOK AND NOT A SKILL. `/explain-topic` is a composer (and `/explain-diff`, `/brief`, `/explain-findings` were, until 2026-11-23): you
# invoke them about a subject you name, and their bodies are instructions for judgement. This page
# has no subject and no judgement — every field is derived (ADR-0010). A skill here would be a
# wrapper whose entire body is "run the script", and it would have to join
# `scripts/check-explainer-delivery.py`'s PAGE_SKILLS, a check that exists to stop the delivery loop
# being described in a fourth place. `/backlog-table` set this precedent: it is a script plus a hook
# and has no skill at all.
#
# WHY IT MATTERS MORE HERE THAN FOR THE BACKLOG. The backlog page has ONE source. This page has
# five — the node tree (docs/features.md), every spec/plan header, every ADR, the milestone spines,
# and the roots/depends in docs/backlog-page.json (in gen-backlog-page.py's ROOTS/DEPENDS until explain
# wave 2 plan Task 9) — so the number of ways for it to go quietly stale is
# five times larger, and a stale page looks exactly like a current one.
# ⚠ docs/features.md is a source with NO arm below, by the goal-node-tree spec §5.1.1: an edit to it
# alone leaves /goals stale until another trigger or the merge-time regen-pages.sh rebuild. That
# source-list staleness is the class backlog #710 tracks.
#
# NEVER BLOCKS, NEVER FAILS THE TURN. The refusal cases are expected — a document naming no current
# node, a ROOTS key that is no node of the tree — and the point is to surface them at the moment they
# happen rather than the next time someone opens the page.
# ⟳ backlog #493: A FAILURE EXITS 2 WITH ITS MESSAGE ON STDERR. Before, it printed "NOT regenerated … STALE" on
# stdout and exited 0 — and PostToolUse stdout at exit 0 reaches nobody (measured 2026-09-11, the GROUPS refusal:
# docs/memory/a-gates-channel-can-be-weaker-than-the-gate.md). Claude Code's hook reference, PostToolUse at exit 2:
# "Shows stderr to Claude; the tool already ran" — so it reaches the model and still cannot fail the tool call.
# The page itself says so too: regen-pages.py leaves `<page>.html.regen-failed` beside it, and the server's
# `/_stale` banner reads it. Success stays silent on stderr and exits 0.
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

FILE_PATH=$(cat | python3 -c "
import json, sys
try:
    d = json.load(sys.stdin)
except Exception:
    print(''); raise SystemExit
print(d.get('tool_input', {}).get('file_path', '') or '')
" 2>/dev/null) || exit 0

# Every input the page derives from. A source added to gen-goals-page.py and forgotten here is the
# failure mode; the docstring's derivation list is the checklist.
case "$FILE_PATH" in
  */docs/adr/*.md|docs/adr/*.md) ;;
  */docs/superpowers/specs/*.md|docs/superpowers/specs/*.md) ;;
  */docs/superpowers/plans/*.md|docs/superpowers/plans/*.md) ;;
  */scripts/gen-backlog-page.py|scripts/gen-backlog-page.py) ;;
  # explain-w2-t10 r2 (class search for Codex CX2-M1): the roots and depends moved here in plan Task 9.
  */docs/backlog-page.json|docs/backlog-page.json) ;;
  *) exit 0 ;;
esac

# ⛔ backlog #408: built from a FRESH origin/master by regen-pages.py, never from this checkout's tree — so
# the page shows MASTER, not the edit that fired this hook, and the success line says exactly that (review r1 C2).
OUT=$(python3 "$REPO/scripts/regen-pages.py" --page goals --after-edit 2>&1)
PRC=$?
# fix-493 r1 (Claude L2): exit 75 is regen-pages' CANNOT_CHECK — the run could not happen (offline, the lock busy).
# An edit does not move origin/master, so the page is unchanged rather than newly stale, and the runner raised no
# FAILED banner: said as "could not check", never "now STALE".
if [ "$PRC" -eq 75 ]; then
  {
    echo "⚠  a goals source changed, but the page could NOT be checked against origin/master:"
    echo "$OUT" | tail -4
    echo "   The page at http://127.0.0.1:7391/goals is unchanged (no FAILED banner) — behind master only if master moved since its last build."
  } >&2
  exit 2
elif [ "$PRC" -ne 0 ]; then
  {
    echo "⚠  a goals source changed but the page was NOT regenerated:"
    echo "$OUT" | tail -4
    echo "   The page at http://127.0.0.1:7391/goals is now STALE."
  } >&2
  exit 2
fi

echo "$OUT" | grep 'this edit appears after it merges' || echo "↻ goals rebuilt from origin/master"
echo "   http://127.0.0.1:7391/goals"
exit 0
