# Round 1 — `stop-hook-warning-label` (backlog #756, #757) — coordinator — both halves NOT CONVERGED

Both halves reviewed `9a3a48d0`. Both found the same MAJOR on their own: an observer crash that prints no traceback
header (a `SyntaxError`, merge-conflict markers) exits 1 and is shown as a WARNING at exit 0 — the fail-open the
change exists to avoid.

| id | half | severity | finding | disposition |
|---|---|---|---|---|
| X1 / F1 | both | MAJOR | `block-idle-stop.sh:251` `is_warn`: rc 1 with no `Traceback` line counts as a warning; a silent rc 1 also vanishes beside another warning | FIX: a warning must be POSITIVELY identified — rc 1 alone never is |
| X2 | codex | MAJOR | `check-closing-table.py:970`: wall-clock comparison suppresses an act whose tool call predates the logged warning but whose result lands after it | FIX: compare by act IDENTITY (the tool-use ids a warning covered), not time |
| X3 | codex | MINOR | logged warning times are whole seconds, transcript times fractional → a same-second act re-warns | FIX: subsumed by X2's identity comparison |
| F2 | claude | MINOR | dropping BANNER/TRANSCRIPT from the loop, or the empty-message refusal, leaves all 65 hook cases green | FIX: add the cases |
| F3 | claude | MINOR | four #757 mutations survive (session column, no-session/`-` guard, `<=`→`<`, naive timestamps) | FIX: cases for what survives X2's rewrite |
| F4 | claude | MINOR | `check-plan-progress.py:572-578`, `:423` comments say the hook swallows its stdout; it is now captured `2>&1` | FIX: correct the comments (and keep non-warning chatter out of the message) |
| F5 | claude | NIT | `seed_log` writes a blank line | FIX |

```yaml
round: 1
fixes_nontrivial: true
subject: stop-hook-warning-label
halves:
  codex: ran
  claude: ran
findings:
  - {id: X1, severity: MAJOR, aim: deliverable, fix_induced: false, component: stop-hook, disposition: fixed}
  - {id: X2, severity: MAJOR, aim: deliverable, fix_induced: false, component: closing-table, disposition: fixed}
  - {id: X3, severity: MINOR, aim: deliverable, fix_induced: false, component: closing-table, disposition: fixed}
  - {id: F2, severity: MINOR, aim: deliverable, fix_induced: false, component: stop-hook, disposition: fixed}
  - {id: F3, severity: MINOR, aim: deliverable, fix_induced: false, component: closing-table, disposition: fixed}
  - {id: F4, severity: MINOR, aim: deliverable, fix_induced: false, component: plan-progress, disposition: fixed}
  - {id: F5, severity: NIT, aim: deliverable, fix_induced: false, component: closing-table, disposition: fixed}
```

Reviews: `docs/reviews/codex/stop-hook-warning-label-r1-codex.md`, `docs/reviews/claude/stop-hook-warning-label-r1-claude.md`.
