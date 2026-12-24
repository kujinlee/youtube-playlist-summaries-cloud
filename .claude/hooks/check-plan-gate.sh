#!/usr/bin/env bash
# PostToolUse hook — fires after every Write tool call.
# If the written file is an implementation plan, injects a gate-check reminder
# so Claude cannot silently skip the Phase 2 Codex adversarial review.
#
# How it works:
#   Claude Code passes a JSON blob via stdin:
#     { "tool_name": "Write", "tool_input": { "file_path": "...", ... }, ... }
#   This script extracts file_path, checks if it's in docs/superpowers/plans/,
#   and prints a reminder block if so. The stdout is injected as a <system>
#   message into Claude's next context window.

INPUT=$(cat)

# The marker line for this plan, or nothing when the file is no plan. A path with a control character or a line or
# paragraph separator could read as two lines, or as another plan, so its line names no path and the check refuses it.
LINE=$(echo "$INPUT" | python3 -c '
import json, sys, unicodedata
try:
    path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
except Exception:
    sys.exit()
if "docs/superpowers/plans/" in path:
    odd = any(unicodedata.category(c) in ("Cc", "Cs", "Zl", "Zp") for c in path)
    sys.stdout.buffer.write(("unreadable plan path" if odd else "plan: " + path).encode())
' 2>/dev/null) || LINE=""

if [[ -n "$LINE" ]]; then
    # ARM THE SENTINEL. Until 2026-08-15 this script printed a banner and nothing else, so
    # the PreToolUse block that process-checklists.md:28 calls "a machine-enforceable
    # backstop" could never fire — nothing created the file it watches for. The documented
    # two-layer defence was one printed reminder, and a plan reached "want me to start T1?"
    # with no review. A human caught it. Writing the file is what makes the gate physical.
    REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
    SENTINEL="$REPO_ROOT/.claude/plan-gate-pending"
    # ADD this plan, never replace the file (backlog #954): a finished plan written last would otherwise hide one still
    # under review. The first newline ends a last line that has none.
    grep -qxF -- "$LINE" "$SENTINEL" 2>/dev/null || printf '%s\n' \
      "" \
      "$LINE" \
      "armed: $(date -u +%Y-%m-%dT%H:%M:%SZ)" \
      "clears when: nothing clears it; dispatch opens once a coordinator round on origin/master records this plan (converged_plan)" \
      >> "$SENTINEL"

    cat <<'EOF'

╔══════════════════════════════════════════════════════════════════════════╗
║  ⚠️  GATE CHECK — dev-process.md Phase 2                                ║
╠══════════════════════════════════════════════════════════════════════════╣
║  An implementation plan was just written.                               ║
║  REQUIRED before offering execution options:                            ║
║                                                                          ║
║  1. DUAL adversarial review (Codex + Claude, INDEPENDENT)               ║
║  2. Save review → docs/reviews/plan-<name>-codex.md                    ║
║  3. Address all Blocking and High findings                              ║
║  4. Convergence — a full re-review round with no new Blocking/High      ║
║                                                                          ║
║  .claude/plan-gate-pending is now ARMED and BLOCKS implementation       ║
║  dispatch until a coordinator round on origin/master records this       ║
║  exact text as converged (converged_plan, round-header-template.md).    ║
║  Review agents are still allowed.                                       ║
╚══════════════════════════════════════════════════════════════════════════╝
EOF
fi

exit 0
