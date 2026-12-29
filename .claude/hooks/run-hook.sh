#!/usr/bin/env bash
# The ONE way every hook in .claude/settings.json is launched (backlog #364):
#
#     bash "${CLAUDE_PROJECT_DIR:-.}"/.claude/hooks/run-hook.sh <name>.sh
#
# It runs <name>.sh from THE CHECKOUT THE SESSION IS WORKING IN, which is the nearest ancestor of the
# PHYSICAL cwd that contains `.git` (a directory in a main checkout, a file in a linked worktree) — PROVIDED git proves
# that checkout belongs to the project, $CLAUDE_PROJECT_DIR (backlog #829). When NO ancestor has `.git`, it uses
# $CLAUDE_PROJECT_DIR.
# BACKLOG #829: the walk only PROPOSES a checkout. It is used only when it IS the project dir, or when the PROJECT's
# worktree registry (`git -C $CLAUDE_PROJECT_DIR worktree list -z`, each NUL-delimited field compared whole) lists it (one of the project's linked worktrees; r1
# fold R1-CL-M1: a `.git` that merely POINTS at the project's repository is not listed). Any other repository (a
# scratch clone, a submodule, a nested repo, a stray or broken `.git`) is never trusted: the PROJECT's copy runs.
# THE CONTRACT (r2 fold): never NOT RUN where master (before backlog #829) runs a hook; a FOREIGN (unregistered)
# checkout runs the PROJECT's copy by design — that is backlog #829's purpose, and it can run a different gate than
# master ran there. Wherever nothing can be proven, the walked checkout keeps master's behaviour (its own copy).
# Decided for the edges:
#   - CLAUDE_PROJECT_DIR unset, empty, or relative (it would be read against the cwd; r2 fold R2-CX-H2): there is no
#     usable project, so master's behaviour — the walked checkout's own copy — with one stderr warning. With no
#     checkout around the cwd either, master's behaviour too (unset: NOT RUN; relative: read against the cwd).
#   - CLAUDE_PROJECT_DIR absolute but not a checkout (no `.git`, an exported copy): it is still the project; its copy
#     runs, and git is never asked — a usage-pace hook included (r2 fold R2-CX-M1: there is no main checkout to name).
#   - a checkout git cannot read: decided by the registry like any other (r1 fold R1-CL-L1). Registered: its own
#     copy (it is the project's worktree, as the 10-26 review decided). Not registered (a broken stray `.git`, a
#     pruned worktree): the project's copy.
#   - git cannot LIST the project's worktrees (an error, or its 1 s alarm; r1 fold R1-CX-H1/H2): nothing is proven
#     either way, so the walked checkout keeps its behaviour from before backlog #829 (its own copy) with one stderr warning. A
#     failed lookup never skips a gate that checkout would have run, and never runs another checkout's copy. For a
#     FOREIGN checkout that is master's behaviour, not backlog #829's: its own copy runs (land-1208 r2 R2-CL-L3).
#   Cost: one sanitized git call, only when the cwd's checkout is not the project dir itself.
#   NOT DONE here, by decision (backlog #867): a linked worktree of the project still runs ITS OWN copy, as the
#   10-26 review decided (hooks derive their state from their own checkout; r1 lost the plan gate 2 -> 0).
# ONE EXCEPTION (backlog #513): a `usage-pace-*` hook runs from the MAIN checkout of the session's repository,
# as git names it — a budget guard must not change with the branch being edited.
# The same routing serves a `ci-capacity*` hook (backlog #811 Task 5, P17): the CI capacity gate must not be bypassed by
# an older worktree that lacks it. Its starting point is $CLAUDE_PROJECT_DIR, NEVER the cwd (Task 5 r1 fold, CX-B1). Where its main checkout cannot be named or lacks it, it is NOT RUN with exit 1 and
# one stderr line, never backlog #513's fixed JSON and never a deny (the gate refuses nothing it did not decide).
# A SECOND EXCEPTION (backlog #1106): the four COMPACTION hooks named in `proj_only` below run from $CLAUDE_PROJECT_DIR when it
# is absolute, with no git call. Unset or relative: the walk, as for any other hook. Why "a worktree runs its own copy" does
# not hold for them: the settings that register a hook, and this launcher, already come from the project folder, so
# registration and file then come from ONE tree. A worktree made before a hook existed was NOT RUN for it after every tool
# call, and an older copy wrote its capture where the restore no longer looks. They keep their state in the main checkout, and
# take the folder the session works in from the payload's `cwd`, so a capture still describes that folder.
#
# WHY THIS SHAPE, AND NOT ONE OF THE THREE THAT LOST (PR #409 r1–r3;
# docs/reviews/architecture-review-2026-10-26-hook-launch.md). Every lost design FELL BACK to another
# checkout when the cwd's checkout "did not qualify": r1 always ran the project dir's (main's) hooks,
# so a worktree's pending plan gate went 2 -> 0; r2 asked git, which `GIT_CEILING_DIRECTORIES` steered
# back to main; r3 required a launcher marker, so every worktree made before the launcher skipped to
# main. Each qualification made a new world that fell through to main. The filesystem alone PROPOSES the
# checkout; nothing in the environment but CLAUDE_PROJECT_DIR is consulted. Backlog #829's qualification is not
# those: it never falls through to main for one of the project's REGISTERED worktrees (W2-W5 still run their own copy,
# readable or not), and when the registry cannot be read nothing changes from before backlog #829. git runs (GIT_*-free, under an alarm) only to prove a checkout
# other than the project dir, and for a usage-pace hook (below), to name the main checkout.
#   - The walk is `${dir%/*}`, not `dirname`: macOS `dirname` fails above 1024 characters, and `$(…)`
#     strips a trailing newline, which picks the sibling `nl` over `nl<newline>`.
#   - `pwd -P` is read through a sentinel `.` for the same reason.
#   - A hook MISSING in the chosen checkout is NOT RUN (exit 1, non-blocking, the owner's decision
#     2026-10-27) — never another checkout's copy, which is exactly how r2 ran main's gate.
#
# LIMITS, stated (the review's L1–L7):
#   L1 a session LAUNCHED in a subdirectory loads no project hooks at all — harness behaviour, out of
#      reach of any settings.json design.
#   L2 this file always comes from the project dir, so a branch that edits it is not exercised in its
#      own worktree until merged (its HOOKS are, but for the four compaction hooks: those too only once merged).
#   L3 the hooks' own `$(cd "$(dirname …)/../.." && pwd)` strips a trailing newline, so in a checkout
#      whose path ends in one the hook can read a sibling's state (backlog #375; not this file).
#   L4 (changed by backlog #829) a stray `.git` between the cwd and the checkout root (a fixture repo, a vendored
#      clone, `.remember/.git` in THIS repo) is another repository, so the PROJECT's hooks run there, the gate on
#      pushes included (before backlog #829 every hook was NOT RUN under `.remember/`, and a vendored clone's own hooks ran).
#   L5 NOT RUN exits 1: visible, not blocking. A usage-pace hook's NOT RUN exits 0 with a fixed JSON line instead
#      (backlog #513 r1 C3), as usage-pace-run.sh's own CANNOT RUN does.
#   L6 the hooks' internal `git` calls still follow the cwd and the GIT_* environment.
#   L7 Windows / PowerShell are not considered.
#   L8 the SHELL'S STARTUP ENVIRONMENT is trusted: an inherited BASH_ENV, ENV, SHELLOPTS or BASHOPTS is honoured by
#      bash before this file's first line runs (PR #419 r2: a BASH_ENV doing `cd "$CLAUDE_PROJECT_DIR"` made main's
#      hook run). The old relative form had the same exposure; hardening it for every hook is backlog #379.
#
# Tested over real `git worktree add` / `git submodule add` worlds, with every lost design applied as a
# mutant and killed, by `python3 scripts/check-run-hook.py --self-test`.
[ $# -eq 1 ] || { echo "run-hook: exactly one argument (the hook's file name), got $#" >&2; exit 2; }
name=$1
case $name in
  '') echo "run-hook: refused an empty hook name" >&2; exit 2;;
  */*) echo "run-hook: refused hook name '$name' — a name, not a path" >&2; exit 2;;
  .*) echo "run-hook: refused hook name '$name' — it starts with '.'" >&2; exit 2;;
esac
# A usage hook's NOT RUN (backlog #513 r1 C3; why, below the walk): a fixed JSON line on stdout, exit 0. Defined
# before the walk so its two exits (an unreadable cwd; no checkout found) speak on that channel too (backlog #688 X2).
usage_not_run() {
  case $name in ci-capacity*) echo "ci-capacity: NOT RUN — the hook could not be started ($1). CI capacity is NOT being checked; fast-forward the main checkout." >&2; exit 1;; esac
  echo "run-hook: NOT RUN $name — $1" >&2
  if [ "$name" = usage-pace-prompt.sh ]; then
    printf '%s\n' '{"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": "⚠ usage pace NOT RUN — run-hook.sh could not locate this hook in the main checkout (backlog #513: the copy in a worktree is not trusted; the reason is on stderr). Treat the usage verdict as NOT RUN; unknown is not a stop."}}'
  else
    printf '%s\n' '{"systemMessage": "⚠ usage pace NOT RUN — run-hook.sh could not locate this hook in the main checkout (backlog #513: the copy in a worktree is not trusted; the reason is on stderr). Treat the usage verdict as NOT RUN; unknown is not a stop."}'
  fi
  exit 0
}
# Any hook's NOT RUN: a usage-pace or ci-capacity hook speaks on its own channel (above), every other hook exits 1 with
# one stderr line — visible, never blocking (L5).
not_run() {
  case $name in usage-pace-*|ci-capacity*) usage_not_run "$1";; esac
  echo "run-hook: NOT RUN $name — $1" >&2
  exit 1
}
# r2 fold R2-CX-M1: set when the hook's copy is an exported project's (no `.git`); never inherited from the environment.
exported=
# git, with no GIT_* variable from the session and an alarm (macOS has no `timeout`; SIGALRM survives the exec).
# The alarm is a NAMED value set here, never read from the environment, and never named GIT_* (git_alarmed unsets every
# exported GIT_* name). land-1208 r1 fold R1-CX-H1: two values, because each is spent before the hook starts.
#   clean_alarm_s    (5 s) every git_clean call: backlog #513's usage-pace lookups and the ci-capacity common dir.
#   registry_alarm_s (1 s) backlog #829's registry lookup (`worktree list`, below), the ONE git call a non-usage,
#                    non-ci-capacity hook can wait on. BOUND: the launcher adds at most 1 s before such a hook starts
#                    (plus process start-up), so a hook's stated worst case + 1 s must fit its `timeout` in
#                    .claude/settings.json (check-idle-stop.sh: 8 s + 1 s within 10 s). A lookup cut off by the alarm
#                    keeps the walked checkout's own copy with one warning. For the project's own worktrees that is the
#                    right copy anyway. For a FOREIGN checkout (a scratch or vendored clone) it is master's behaviour,
#                    so backlog #829's protection is LOST for that call: its own copy runs (land-1208 r2 R2-CL-L3).
clean_alarm_s=5
registry_alarm_s=1
git_alarmed() (   # git_alarmed <seconds> <git args...>
  secs=$1; shift
  for v in $(compgen -e); do case $v in GIT_*) unset "$v";; esac; done
  exec perl -e 'alarm shift; exec @ARGV or exit 127' "$secs" git "$@"
)
git_clean() { git_alarmed "$clean_alarm_s" "$@"; }
# Backlog #811 Task 5 r1 fold (CX-B1): a `ci-capacity*` hook never reads the cwd. The cwd is wherever the session's
# command ran, so a scratch repository holding its own .claude/hooks/ci-capacity.sh would otherwise have that file run
# (its main checkout is itself). The project is $CLAUDE_PROJECT_DIR, and its main checkout is resolved below; unset is
# NOT RUN. Other hooks keep the walk, which backlog #829 qualifies below.
proj_only=
case $name in compaction-warn.sh|precompact-snapshot.sh|compaction-boundary.sh|compaction-print.sh)
  case ${CLAUDE_PROJECT_DIR:-} in /*) proj_only=1;; esac;;
esac
if [ -n "$proj_only" ]; then
  root=$CLAUDE_PROJECT_DIR
elif [ "${name#ci-capacity}" != "$name" ]; then
  root=${CLAUDE_PROJECT_DIR:-}
  [ -n "$root" ] || usage_not_run "CLAUDE_PROJECT_DIR is unset, so the project is unknown; the cwd is never used"
  # Task 5 r2 fold (R2-CX-B1): a RELATIVE value (`.`) would be resolved against the cwd, which is the cwd routing
  # again. Only an absolute path names the project; anything else is NOT RUN before git runs.
  case $root in /*) ;; *) usage_not_run "CLAUDE_PROJECT_DIR ($root) is not an absolute path, so it would be read against the cwd; the cwd is never used";; esac
else
  dir=$(pwd -P && echo .) || {
    case $name in usage-pace-*) usage_not_run "cannot read the cwd (backlog #688)";; esac
    echo "run-hook: NOT RUN $name — cannot read the cwd" >&2; exit 1
  }
  dir=${dir%.}
  dir=${dir%$'\n'}
  root=
  while :; do
    if [ -e "$dir/.git" ]; then root=$dir; break; fi
    if [ -z "$dir" ] || [ "$dir" = / ]; then break; fi
    dir=${dir%/*}
  done
  if [ -z "$root" ] && [ -z "${CLAUDE_PROJECT_DIR:-}" ]; then
    case $name in usage-pace-*) usage_not_run "no checkout contains $(pwd -P) and CLAUDE_PROJECT_DIR is unset (backlog #688)";; esac
    echo "run-hook: NOT RUN $name — no checkout contains $(pwd -P) and CLAUDE_PROJECT_DIR is unset" >&2
    exit 1
  fi
  # Backlog #829: the walk only PROPOSES a checkout; the project ($CLAUDE_PROJECT_DIR) decides whether it is trusted.
  proj=${CLAUDE_PROJECT_DIR:-}
  case $proj in /*) projabs=1;; *) projabs=;; esac
  if [ -z "$root" ]; then
    # No checkout contains the cwd: the project dir, exactly as before backlog #829.
    root=$proj
    [ -z "$projabs" ] || [ -e "$proj/.git" ] || exported=1
  elif [ -z "$projabs" ]; then
    # r2 fold R2-CX-H2: no usable project (unset, empty, or relative, which would be read against the cwd), so nothing
    # can be proven either way: master's behaviour, the walked checkout's own copy, with one warning — never NOT RUN.
    echo "run-hook: WARNING $name — CLAUDE_PROJECT_DIR (${proj:-unset}) is not an absolute path, so $root is not proven the project's (backlog #829); its own copy runs, as before backlog #829" >&2
  else
    projp=$(cd "$proj" 2>/dev/null && pwd -P && echo .) || projp=
    projp=${projp%.}; projp=${projp%$'\n'}
    if [ "$root" != "$projp" ]; then
      if [ ! -e "$proj/.git" ]; then
        # The project is not a checkout (an exported copy): nothing can be its worktree, so its copy runs.
        root=$proj; exported=1
      else
        # Proven = the PROJECT's own worktree registry lists the walked checkout (r1 fold R1-CL-M1). A directory whose
        # `.git` merely points at the project's repository (a gitdir file, a commondir, a symlink, a gitdir naming
        # worktrees/W) is not in it: git writes the registry, a stray `.git` cannot. r2 fold R2-CX-H1: each
        # NUL-delimited field is read as itself and compared WHOLE — never translated to a byte a path may hold (a
        # registered path containing `\001worktree /x\001` forged the field `worktree /x`). git's exit status is the
        # LAST field (`rc=N`), since a process substitution hides it; a listing cut short (its 1 s alarm) cannot end
        # in `rc=0`, because a partial field and the marker run together.
        listed= last=
        while IFS= read -r -d '' f; do
          [ "$f" = "worktree $root" ] && listed=1
          last=$f
        done < <(git_alarmed "$registry_alarm_s" -C "$proj" worktree list --porcelain -z 2>/dev/null; printf 'rc=%s\0' "$?")
        if [ "$last" != rc=0 ]; then
          # r1 fold R1-CX-H1/H2: git could not answer (an error or its 1 s alarm), so nothing is proven either way. The
          # walked checkout keeps the behaviour it had before backlog #829 (its own copy), with one warning: a failed
          # lookup must never skip a gate that checkout would have run, nor run a different checkout's copy.
          echo "run-hook: WARNING $name — git could not list the project's worktrees ($proj), so $root is not proven the project's; its own copy runs, as before backlog #829" >&2
        elif [ -z "$listed" ]; then root=$proj
        fi
      fi
    fi
  fi
fi
# Backlog #513: a USAGE-PACE hook governs what the session spends, so it never follows the branch being edited.
# It runs from the MAIN checkout of the repository the session is in, and GIT names that checkout (r3 Phase 6,
# docs/reviews/architecture-review-2026-11-20-usage-hook-launcher.md: three rounds of hand-parsing `.git`/`commondir`
# each made a new layout disagree with git). The guard it calls is origin/master's (usage-pace-run.sh, backlog #522).
#   1. `git rev-parse --path-format=absolute --git-dir --git-common-dir --show-toplevel`, run with `-C $root`, under
#      an environment with EVERY exported GIT_* name unset (PR #409 r2 lost to GIT_DIR / GIT_CEILING_DIRECTORIES
#      steering git; here nothing but the directory steers it), under a 5 s alarm.
#   2. NOT RUN when the common dir is a bare repository (`core.bare`): it has no main checkout.
#   3. The main checkout is the one that OWNS the common dir: its parent when the common dir is named `.git` (git's own
#      main-worktree rule, the first entry `git worktree list` prints); else the work tree git reports from inside the
#      common dir (a submodule's `.git/modules/<name>`, whose core.worktree names it); else, when the session is NOT in
#      a linked worktree (git-dir == common-dir, a `--separate-git-dir` checkout), the session's own toplevel.
#      A linked worktree whose main checkout git cannot name (its main uses a separate git dir) is NOT RUN.
# ⛔ FAIL CLOSED: a git failure, a timeout, or output that is not exactly three lines is NOT RUN, and so is a main
# checkout with no .claude/hooks/<name> (below) — never the session's own copy. A usage hook's NOT RUN is said where the session sees it
# (r1 C3): exactly as usage-pace-run.sh's `cannot` does, a FIXED JSON line on stdout (additionalContext for the prompt
# hook, a systemMessage otherwise) and exit 0 (unknown is not a stop); the detail goes to stderr.
# ⚠ BOUNDS, stated (r3 M2): a layout git reads as a STANDALONE repository (a worktree's gitdir hand-given its own
# objects/, r3 B2) runs that checkout's own copy, because that is git's answer; a symlinked or misnamed `.git` makes
# its parent "main" exactly as git does (r1 C2); git's per-user config (~/.gitconfig) is still read.
# r2 fold R2-CX-M1: an EXPORTED project (an absolute CLAUDE_PROJECT_DIR with no `.git`, chosen above) has no main
# checkout to name, so git is never asked: the prefix makes no arm below match, and the project's copy runs.
case ${exported:+exported-}$name in
  usage-pace-*|ci-capacity*)
    out=$(git_clean -C "$root" rev-parse --path-format=absolute --git-dir --git-common-dir --show-toplevel 2>/dev/null) \
      || usage_not_run "git cannot read the repository at $root (backlog #513)"
    gd=${out%%$'\n'*}; rest=${out#*$'\n'}; common=${rest%%$'\n'*}; top=${rest#*$'\n'}
    case $top in *$'\n'*) usage_not_run "git's answer for $root is not three lines (a path holds a newline; backlog #513)";; esac
    if [ "$gd" = "$out" ] || [ "$common" = "$rest" ] || [ -z "$top" ]; then
      usage_not_run "git's answer for $root is not three lines (backlog #513)"
    fi
    bare=$(git_clean -C "$root" config --bool core.bare 2>/dev/null)
    if [ "$bare" = true ]; then
      usage_not_run "the repository of $root is bare ($common), so it has no main checkout (backlog #513)"
    fi
    if [ "${common##*/}" = .git ]; then
      main=${common%/*}
    elif owner=$(git_clean -C "$common" rev-parse --show-toplevel 2>/dev/null) && [ -n "$owner" ]; then
      main=$owner
    elif [ "$gd" = "$common" ]; then
      main=$top
    else
      usage_not_run "git names no main checkout for the worktree $top (its common dir $common; backlog #513)"
    fi
    root=$main;;
esac
hook="$root/.claude/hooks/$name"
if [ ! -f "$hook" ]; then
  case $name in usage-pace-*|ci-capacity*) usage_not_run "$root has no .claude/hooks/$name (backlog #513)";; esac
  echo "run-hook: NOT RUN $name — $root has no .claude/hooks/$name (no other checkout's copy is used)" >&2
  exit 1
fi
# Backlog #811 Task 11 Phase 6 (docs/reviews/architecture-review-2026-12-06-ci-capacity-post-hook.md, candidate C): a
# ci-capacity* hook is handed the common directory git named above as its ONLY argument, so the hook never asks git
# where it is (this launcher is the one place that turns a session into a repository). Every other hook gets none.
set --; case $name in ci-capacity*) set -- "$common";; esac
exec bash "$hook" "$@"
