#!/usr/bin/env bash
# PostToolUse and PostToolUseFailure, every tool: tell the agent ONCE that an automatic compaction of its context has
# begun, so it can update the handoff file before the switch (backlog #1106). `compaction-state.py --snapshot` leaves the
# mark, in `.remember/compaction/.marks/` of the MAIN checkout; `--warn` tells its owner and removes it.
#
# ⚠ IT RUNS AFTER EVERY TOOL CALL, so Python starts only when this shell cannot rule the caller out:
#   - with no mark at all it is a file test, no fork. The main checkout is found here by reading `.git` and `commondir`. That is
#     only a filter; Python asks git, by the one rule, before it acts. When this reading finds no answer, Python is started, so
#     an odd checkout costs time and never the warning;
#   - with marks, a mark `<session>[.<agent>]+<random>` can be the caller's only if BOTH its ids are in the payload. The ids are
#     written raw into the name, and `compaction-state.py` accepts only [A-Za-z0-9_-], so neither holds a `.` or a `+`, and an id in
#     the payload reads the same unless a JSON escape spells one of its characters (`\u002d` to `\u007a`). Such an escape, or a
#     payload that does not end in `}` (cut, or not read within 2 s), proves nothing, and Python starts. The payload reaches it unchanged;
#   - a payload with a NUL byte, which no JSON has and this shell cannot hold, is not acted on: a line on stderr, the mark stays.
#   A session's id is in its subagents' payloads too, so the main agent's mark starts Python for them, for at most 30 minutes.
# MEASURED 12-28 on the project's Mac through the launcher, a 2 kB payload, median of 15: no mark 12 ms, another session's 13 ms,
# another agent's 12 ms, the agent's own 196 ms. Before this filter, any mark cost every call 193 ms.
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
warn() {
  python3 "$root/scripts/compaction-state.py" --warn || echo "compaction-state --warn: CANNOT RUN, exited $?" >&2
}
if [ -z "$common" ] || [ ! -d "$common" ]; then
  warn
  exit 0
fi
set --
for m in "$common"/../.remember/compaction/.marks/*; do
  [ -e "$m" ] || [ -L "$m" ] || continue
  set -- "$@" "${m##*/}"
done
[ $# -gt 0 ] || exit 0
if IFS= read -r -d '' -t 2 payload; then   # it succeeds only at a NUL; the end of the input is a failure
  echo "compaction-warn: the payload holds a NUL byte — NOT ACTED ON, the mark stays" >&2
  exit 0
fi
start=
case $payload in
  *'\u00'[2-7]*|'') start=1 ;;
  *'}'|*'}'$'\n') ;;
  *) start=1 ;;
esac
for n; do
  n="${n%%+*}"
  case $payload in *"${n%%.*}"*) ;; *) continue ;; esac
  case $payload in *"${n##*.}"*) start=1 ;; esac
done
[ -n "$start" ] || exit 0
printf '%s' "$payload" | warn
exit 0
