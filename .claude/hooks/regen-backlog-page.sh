#!/usr/bin/env bash
# PostToolUse hook — regenerate the backlog HTML view whenever one of its three sources is written:
# docs/backlog.md, scripts/gen-backlog-page.py and docs/backlog-page.json (see PM-3 below).
#
# WHY A HOOK. The page is a build artifact: it shows docs/backlog.md as of the last time the
# generator ran, and NOTHING on the page says "the source has moved on since". Measured
# 2026-08-21: within one minute of shipping it, the page's footer read `5e45814` while the file
# had reached `302145c`. The reader had no way to know, because a stale page looks exactly like a
# current one.
#
# The alternative was a written rule — "regenerate after editing the backlog" — which is the shape
# `docs/dev-process.md` explicitly warns against: *"Before adding a rule here, ask whether it can be
# a script."* It can. Editing the backlog is the trigger; there is no reason for a human to be the
# one who notices.
#
# WHY PostToolUse AND NOT PreToolUse: nothing here should be blocked. Editing the backlog is the
# work. What must not happen is the edit landing and the view silently keeping the old numbers.
#
# NEVER BLOCKS, NEVER FAILS THE TURN (a PostToolUse hook cannot: the edit already landed). A missing
# page root, a python that is not there, a generator that refuses because the groups in
# docs/backlog-page.json are out of date (until explain wave 2 plan Task 10, the GROUPS literal in the script) —
# none of those stops someone editing a markdown file. The refusal case in particular is EXPECTED:
# filing a new item makes the generator exit nonzero until the item is grouped, and the message below
# is how that is surfaced at the moment it happens rather than the next time someone opens the page.
# Both failures below — this checkout's generator refusing the edit, and the page not being rebuilt
# from master — exit 2 with their message on stderr.
# ⟳ backlog #493: A FAILURE EXITS 2 WITH ITS MESSAGE ON STDERR. Before, it printed "NOT regenerated … STALE" on
# stdout and exited 0 — and PostToolUse stdout at exit 0 reaches nobody (measured 2026-09-11, the refusal over the
# then GROUPS literal, now docs/backlog-page.json's groups:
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

# ⛔ THE TRIGGER IS THE SOURCE BEING NEWER, NOT WHICH TOOL WROTE IT (2026-09-09).
# This used to fire ONLY when `tool_input.file_path` was docs/backlog.md — a TOOL-shaped trigger for
# a CONTENT-shaped question. MEASURED: a whole session edited docs/backlog.md through Bash heredocs
# (which this project's auto-mode actively prefers), so `file_path` was empty every time and the hook
# never ran once. The page it maintains was five days stale and nothing said so.
#
# Now: regenerate if the named file IS the backlog, OR if the page is simply older than the backlog.
# The second arm costs one `stat` and makes the hook self-healing — whatever wrote the file, the next
# Edit/Write anywhere in the repo notices and catches up.
# ⛔ explain wave 2 Task 11: THE PAGE'S PATH IS ASKED OF THE GENERATOR, never held here. This line used to be
# `PAGE="$HOME/explainers/backlog-table.html"` — a second copy of the page-root rule, which ignored
# EXPLAINER_SERVE_ROOT while brief-compose.py's `served_root` honoured it. `--print-out` prints the path a run with no
# `--out` writes (EXPLAINER_SERVE_ROOT when set, else ~/explainers) and builds nothing. A root `served_root` refuses
# (the variable names a file, or a missing directory) is that refusal, on stderr, exit 2 — the same channel as every
# failure below (backlog #493). The old `${HOME:-}` guard (PM-2) went with the line: nothing here reads $HOME any more.
# ⟳ Task 11 r1 (Claude L2): STDOUT ONLY is the path. stderr is not captured into it — a warning the interpreter or the
# generator prints there (a DeprecationWarning) would otherwise become part of "the path", and the page would read
# as missing on every call. It goes to this hook's own stderr, which the exit-2 message below is read beside.
# ⟳ Task 11 r1 (Claude L3): ASKED ONLY WHEN NEEDED — after a named arm matches, or inside `stale` once a backlog is
# known to exist — never before the trigger check. A project with no docs/backlog.md pays nothing. ⚠ The mtime arm
# still asks on EVERY tool call where a backlog exists (it needs the page's mtime), and that is its cost: MEASURED
# 2026-12-20 on an unloaded M-series Mac, `--print-out` 0.20-0.21 s a call against 0.03 s for a bare `python3 -c ''`;
# Claude's r1 review measured 0.40-0.45 s under load.
ask_page() {
  PAGE=$(python3 "$REPO/scripts/gen-backlog-page.py" --print-out)
  PORC=$?
  if [ "$PORC" -ne 0 ] || [ -z "$PAGE" ]; then
    echo "⚠  regen-backlog-page: the generator could not say where the backlog page goes (exit $PORC, its message" \
         "above), so it was NOT regenerated" >&2
    exit 2
  fi
  MARK="$PAGE.failed-for"
}
SRC="$REPO/docs/backlog.md"
# ⚠ THE GENERATOR IS A SOURCE OF THE PAGE TOO (PM-3). The group titles, their descriptions, the
# framing prose, the dependency map, the CSS and the layout all live in the script — so an edit
# there leaves the page just as stale as an edit to the backlog. MEASURED: PR #282 added four group
# descriptions to the generator and this hook was silent for every one of them. Naming only one of
# the two contents is how a content-shaped trigger ends up as narrow as the tool-shaped one it
# replaced.
GEN="$REPO/scripts/gen-backlog-page.py"
# ⚠ AND THE DATA FILE IS THE THIRD SOURCE — the same lesson again (explain wave 2 plan Task 10, review r2 Codex
# CX2-M1). Task 10 moved the group titles and descriptions, the framing prose and the dependency map OUT of the
# generator into docs/backlog-page.json, so an edit there leaves the page as stale as an edit to either source above.
# MEASURED at f64cd4603: an invalid data file written while the page was newer than backlog.md and the generator —
# the hook exited 0 without output, and the edit was never validated.
# ⚠ ABSENT MEANS EMPTY (spec Q2-A): the generator builds without it, so an absent data file is no source at all —
# it adds no mtime, and is never a reason to call the page stale. A deleted data file is NOT noticed by the mtime
# arm (a removal leaves no newer mtime); the next edit to any source validates against its absence.
DATA="$REPO/docs/backlog-page.json"
# A failure marker. Without it the "no page yet" arm is self-sustaining on the failure path: nothing
# is written, so the next tool call is stale again, and EVERY Edit/Write anywhere in the repo pays a
# full generator run and prints "docs/backlog.md changed" about a file that did not change (PM-4).
# The marker records which source versions were already tried and failed; it is removed on success,
# so a real edit always gets a fresh attempt. It sits beside the page: `ask_page` sets MARK="$PAGE.failed-for".
# ⛔ explain wave 2 Task 11 r3 (Claude M1): A MARKER WITH NO DIRECTORY. The page's directory can be missing — the
# project's own docs/explainers, which served_root returns before anything made it — when the publish fails before
# regen-pages made it (offline, CANNOT RUN). Then MARK cannot be written, and the "no page yet" arm rebuilt on EVERY
# tool call (MEASURED in the r3 review: ~43 s and an exit 2 each). So a marker that cannot go beside the page goes to
# ALT, which always exists (this hook lives in its directory), holding the page path then the signature — a different
# root never matches it — and the hook SAYS so on stderr, once: the next tool call short-circuits. Success removes both.
ALT="$REPO/.claude/backlog-table.failed-for"

# mtime of each named file, one per line. `stat -c %Y` is GNU, `stat -f %m` is BSD/macOS; the hook runs wherever
# the human is, and in CI on Linux. ⚠ The flavour is PROBED ONCE, never chosen by a failed first try: GNU
# `stat -f %m` SUCCEEDS (it prints filesystem status), so "BSD, else GNU" never reached GNU and fed `[ -gt ]` words
# (CI red on PR #786, explain-w2-t10).
if stat -c %Y / >/dev/null 2>&1; then
  mtimes() { stat -c %Y "$@" 2>/dev/null; }
else
  mtimes() { stat -f %m "$@" 2>/dev/null; }
fi

alt_sig() { printf '%s\n' "$PAGE"; sources_sig; }

note_failed() {
  if sources_sig > "$MARK" 2>/dev/null; then rm -f "$ALT"; return; fi
  if alt_sig > "$ALT" 2>/dev/null; then
    echo "⚠  the failed-rebuild marker could not be written beside the page ($MARK: no such directory) — recorded" \
         "in $ALT instead, so later tool calls do not retry until a source changes" >&2
  else
    echo "⚠  the failed-rebuild marker could be written neither at $MARK nor at $ALT — EVERY later tool call will" \
         "retry this rebuild until one of them can be" >&2
  fi
}

sources_sig() {
  # mtimes of the sources.
  # ⚠ The data file is named ONLY WHEN IT EXISTS (or is a link, which the generator refuses when dangling):
  # `stat` on a missing file exits nonzero after printing the others, and the missing one would also be a silent
  # gap in the list.
  set -- "$SRC" "$GEN"
  if [ -e "$DATA" ] || [ -L "$DATA" ]; then set -- "$@" "$DATA"; fi
  mtimes "$@"
}

stale() {
  [ -f "$SRC" ] || return 1
  ask_page
  # ⚠ Do not retry a combination that already failed.
  if [ -f "$MARK" ] && [ "$(cat "$MARK" 2>/dev/null)" = "$(sources_sig)" ]; then
    return 1
  fi
  if [ -f "$ALT" ] && [ "$(cat "$ALT" 2>/dev/null)" = "$(alt_sig)" ]; then
    return 1
  fi
  [ -f "$PAGE" ] || return 0            # no page yet is the stalest case there is
  # ⚠ `-ge`, not `-nt`: `-nt` is FALSE on equal mtimes, so an edit and a rebuild landing in the same
  # second read as fresh (PM-5). Numeric comparison also lets the newest of the sources decide.
  page_m=$(mtimes "$PAGE")
  newest=0
  for m in $(sources_sig); do [ "$m" -gt "$newest" ] && newest=$m; done
  [ -n "$page_m" ] && [ "$newest" -ge "$page_m" ]
}

case "$FILE_PATH" in
  */docs/backlog.md|docs/backlog.md|*/scripts/gen-backlog-page.py|scripts/gen-backlog-page.py) ask_page ;;
  */docs/backlog-page.json|docs/backlog-page.json) ask_page ;;
  *) stale || exit 0 ;;
esac

# ⛔ review r1 C2: THE EDIT IS VALIDATED HERE, against THIS checkout's file, and published from master below.
# The served page is built from origin/master (backlog #408), so it cannot show this edit — but the
# generator's at-edit warnings (a coverage refusal, an UNREAD row) are about the row just typed, and this
# hook is their most timely channel. So this checkout's generator runs once more, into a private temp
# directory that is removed straight after: it publishes nothing.
VDIR=$(mktemp -d "${TMPDIR:-/tmp}/backlog-validate.XXXXXX") || VDIR=""
if [ -n "$VDIR" ]; then
  VAL=$(python3 "$REPO/scripts/gen-backlog-page.py" --out "$VDIR/backlog-table.html" 2>&1)
  VRC=$?
  rm -rf "$VDIR"
else
  VAL="⚠  could not make a temp directory, so this edit was NOT validated"
  VRC=1
fi
# ⛔ review r2 F5: the validation's verdict is said BEFORE publishing, like its warnings below.
if [ "$VRC" -ne 0 ]; then
  note_failed
  {
    echo "⚠  your edit of the backlog FAILS the backlog generator — the page will refuse it once it merges:"
    echo "$VAL" | tail -4
    # explain wave 2 Task 12 r1 (Claude L3): the hint is for a refused SHAPE (rc 1). An rc-2 refusal — no backlog, one
    # that cannot be read as text, a bad data file, a refused page root — prints its own remedy on its REFUSED line.
    [ "$VRC" -eq 1 ] && echo "   If this is a coverage refusal, add the item to a group in docs/backlog-page.json."
  } >&2
fi

# ⭐ backlog #110, r1 finding M-1. The generator returns 0 when it reports an UNREAD row — the page
# WAS written, minus that row — so everything it said went into $OUT and straight onto the floor.
# This hook fires on an edit to docs/backlog.md, which is the exact moment the decorated row is
# typed and by far the most timely channel the warning has. The ⚠ lines are reprinted here rather
# than the whole of $OUT: the success path is otherwise a one-liner and should stay one.
# ⚠ A ⚠ LINE PLUS ITS INDENTED CONTINUATIONS — not a grep for one note's prefix.
#
# The generator marks only the SUMMARY line of a warning with ⚠ and indents the detail, so that a
# long note cannot spend explainer-serve's 400-char Refresh-button budget (backlog #110, r1 finding
# M-2). Grepping ⚠ alone therefore shows this hook's reader a headline with nothing to act on, at
# the one moment they are looking. Grepping ⚠ OR `   UNREAD:` was the first fix and it privileged
# one note: the Ask-tray warning uses the same shape and lost its "missing token: …" line, which is
# the only actionable part of it (r2 finding M4, Codex). This keeps the shape, not the vocabulary.
#
# ⚠ EXACTLY THREE SPACES THEN A NON-SPACE. `main` also prints a five-space URL line, which is
# ordinary output and not the detail of any warning. ⛔ This program has a falsifier now, and it is
# not in this file: scripts/check-regen-backlog-hook.py READS this line, extracts the awk, and runs
# it against a fixture (r3 finding L-4 — before that, a shell one-liner nothing executes was the whole
# of the fix for r2's M4; explain wave 2 Task 14 moved the cases out of gen-backlog-page's suite).
# Edit this line and its cases go red; remove it and that suite answers CANNOT RUN.
# ⚠ Applied to $VAL — THIS checkout's generator, run on the edit — not to $OUT, which is master's.
# ⛔ review r2 F5: RELAYED HERE, straight after the validation and BEFORE publishing — a publishing failure
# (offline, CANNOT RUN) exits below, and it used to take this edit's warnings with it. MEASURED 2026-11-07 in
# a scratch copy of this hook: a validation that prints a ⚠ UNREAD line and exits 0, and a publisher that
# exits 2 (CANNOT RUN offline), print the ⚠ line, then the publishing failure.
OUT="$VAL"
echo "$OUT" | awk '/^⚠/ {p=1; print; next} p && /^   [^ ]/ {print; next} {p=0}'

# ⛔ backlog #408: published from a FRESH origin/master by regen-pages.py, never from this checkout's tree.
OUT=$(python3 "$REPO/scripts/regen-pages.py" --page backlog-table --after-edit 2>&1)
PRC=$?

# fix-493 r1 (Claude L2): exit 75 is regen-pages' CANNOT_CHECK — see regen-features-page.sh.
if [ "$PRC" -eq 75 ]; then
  note_failed
  {
    echo "⚠  the backlog view could NOT be checked against origin/master:"
    echo "$OUT" | tail -4
    echo "   The page at http://127.0.0.1:7391/backlog-table is unchanged (no FAILED banner) — behind master only if master moved since its last build."
  } >&2
  exit 2
elif [ "$PRC" -ne 0 ]; then
  note_failed
  {
    echo "⚠  the backlog view was NOT rebuilt from origin/master:"
    echo "$OUT" | tail -4
    echo "   The page at http://127.0.0.1:7391/backlog-table is now STALE."
  } >&2
  exit 2
fi

[ "$VRC" -eq 0 ] && rm -f "$MARK" "$ALT"
echo "$OUT" | grep 'this edit appears after it merges' || echo "↻ backlog-table rebuilt from origin/master"
echo "   http://127.0.0.1:7391/backlog-table"
# backlog #493: the edit's own refusal (said on stderr above) is a failure even though the page published.
[ "$VRC" -ne 0 ] && exit 2
exit 0
