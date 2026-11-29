#!/usr/bin/env bash
# Stop hook — fires when the session is about to end its turn.
#
# Refuses the stop while a plan named by `.claude/executing-plan` still has unticked steps, so a
# mid-plan status summary cannot become a silent halt. The blocking rules, the fail-closed
# behaviour and the anti-nag guard live in scripts/check-plan-progress.py.
#
# ⟳ CORRECTED 2026-09-05 (code review r2, Low). This header used to say the wrapper "only
# translates Claude Code's stdin JSON into that script's flags", and that all of the reasoning
# lived in the blocking script. Both were false, and had been since the observers were added:
#   * it invokes SIX scripts, not one: `bounded_read.py --stdin` (the payload read), the five
#     observers check-banner-armed.py, check-transcript-references.py, check-closing-table.py
#     (since 2026-09-20) and check-ci-watched.py, and the blocking check check-plan-progress.py.
#     (⟳ backlog #756 r2 Y4: this said FOUR and omitted check-transcript-references.py.) (⟳ r2 M1: this line used to give their invocation LINE
#     NUMBERS. They were already wrong on `origin/master`, and backlog #99 moved them a further
#     three lines, leaving three counter-examples 74 lines above the paragraph that declares line
#     numbers expire. The r1 cleanup was instance-not-class; this finishes the sweep.);
#   * the exit-code collapsing rule at the bottom of this file lives ONLY here and has no other
#     home. That is reasoning, not translation.
# Same shape as the r1 finding "Existing callers unchanged" describing an empty set: the sweep
# that fixed the Python file's stale claims stopped at the Python file.
#
# ⟳ 2026-09-04, architecture review #5 finding E — CLOSED. This line used to state the script's
# self-test case count. It said 18 while the suite ran 17, and nothing could catch that, because a
# number in a shell comment has no reader. The count is now DECLARED BY THE SCRIPT and verified
# externally: check-plan-progress.py is pinned in check-selftest-counts.POPULATION. Do not restate
# the number here — a second copy is what drifted, and citing the source is the whole fix.
#
# Contract, the FOUR outcomes this wrapper can produce:
#   exit 2 — blocks the stop and feeds stderr back to Claude. Only the blocking check (and the
#            owner-switched banner thread block, rc 4) causes this.
#   exit 1 — allows the stop, shows stderr, does not block — and Claude Code LABELS IT "Stop hook
#            failed". ⟳ 2026-11-28 (backlog #756): this is now reserved for a FAILURE: a lost
#            payload (bounded_read rc 2), an observer's CANNOT RUN (rc 2), ANY rc 1 (a crash, with
#            or without a traceback), a warning code with no output, any rc no observer documents,
#            or a warning the JSON below could not be built for.
#   exit 0 + one JSON object on stdout, `{"systemMessage": "Stop hook WARNING (not a failure): …"}`
#          — allows the stop and shows the message to the HUMAN as a warning. ⟳ backlog #756: this
#            is the WARN-ONLY outcome, which used to share exit 1 and so read as "failed" although
#            nothing had failed (owner, 2026-11-28). It fires only when EVERY non-zero code is a
#            POSITIVELY IDENTIFIED warning: rc 3 WITH VISIBLE output, from an observer or from the
#            blocking check (backlog #99 — a paused plan whose outstanding count FELL, or a paused
#            plan with no recorded count; `scripts/check-plan-progress.py`'s module docstring owns
#            that table, do not restate it here). ⟳ backlog #756 r1 (X1/F1): rc 1 is NEVER a
#            warning — Python exits 1 on any crash, including the ones that print no traceback
#            (a SyntaxError, conflict markers) — so every observer warns with 3, and an rc 1, or a
#            3 that printed nothing visible (blank, or only ANSI escapes / control characters —
#            backlog #756 r2 Y1b), is a FAILURE named on stderr.
#            ⚠ `systemMessage` is Claude Code's field, VERIFIED in the 2.1.332 binary's hook
#            schema (`"systemMessage": "Warning shown to user in UI"`, and "`systemMessage` —
#            Display a message to the user (all hooks)"). Stdout at exit 0 is read ONLY as JSON,
#            so it is built by `json.dumps` — never printf-escaped — and a warning that printed
#            nothing is refused before it gets there.
#   exit 0, stdout empty — allows the stop silently: every check was quiet.
#
# stop_hook_active tells us this turn is ALREADY a continuation caused by this hook. It is passed
# through rather than obeyed: the script blocks again only if the unticked count FELL since the last
# block — i.e. only while blocking is producing work. A hook that can trap a session gets disabled,
# and a disabled hook protects nothing.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# ⛔ PR #440 r3 C5: THE PAYLOAD IS READ ONCE, BOUNDED IN BYTES AND IN TIME, BEFORE ANY GUARD RUNS. This was
# `INPUT=$(cat)`, which has neither bound: a harness that held stdin open kept this hook running until the pipe
# closed (measured: still running at 12 s), so the guards' own bounded readers never got a say — each of them
# reads a `printf` pipe that always closes. `bounded_read.py --stdin` applies the SAME `read_stream` and copies
# the bytes through, or prints CANNOT RUN and leaves INPUT empty. Empty, every transcript guard is CANNOT RUN
# too; the blocking check below does not read stdin and still runs; and INPUT_RC reaches the exit arithmetic,
# so a lost payload is `exit 1`, never silent. `head -c` with a timeout was not used: macOS has no `timeout`.
INPUT=$(python3 "$REPO_ROOT/scripts/bounded_read.py" --stdin)
INPUT_RC=$?

STOP_HOOK_ACTIVE=$(printf '%s' "$INPUT" | python3 -c "
import json, sys
try:
    print('1' if json.load(sys.stdin).get('stop_hook_active') else '0')
except Exception:
    print('0')
" 2>/dev/null) || STOP_HOOK_ACTIVE=0

ARGS=(--decide)
[[ "$STOP_HOOK_ACTIVE" == "1" ]] && ARGS+=(--stop-hook-active)

# ── Observer, deliberately AHEAD of the blocking check ───────────────────────────────────────
# It must run in the very state that check REFUSES: armed with unticked steps. Ordering is free
# because it cannot block — and it is REQUIRED, because check-plan-progress.run_decide UNLINKS
# .claude/executing-plan when the last step is ticked, so running after it reads a deleted
# sentinel.
#
# WHO READS THIS depends on the exit code, and all three states are intended:
#   * a blocked stop exits 2 and CLAUDE reads it — the actor, when the next banner is due;
#   * an ordinary unblocked stop shows it to the HUMAN — the auditor, when there is nothing left to
#     correct — as a `systemMessage` warning (exit 0), or under "failed" (exit 1) if anything
#     alongside it could not run;
#   * or the ANTI-NAG let a no-progress stop through, in which case the human sees a message
#     addressed to the assistant. The message hedges for exactly that reason.
# ⟳ backlog #756: every observer's output is CAPTURED (`2>&1`) rather than streamed, so the exit
# arithmetic at the bottom can choose its channel; `emit_collected` (the EXIT trap) re-prints it on
# stderr for every path except the warning-only JSON one.
# ⟳ backlog #756 r1 (F4): only a NON-ZERO run's output is collected. A run that returned 0 has nothing to
# report, and what it prints is routine chatter (check-plan-progress's "✅ every step … Clearing", an optional
# step's "… was skipped") that does not belong inside a WARNING or a block reason.
COLLECTED=""
EMIT_ON_EXIT=1
collect() { [[ "$1" != "0" && -n "$2" ]] && COLLECTED="${COLLECTED}${2}"$'\n'; return 0; }
emit_collected() { [[ "$EMIT_ON_EXIT" == "1" && -n "$COLLECTED" ]] && printf '%s' "$COLLECTED" >&2; return 0; }
trap emit_collected EXIT
BANNER_OUT=$(printf '%s' "$INPUT" | python3 "$REPO_ROOT/scripts/check-banner-armed.py" --decide 2>&1)
BANNER_RC=$?
collect "$BANNER_RC" "$BANNER_OUT"

# ── Bare `#N` shown to the reader, added 2026-10-20 (owner decision) ────────────────────────
# `check-reference-namespace.py` covers 14 reader-facing FILES; the transcript was excluded by
# OMISSION, not by a decision. Measured on the session that prompted this: 64 bare references
# against 10 qualified, on the surface the human reads live. WARN-ONLY and non-blocking.
#
# ⟳ 2026-10-21, r4 CLAUDE H1 — THIS CALL SITE MADE THE WHOLE GUARD INERT, and the comment it
# replaces is the record of how. It read: *"its rc is deliberately NOT captured into the stop
# decision, because this guard must never be the reason a turn cannot end. The channel is hook
# stdout, which reaches the ASSISTANT."* Both halves of that were wrong, in opposite directions:
#
#   (a) IT CONFLATED "CAPTURED" WITH "BLOCKING", avoiding a consequence the mechanism never had.
#       `exit 1` is defined in this file's own contract header as *"allows the stop, shows stderr,
#       does not block"* — the code the three sibling observers already use. Capturing the rc
#       preserves warn-only exactly; NOT capturing it chose `exit 0`, the code the same header
#       defines as *"allows the stop SILENTLY"*.
#   (b) THE SCRIPT WRITES TO STDERR, NOT STDOUT. Every print in its `run_decide` carries
#       `file=sys.stderr`; there is no stdout print in the module outside `--self-test`. So the
#       claim named a channel the code does not use, and `|| true` then muted the one it does.
#
# MEASURED, by running this wrapper over a transcript with two bare `#N` and the sibling observers
# stubbed to 0: `exit 0`, stdout 0 bytes, the warning stranded on stderr. Four distinct states —
# quiet, FIRED, CANNOT RUN, and an uncaught crash (1,440 bytes of AttributeError) — all collapsed
# onto `exit 0`. The guard was audible only by ACCIDENT, when an unrelated observer happened to
# fail and forced `exit 1`; on the first real run that was `BANNER_RC=2`, which is plausibly why
# it looked like it worked while being written.
#
# ⛔ THE CHANNEL IS DESCRIBED AS THE ONE THAT EXISTS, and is read by the HUMAN. ⟳ backlog #756: a
# warning now reaches them as the `systemMessage` of the JSON this wrapper prints at exit 0 (see the
# contract header), and stderr under exit 1 when anything failed alongside it. That is NOT the
# stranded-on-stderr-at-exit-0 shape measured above: there the warning went to stderr, which exit 0
# does not show; here it is the JSON field Claude Code documents for showing a message to the user,
# and a WARN whose JSON cannot be built falls back to exit 1. No claim is made that either reaches
# the ASSISTANT. See `a-gates-channel-can-be-weaker-than-the-gate`.
TRANSCRIPT_OUT=$(printf '%s' "$INPUT" | python3 "$REPO_ROOT/scripts/check-transcript-references.py" --decide 2>&1)
TRANSCRIPT_RC=$?
collect "$TRANSCRIPT_RC" "$TRANSCRIPT_OUT"

# ── Fourth question, added 2026-09-20 (user decision) ───────────────────────────────────────
# Did the previous turn CLOSE A JOB — commit, push, merge, tick — and then report it in prose
# instead of the CHECK / RESULT table `docs/process-checklists.md` requires?
#
# ⟳ MOVED AHEAD OF THE BLOCKING CHECK, r1 Codex (Medium), and the first placement was wrong for a
# reason worth keeping. It sat after the blocking check, justified as "a blocked stop is an
# unfinished turn, so no closing table is owed". That argument describes the LIVE turn — and this
# guard judges the PREVIOUS completed one. Its log only suppresses REPEATS — a warning about acts whose
# tool_use ids an earlier logged warning already covered (backlog #757, identity since r1); it holds
# no queue of pending verdicts, so a verdict it does not emit is not deferred, it is LOST: the next
# unblocked stop judges a different turn. So a blocked stop
# silently swallowed exactly the warnings a mid-plan session most needs.
#
# Ordering is free here — unlike the banner observer it reads only the transcript and samples no
# sentinel — so it runs where it can always be heard.
#
# The rule it enforces was written on 2026-09-04 and then went unfollowed for sixteen days,
# including by the assistant that had just read it. That is the selection-card shape exactly:
# a rule recalled rather than read. Warn-only, logged, one turn of latency.
TABLE_OUT=$(printf '%s' "$INPUT" | python3 "$REPO_ROOT/scripts/check-closing-table.py" --decide 2>&1)
TABLE_RC=$?
collect "$TABLE_RC" "$TABLE_OUT"

# ⚠ THIS COMMENT DESCRIBES THE BLOCKING CHECK BELOW, not the observer above. The 2026-09-05
# reorder moved the observer in between and orphaned it; re-attached deliberately.
#
# A hook that cannot run must not silently allow the stop it exists to question — but it also must
# not wedge the session on a broken interpreter. So a CANNOT-RUN blocks, loudly.
#
# ⟳ CORRECTED 2026-09-05 (code review r2, Low). This used to end "cleared by the anti-nag guard on
# the next attempt", and that is FALSE for both paths that reach this `exit 2`:
#   * a broken interpreter — decide() never runs, so the anti-nag never runs, and every subsequent
#     stop blocks identically. "Blocking ONCE" is not what happens;
#   * check-plan-progress's own CANNOT-RUN blocks (the plan file is missing; the plan parses to
#     zero checkboxes) `return BLOCK, ..., None` BEFORE reaching the anti-nag. That None means the
#     `elif unticked is not None` arm in run_decide never writes STATE, so `prev_unticked` stays
#     None and the anti-nag's own precondition is unsatisfiable by construction.
# NOT a wedge, though — the real escape is printed by the block itself: *"Fix the path or delete
# .claude/executing-plan"*. The code was right; the comment named the wrong mechanism for it.
# The r1 fold checked WHERE this comment sat and never re-read WHAT it claimed.
#
# ⟳ 2026-09-06, code review r1 (M1). THE LINE NUMBERS ARE GONE, DELIBERATELY. This paragraph used
# to cite `:105`, `:109`, `:113`, `:130` and `:183` in check-plan-progress.py. All five were EXACT
# when written and all five were WRONG one commit later, because backlog #99 grew that file by
# ~60 lines — and the commit that broke them is the same commit that added a paragraph directly
# beneath them without re-reading them. That is the third correction to this one comment block.
# A cross-file line number is a citation with a countdown on it; naming the BEHAVIOUR does not
# expire, and a reader can still find it with a grep.
#
# ⟳ 2026-09-06, backlog #99 (shape (c)). This used to be `if ! python3 ...; then exit 2; fi` —
# EVERY non-zero was a block. That is still the default, and deliberately so, but the blocking
# check can now also return 3 = WARN. It allows the stop and says so out loud, because "paused"
# and "finished" used to produce identical output (nothing at all).
# ⟳ 2026-09-22: the trigger is NOT "a paused plan with steps outstanding" — that is exit 0 and
# silent now. See the header note above, and the owning table in check-plan-progress.py.
#
# ⛔ THE ALLOW-LIST IS {0, 3} AND NOTHING WIDER, WHICH IS WHY WARN IS 3 AND NOT 1. A Python
# traceback exits 1 and an argparse error exits 2; both must keep landing on the fail-closed
# path below. Had WARN reused 1, a broken interpreter would have become a polite non-blocking
# warning — turning the one check that must fail closed into a fail-open one, which is the exact
# class of defect the comment above this block was written about.
PROGRESS_OUT=$(python3 "$REPO_ROOT/scripts/check-plan-progress.py" "${ARGS[@]}" 2>&1)
PROGRESS_RC=$?
collect "$PROGRESS_RC" "$PROGRESS_OUT"
if [[ "$PROGRESS_RC" != "0" && "$PROGRESS_RC" != "3" ]]; then
    exit 2
fi

# ── Third question, added 2026-09-04 (user-reported) ────────────────────────────────────────
# A background watcher that polls CI already existed and worked — it caught a red this session.
# It was armed for ONE of three pushes, and after the other two the user had to ask whether CI had
# finished. Same shape as the two checks above: a mechanism that works, unarmed.
#
# Its sentinel is SHA-scoped, so a new push un-arms it by design — "armed once, covered forever"
# is the bug, not the fix. Warn-only; it costs no network call on the default branch.
CI_OUT=$(printf '%s' "$INPUT" | python3 "$REPO_ROOT/scripts/check-ci-watched.py" --decide 2>&1)
CI_RC=$?
collect "$CI_RC" "$CI_OUT"

# ⟳ backlog #756: a non-zero from an observer surfaces as a WARNING (exit 0 + JSON systemMessage)
# when every non-zero is a documented WARN, and as exit 1 — Claude Code's non-blocking error,
# "failed" — otherwise. Both let the stop proceed. The codes, VERIFIED per script on 2026-11-28:
#   check-banner-armed.py            0 quiet · 3 WARN · 2 CANNOT RUN (also argparse) · 4 thread block
#   check-transcript-references.py   0 quiet · 3 WARN · 2 CANNOT RUN (also argparse)
#   check-closing-table.py           0 quiet · 3 WARN · 2 CANNOT RUN
#   check-ci-watched.py              0 quiet · 3 WARN · 2 CANNOT RUN
#   check-plan-progress.py           0 allow · 3 WARN · anything else blocks (exit 2 above)
#   bounded_read.py --stdin          0 read  · 2 CANNOT RUN (the payload was lost)
# ⛔ backlog #756 r1 (X1/F1): A WARNING IS POSITIVELY IDENTIFIED — rc 3 AND non-blank output — never
# inferred from the absence of a crash. The first version counted rc 1 as a warning unless its output
# carried `Traceback (most recent call last):`, and Python prints no such header for a SyntaxError in
# the script itself (conflict markers are one), nor for `sys.exit(1)` or an `os._exit(1)`: each became
# "WARNING (not a failure)" at exit 0. So every observer now warns with 3, and rc 1 is a FAILURE whatever
# it printed. ⟳ backlog #756 r2 (Y1a), WHAT IS TRUE ABOUT 3, exactly: Python's OWN failure codes are 1 (an
# uncaught exception, a SyntaxError) and 2 (argparse usage) — the interpreter never chooses 3. A 3 can only
# come from the script's own code, and code 3 is RESERVED for each observer's `WARN` constant. That
# reservation is ENFORCED, not asserted: `bounded_read.py --self-test` parses all five observers with `ast`
# and fails if any binds a second name to 3, or exits/returns a literal 3 (`sys.exit(3)`, `SystemExit(3)`,
# `os._exit(3)`, `return 3`) — so a diagnostic `sys.exit(3)` cannot be added silently TO THOSE FIVE FILES.
# Its bounds: a 3 COMPUTED at run time is not visible to a parse, and the modules the observers IMPORT
# (`observer_log.py` and the like) are not scanned — none exits 3 today (r3 MINOR-1).
# A 3 that printed nothing VISIBLE is a FAILURE too — blank, or only ANSI escape sequences and control
# characters, which `has_visible` strips before it tests (r2 Y1b): a documented warning always says what
# it warns about, and a silent one beside a real warning would otherwise vanish.
#
# ⚠ BOTH observers CAN return 2 — it is their CANNOT-RUN code (their CANNOT-RUN codes; r2 M1
# measured the check-banner-armed line reference as already pointing at unrelated prose, so it is
# named rather than numbered), and they return it by design when they cannot reach what they measure.
# What this arithmetic guarantees is that the HOOK never surfaces a 2 on their behalf: a detector
# that only observes must not be able to wedge a turn it has no stake in. An earlier version of
# this comment said "neither may return 2", which was false about both scripts (code review r2).
# ⟳ 2026-10-21, r4 CLAUDE H1: `TRANSCRIPT_RC` JOINS THIS CONDITION. It was the one observer whose
# rc never reached here, which made every one of its outcomes `exit 0` — silent. It is listed with
# the others and not specially, because it warns exactly as they do; its CANNOT-RUN 2 surfaces as
# `exit 1` under the same guarantee stated above (the hook never surfaces a 2 on an observer's
# behalf). FALSIFIER, ⟳ backlog #756: stub the siblings to 0 and the observer to WARN, and the
# wrapper must exit 0 with stdout a JSON object whose `systemMessage` carries the warning — it
# exited 0 with stdout EMPTY before this line. `bounded_read.py --self-test` runs exactly that.
# ⛔ 2026-10-22 — THE ONE OBSERVER CODE THAT BLOCKS, AND ONLY WHEN THE OWNER TURNS IT ON.
# check-banner-armed.py returns 4 (THREAD_BLOCK_RC) for a thread with no plan file, and ONLY
# while its `THREAD_BLOCK` switch is True — default False, so today this line is unreachable and
# the thread class warns below like every other observer. It sits AFTER every observer has run, so
# turning it on cannot cost a sibling its verdict. 2 and 1 are unchanged: an observer's CANNOT RUN
# still never wedges a turn.
if [[ "$BANNER_RC" == "4" ]]; then
    exit 2
fi
# A WARN is rc 3 WITH visible output (see the table above); every other non-zero is a FAILURE, and is
# NAMED on stderr, so that one beside a real warning can never vanish into it.
# `has_visible` — rc 0 iff the text has a character that is neither whitespace nor a control/format
# character once ANSI escape sequences (CSI, OSC, two-byte ESC, 8-bit CSI) are removed. Any other rc,
# INCLUDING a crash of this helper, reads as "nothing visible": the louder outcome, never the quieter.
has_visible() {
    printf '%s' "$1" | python3 -c '
import re, sys, unicodedata
t = sys.stdin.buffer.read().decode("utf-8", "replace")
t = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?|\x1b[ -/]*[0-~]|\x9b[0-?]*[ -/]*[@-~]", "", t)
sys.exit(0 if any(not c.isspace() and not unicodedata.category(c).startswith("C") for c in t) else 1)
'
}
BANNER_NAME=check-banner-armed.py; TRANSCRIPT_NAME=check-transcript-references.py
TABLE_NAME=check-closing-table.py; CI_NAME=check-ci-watched.py; PROGRESS_NAME=check-plan-progress.py
ANY_WARN=0
NOT_WARN=0
for PAIR in "BANNER" "TRANSCRIPT" "TABLE" "CI" "PROGRESS"; do
    RC_VAR="${PAIR}_RC"; OUT_VAR="${PAIR}_OUT"; NAME_VAR="${PAIR}_NAME"
    [[ "${!RC_VAR}" == "0" ]] && continue
    if [[ "${!RC_VAR}" == "3" ]] && has_visible "${!OUT_VAR}"; then
        ANY_WARN=1
    else
        NOT_WARN=1
        if [[ "${!RC_VAR}" == "3" ]]; then
            collect 1 "⛔ Stop hook: ${!NAME_VAR} returned its warning code (3) but printed NOTHING visible (blank, or only escape/control characters) — a FAILURE, not a warning."
        else
            collect 1 "⛔ Stop hook: ${!NAME_VAR} exited ${!RC_VAR}, which is not its warning code (3) — a FAILURE. Treat its check as NOT RUN."
        fi
    fi
done
if [[ "$INPUT_RC" == "0" && "$NOT_WARN" == "0" && "$ANY_WARN" == "1" ]]; then
    # ⛔ json.dumps, never printf escaping; a failed build is exit 1, not silence. (Every warning in COLLECTED
    # has visible text by the loop above, so the text cannot be empty here.)
    WARNING_JSON=$(printf '%s' "$COLLECTED" | python3 -c '
import json, sys
text = sys.stdin.read().strip()
print(json.dumps({"systemMessage": "Stop hook WARNING (not a failure):\n" + text}))
')
    if [[ $? == 0 && -n "$WARNING_JSON" ]]; then
        EMIT_ON_EXIT=0
        printf '%s\n' "$WARNING_JSON"
        exit 0
    fi
fi
# A lost payload, any FAILURE above, or a warning whose JSON could not be built: non-blocking, "failed".
if [[ "$INPUT_RC" != "0" || "$NOT_WARN" == "1" || "$ANY_WARN" == "1" ]]; then
    exit 1
fi
exit 0
