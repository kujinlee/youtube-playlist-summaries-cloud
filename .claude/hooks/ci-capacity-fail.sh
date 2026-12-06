#!/usr/bin/env bash
# PostToolUseFailure hook on Bash: a failed single-start command releases its CI capacity reservation (P15).
# This file holds NO decision (plan Task 5, Phase 6): it passes stdin to scripts/ci-capacity.py and the script's
# stdout through unchanged. A script that exits 0 gives exit 0. A script that exits non-zero, or cannot be started,
# gives exit 1 (non-blocking) with one NOT RUN line on stderr and NOTHING on stdout. Every answer is the script's.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
SCRIPT="$REPO_ROOT/scripts/ci-capacity.py"
out=$(python3 "$SCRIPT" --fail-hook; r=$?; printf '.'; exit $r)
rc=$?
out=${out%.}
if [ $rc -eq 0 ]; then
  printf '%s' "$out"
  exit 0
fi
echo "ci-capacity: NOT RUN — the script could not be started ($SCRIPT, exit $rc). CI capacity is NOT being checked; fast-forward the main checkout." >&2
exit 1
