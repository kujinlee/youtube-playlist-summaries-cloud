#!/usr/bin/env bash
# PostToolUse and PostToolUseFailure, every tool: tell the agent ONCE that an automatic compaction of its context has
# begun, so it can update the handoff file before the switch (backlog #1106). `compaction-state.py --snapshot` leaves the
# mark, in `.remember/compaction/.marks/` of the MAIN checkout; `--warn` tells its owner and removes it.
#
# ⚠ IT RUNS AFTER EVERY TOOL CALL. With no mark at all it is a file test: no Python, no fork. So the main checkout is found
# here by reading `.git` and `commondir`. That is only a filter; Python asks git, by the one rule, before it acts. When this
# reading finds no answer, Python is started, so an odd checkout costs time and never the warning.
# MEASURED 2026-12-28 on a loaded Mac, median of 20 runs. No mark: 14.5 ms with the launcher in a main checkout, 25.6 ms in a
# linked worktree; without the launcher 6.5 and 9.8 ms, where bash alone takes 6.2. Another agent's live mark: 345 ms.
# ⛔ ALWAYS EXIT 0. Only the JSON answer goes to stdout; a failure goes to stderr.
root="${BASH_SOURCE[0]%/*}/../.."
common=
if [ -d "$root/.git" ]; then
  common="$root/.git"
elif [ -f "$root/.git" ] && IFS= read -r line < "$root/.git"; then
  gitdir="${line#gitdir: }"
  case "$gitdir" in /*) ;; *) gitdir="$root/$gitdir" ;; esac
  if [ -f "$gitdir/commondir" ] && IFS= read -r line < "$gitdir/commondir"; then
    case "$line" in /*) common="$line" ;; *) common="$gitdir/$line" ;; esac
  fi
fi
if [ -n "$common" ] && [ -d "$common" ]; then
  set -- "$common"/../.remember/compaction/.marks/*
  [ -e "$1" ] || exit 0
fi
python3 "$root/scripts/compaction-state.py" --warn || echo "compaction-state --warn: CANNOT RUN, exited $?" >&2
exit 0
