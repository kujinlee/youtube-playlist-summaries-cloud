#!/usr/bin/env bash
# PostToolUse and PostToolUseFailure hook on Bash(*push*): after a push, cancel the run it replaces if it LANDED
# (plan Task 11, push first, cancel after). This file holds NO decision: it passes stdin to scripts/ci-capacity.py
# --post-hook and the script's stdout through unchanged. A script that exits 0 gives exit 0. A script that exits
# non-zero, or cannot be started, gives exit 1 (non-blocking) with one NOT RUN line on stderr and NOTHING on stdout.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
SCRIPT="$REPO_ROOT/scripts/ci-capacity.py"
out=$(python3 "$SCRIPT" --post-hook; r=$?; printf '.'; exit $r)
rc=$?
out=${out%.}
if [ $rc -eq 0 ]; then
  printf '%s' "$out"
  exit 0
fi
echo "ci-capacity: NOT RUN — the post-push cancel could not be started ($SCRIPT, exit $rc). A run this push replaces may be left in flight; check with python3 scripts/ci-capacity.py --status." >&2
exit 1
