#!/usr/bin/env bash
# PostToolUse and PostToolUseFailure hook on EVERY Bash call (r1 fold R1-H1: no `if`, so no spelling of a push is
# missed): after a push, cancel the run it replaces if it LANDED (plan Task 11, push first, cancel after). This file
# holds NO decision: it passes stdin to scripts/ci-capacity.py --post-hook and the script's stdout through unchanged.
# r2 fold (R2-M2): the FAST PATH. A cancel can be pending only when the pre hook wrote the pending-cancel file, and the
# script deletes that file when its last record goes, so when git names the common directory and the file is absent
# this call exits 0 before Python starts, without reading stdin (it may be held open). When git cannot name it, the
# script runs as before.
# A script that exits 0 gives exit 0. A script that exits non-zero, or cannot be started, gives exit 1 (non-blocking)
# with one NOT RUN line on stderr and NOTHING on stdout.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
SCRIPT="$REPO_ROOT/scripts/ci-capacity.py"
common=$(git -C "${CLAUDE_PROJECT_DIR:-$REPO_ROOT}" rev-parse --path-format=absolute --git-common-dir 2>/dev/null) \
  && [ -n "$common" ] && [ ! -e "$common/concurrency/ci-pending-cancels.json" ] && exit 0
out=$(python3 "$SCRIPT" --post-hook; r=$?; printf '.'; exit $r)
rc=$?
out=${out%.}
if [ $rc -eq 0 ]; then
  printf '%s' "$out"
  exit 0
fi
echo "ci-capacity: NOT RUN — the post-push cancel could not be started ($SCRIPT, exit $rc). A run this push replaces may be left in flight; check with python3 scripts/ci-capacity.py --status." >&2
exit 1
