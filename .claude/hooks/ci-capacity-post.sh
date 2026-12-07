#!/usr/bin/env bash
# PostToolUse and PostToolUseFailure hook on EVERY Bash call (r1 fold R1-H1: no `if`, so no spelling of a push is
# missed): after a push, cancel the run it replaces if it LANDED (plan Task 11, push first, cancel after). This file
# makes ONE test and derives nothing: it passes stdin to scripts/ci-capacity.py --post-hook and the script's stdout
# through unchanged, EXCEPT that it exits 0 at once when its argument is an absolute directory holding no pending-cancel
# file (the FAST PATH, r2 fold R2-M2: a cancel can be pending only when the pre hook wrote that file, and the script
# deletes it when its last record goes; stdin is not read, as it may be held open).
# Phase 6 (docs/reviews/architecture-review-2026-12-06-ci-capacity-post-hook.md, candidate C): the argument is the
# common directory run-hook.sh's own git named; this file runs NO git and reads no GIT_* variable. With no argument, or
# one that is not absolute, the script runs as before.
# A script that exits 0 gives exit 0. A script that exits non-zero, or cannot be started, gives exit 1 (non-blocking)
# with one NOT RUN line on stderr and NOTHING on stdout.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
SCRIPT="$REPO_ROOT/scripts/ci-capacity.py"
case ${1:-} in /*) [ -e "$1/concurrency/ci-pending-cancels.json" ] || exit 0;; esac
out=$(python3 "$SCRIPT" --post-hook; r=$?; printf '.'; exit $r)
rc=$?
out=${out%.}
if [ $rc -eq 0 ]; then
  printf '%s' "$out"
  exit 0
fi
echo "ci-capacity: NOT RUN — the post-push cancel could not be started ($SCRIPT, exit $rc). A run this push replaces may be left in flight; check with python3 scripts/ci-capacity.py --status." >&2
exit 1
