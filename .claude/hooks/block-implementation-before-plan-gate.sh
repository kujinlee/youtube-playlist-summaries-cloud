#!/usr/bin/env bash
# PreToolUse hook on Agent / Skill — the machine-enforceable half of the Post-Plan Gate.
#
# WHY THIS FILE EXISTS (measured 2026-08-15).
#   docs/process-checklists.md:28 said: "The hook (PreToolUse on Agent) is a machine-enforceable
#   backstop — it blocks subagent dispatch while the sentinel file exists."
#   NO SUCH HOOK EXISTED. settings.json had PreToolUse matchers for Bash only, and
#   check-plan-gate.sh never wrote the sentinel it was supposed to watch for. So the documented
#   two-layer defence was ONE printed banner. A 15-task plan reached "want me to start Task 1?"
#   with zero adversarial review, and a human caught it, not the machine.
#
#   This is the shape docs/portable-practices.md keeps recording: a rule that lives as text where
#   it was supposed to live as a mechanism. A checklist line describing a hook is not a hook.
#
# WHAT IT BLOCKS: dispatching an implementation subagent, or invoking an execution skill, while
# .claude/plan-gate-pending exists — unless scripts/check-plan-gate-marker.py finds that a coordinator round on
# origin/master records every plan it names as converged in its present bytes (backlog #954). That script owns the rule.
# Only its exit 0 together with FINISHED on its last line lets a dispatch through; anything else, a crash included,
# refuses. This hook never clears the marker: the record is read again on every dispatch, so an edited plan refuses.
#
# WHAT IT DELIBERATELY ALLOWS: review agents. The gate is cleared BY dispatching reviewers, so a
# blanket block would deadlock. The discriminator is the word "review" in the tool input.
#
# WHAT IT CANNOT TELL, IT BLOCKS (backlog #1049), while the marker is there: an input it cannot read as a JSON object, a
# tool_input that is not an object, and a python3 that is missing, fails or gives an answer this hook does not know.
# It says which of the two it was, and never repeats the input. A call without a tool_input is read as an empty one.
#
#   ⚠ LIMIT, STATED RATHER THAN HIDDEN: that discriminator is a keyword, not a proof. An
#   implementation agent whose prompt happens to say "review" gets through. It is a backstop for
#   the honest mistake this was built for — forgetting the gate — not a defence against a
#   determined bypass. The task list (Post-Plan Gate 1/5..5/5) is the other layer.

INPUT=$(cat)
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SENTINEL="$REPO_ROOT/.claude/plan-gate-pending"

[[ -f "$SENTINEL" ]] || exit 0

# cannot_tell <why> <what to do>
cannot_tell() {
  printf '⛔ BLOCKED: the plan gate is armed (its marker is there), and this call could not be judged: %s.\nWhat to do: %s, then send the call again.\n' "$1" "$2" >&2
  exit 2
}

VERDICT=$(echo "$INPUT" | python3 -c '
import json, sys
EXEC_SKILLS = ("subagent-driven-development", "executing-plans")
try:
    d = json.load(sys.stdin)
except Exception:
    d = None
ti = d.get("tool_input", {}) if isinstance(d, dict) else None
if not isinstance(ti, dict):
    print("UNREADABLE"); sys.exit()

tool = d.get("tool_name", "")
blob = json.dumps(ti).lower()

# An execution skill is always an implementation dispatch, whatever its arguments say.
if tool == "Skill" and any(s in str(ti.get("skill", "")).lower() for s in EXEC_SKILLS):
    print("BLOCK:skill"); sys.exit()

if tool == "Agent":
    # Reviewers are how the gate gets cleared; let them through.
    print("ALLOW" if "review" in blob else "BLOCK:agent")
    sys.exit()

print("ALLOW")
' 2>/dev/null) || VERDICT=""

case "$VERDICT" in
  ALLOW) exit 0 ;;
  BLOCK:skill|BLOCK:agent)
    FOUND=$(python3 "$REPO_ROOT/scripts/check-plan-gate-marker.py" --marker "$SENTINEL" --root "$REPO_ROOT" 2>&1)
    RC=$?
    if [[ $RC -eq 0 && "${FOUND##*$'\n'}" == "FINISHED: "* ]]; then
      exit 0
    fi
    cat >&2 <<EOF

╔══════════════════════════════════════════════════════════════════════════╗
║  ⛔ BLOCKED — the Post-Plan Gate has not been cleared                    ║
╚══════════════════════════════════════════════════════════════════════════╝

$(cat "$SENTINEL")

What was found (scripts/check-plan-gate-marker.py):
${FOUND:-nothing: the check printed no answer}

dev-process.md Phase 2: the gate is DUAL adversarial review to CONVERGENCE —
a full re-review round with no new Blocking/High. Not one reviewer, and not a
decaying severity curve from one reviewer.

Do this instead:
  1. Dispatch the plan review, Codex AND Claude, independently.
  2. Fix every Blocking/High; write a DISPOSITION for each Medium/Low; re-review until a round adds no new
     Blocking/High.
  3. In the header of the coordinator round that converges it, record the plan's final text on one line, at column 0:
       converged_plan: docs/superpowers/plans/<file>.md <the id that git hash-object <file> prints>
  4. Merge that round together with the plan, and git fetch. The gate then opens by itself.

A plan that converged before this rule has no record, and a plan edited since its record has another id: both refuse
until a coordinator round records the present text. Two more cases refuse for good:
  - the plan proceeded at round 3 with filed findings, so no round converged it;
  - the plan was deleted or renamed, or its worktree was removed, so the file its line names cannot be read.
The way out of all four: check the plan by hand, then delete ITS "plan: " line from
$SENTINEL

An "unreadable plan path" line stands for every plan written under a name with a control character or a line separator,
and a line that this check does not know may stand for any plan. Find those files, check them by hand, then
delete that line.

Delete the file itself only when no line is left in it but empty, "armed: " and "clears when: " ones.

Review agents are NOT blocked — dispatch them now.
EOF
    exit 2
    ;;
  UNREADABLE)
    cannot_tell "its input could not be read as a JSON object, or its tool_input is not an object" \
      "make the input a JSON object in text that python3 can read, with a tool_input that is an object" ;;
  *)
    cannot_tell "python3, which reads the call for the hook, is missing, failed or gave an unknown answer" \
      "make python3 on the PATH run again (in this folder, python3 -c 'import json' must exit 0 and print nothing)" ;;
esac
